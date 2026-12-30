#!/usr/bin/env python3
"""Check the generated blog against its source inventory and canonical URLs."""
import argparse
import json
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser
from xml.etree import ElementTree as ET

from build import parse_post

ROOT = Path(__file__).resolve().parent.parent
BASE = 'https://www.dernekyazilimi.org.tr'
BLOG = BASE + '/blog/'
SM = '{http://www.sitemaps.org/schemas/sitemap/0.9}'


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.in_head = False
        self.in_json = False
        self.canonicals = []
        self.og_urls = []
        self.robots = []
        self.json_ld = []
        self.links = []
        self.feed(path.read_text(encoding='utf-8'))

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'head':
            self.in_head = True
        if tag == 'a':
            self.links.append(a.get('href', ''))
        if self.in_head:
            if tag == 'link' and 'canonical' in a.get('rel', '').split():
                self.canonicals.append(a.get('href'))
            if tag == 'meta':
                if a.get('property') == 'og:url':
                    self.og_urls.append(a.get('content'))
                if a.get('name') == 'robots':
                    self.robots.append(a.get('content', ''))
            if tag == 'script' and a.get('type') == 'application/ld+json':
                self.in_json = True

    def handle_endtag(self, tag):
        if tag == 'head':
            self.in_head = False
        if tag == 'script':
            self.in_json = False

    def handle_data(self, data):
        if self.in_json:
            self.json_ld.append(data)


def check(site_root=None):
    # The project inherits the organisation site's host, not its own CNAME.
    assert not (ROOT / 'CNAME').exists(), 'blog must inherit the main site domain'
    assert not (ROOT / 'robots.txt').exists(), 'robots.txt belongs to the host root'
    posts = []
    for path in sorted((ROOT / 'content' / 'posts').iterdir()):
        if path.suffix not in ('.md', '.html'):
            continue
        meta, _ = parse_post(path)
        if meta.get('draft', '').lower() == 'true':
            continue
        slug = meta['slug']
        assert slug and '/' not in slug and slug not in ('.', '..'), (path, slug)
        posts.append(meta)
    posts.sort(key=lambda meta: meta.get('date', ''), reverse=True)
    post_urls = [BLOG + meta['slug'] + '/' for meta in posts]
    assert len(post_urls) == len(set(post_urls)), 'duplicate source slugs'
    expected = {ROOT / 'index.html': BLOG}
    expected.update({ROOT / meta['slug'] / 'index.html': url
                     for meta, url in zip(posts, post_urls)})
    actual = set(ROOT.glob('*/index.html')) | {ROOT / 'index.html'}
    assert actual == set(expected), ('missing or stale generated pages', actual ^ set(expected))
    sitemap = ET.parse(ROOT / 'sitemap.xml')
    assert sitemap.getroot().tag == SM + 'urlset'
    urls = [node.text for node in sitemap.findall('.//' + SM + 'loc')]
    assert len(urls) == len(set(urls)) and set(urls) == set(expected.values()), urls

    for path, url in expected.items():
        page = Page(path)
        html = path.read_text(encoding='utf-8')
        assert 'gtm.js?id=GTM-' in html and 'id="cookie-banner"' in html, (path, 'consent/GTM missing')
        assert html.index("gtag('consent', 'default'") < html.index('gtm.js?id='), path
        assert page.canonicals == [url], (path, page.canonicals, url)
        assert page.og_urls == [url], (path, page.og_urls, url)
        assert len(page.robots) == 1 and 'noindex' not in page.robots[0].lower(), path
        graph = json.loads(''.join(page.json_ld))['@graph']
        nodes = {node['@type']: node for node in graph}
        assert nodes['WebSite']['url'] == BASE + '/', path
        assert nodes['Blog']['url'] == BLOG, path
        if url != BLOG:
            article = nodes['BlogPosting']
            assert article['url'] == article['mainEntityOfPage'] == url, path
            assert nodes['BreadcrumbList']['itemListElement'][-1]['item'] == url, path
        for href in page.links:
            u = urlsplit(href)
            if u.hostname in ('dernekyazilimi.org.tr', 'dernekyazilimi.github.io'):
                raise AssertionError((path, 'noncanonical internal host', href))
            if not u.netloc or u.hostname == urlsplit(BASE).hostname:
                if u.scheme and u.scheme != 'https':
                    raise AssertionError((path, 'noncanonical internal protocol', href))
                assert not u.path.endswith('/index.html'), (path, 'index.html alias', href)
                if u.path == '/blog' or u.path.startswith('/blog/'):
                    if u.path in ('/blog/feed.xml', '/blog/sitemap.xml', '/blog/blog.css'):
                        continue
                    assert BASE + u.path in expected.values(), (path, 'noncanonical blog route', href)
    channel = ET.parse(ROOT / 'feed.xml').getroot().find('channel')
    assert channel.findtext('link') == BLOG
    items = channel.findall('item')
    assert [item.findtext('link') for item in items] == post_urls[:20]
    assert [item.findtext('guid') for item in items] == post_urls[:20]

    if site_root:
        # The root robots file is the only effective crawl policy for /blog/.
        policy = RobotFileParser()
        policy.parse((site_root / 'robots.txt').read_text(encoding='utf-8').splitlines())
        for path in (ROOT / 'content' / 'posts').iterdir():
            if path.is_file():
                assert not policy.can_fetch('Googlebot', BLOG + path.relative_to(ROOT).as_posix()), path
        assert not policy.can_fetch('Googlebot', BLOG + 'scripts/build.py')
        for url in urls + [BLOG + name for name in ('sitemap.xml', 'feed.xml', 'blog.css')]:
            assert policy.can_fetch('Googlebot', url), url
        index = ET.parse(site_root / 'sitemap.xml')
        assert BLOG + 'sitemap.xml' in [node.text for node in index.findall('.//' + SM + 'loc')]
        print('Root robots.txt and sitemap index pass cross-repository checks.')
    print(f'{len(expected)} blog pages: canonical, Open Graph, JSON-LD, sitemap and RSS pass.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--site-root', type=Path,
                        help='optional checkout of the main site for cross-repository checks')
    check(parser.parse_args().site_root)
