#!/usr/bin/env python3
"""Dernek Yazılımı blogunu content/posts/ altındaki Markdown dosyalarından üretir.

Yalnızca Python standart kütüphanesi kullanılır. Ana siteden bağımsız çalışır:
blog /blog/ yolunda yayımlanır ve ortak tasarımı (style.css, logo, favicon)
ana sitenin kökünden mutlak adreslerle paylaşır; ana siteyi derlemeye gerek yoktur.

Yazı eklemek: content/posts/ içine bir .md dosyası koyun (herhangi bir Markdown
editörüyle yazılabilir), sonra `python3 scripts/build.py` çalıştırın.

Front matter (dosyanın başında, --- çizgileri arasında):

    ---
    title: Yazının başlığı
    date: 2026-11-27
    description: Arama ve paylaşım için bir-iki cümlelik özet.
    author: Ad Soyad        # isteğe bağlı
    draft: false            # true ise yayımlanmaz
    ---

    Buradan itibaren Markdown gövde...
"""
from pathlib import Path
from html import escape
from datetime import date
import re
import json

ROOT = Path(__file__).resolve().parent.parent
BASE = 'https://www.dernekyazilimi.org.tr'
PREFIX = '/blog'                      # blogun yayın yolu (GitHub Pages proje sitesi)
ASSETS = BASE                         # ortak varlıklar ana sitenin kökünden
POSTS_DIR = ROOT / 'content' / 'posts'
GH = 'https://github.com/dernekyazilimi'

# Başlık menüsü: ana site bölümleri (mutlak) + Blog (geçerli).
NAV = [
    ('/hakkinda/', 'Proje', False),
    ('/moduller/', 'Modüller', False),
    ('/entegrasyonlar/', 'Entegrasyonlar', False),
    ('/kurulum/', 'Kurulum', False),
    ('/katki/', 'Katkı', False),
    ('/sss/', 'SSS', False),
    (PREFIX + '/', 'Blog', True),
]
BRAND = '<img class="brand-svg" src="%s/assets/logo/logo.svg" alt="Dernek Yazılımı" width="209" height="40">' % ASSETS
POLICIES = [('cerez-politikasi', 'Çerez politikası'), ('kvkk', 'KVKK aydınlatma metni'), ('gizlilik', 'Gizlilik politikası')]
AYLAR = ['', 'Ocak', 'Şubat', 'Mart', 'Nisan', 'Mayıs', 'Haziran', 'Temmuz',
         'Ağustos', 'Eylül', 'Ekim', 'Kasım', 'Aralık']


# --------------------------------------------------------------------------- #
# Markdown — küçük ama sağlam bir alt küme (stdlib, bağımlılık yok)
# --------------------------------------------------------------------------- #
def _inline(text):
    """Satır içi Markdown. Metin önce HTML olarak kaçışlanır."""
    # kod aralıklarını yer tutucuyla koru
    spans = []

    def _stash(m):
        spans.append('<code>' + escape(m.group(1)) + '</code>')
        return '\x00%d\x00' % (len(spans) - 1)

    text = re.sub(r'`([^`]+)`', _stash, text)
    text = escape(text)
    # [metin](url)
    text = re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)',
                  lambda m: '<a href="%s">%s</a>' % (escape(m.group(2), quote=True), m.group(1)), text)
    # **kalın**  *italik*
    text = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', text)
    text = re.sub(r'(?<!\*)\*([^*]+)\*(?!\*)', r'<em>\1</em>', text)
    # yer tutucuları geri koy
    text = re.sub(r'\x00(\d+)\x00', lambda m: spans[int(m.group(1))], text)
    return text


def render_markdown(md):
    """Markdown gövdesini HTML'e çevirir ve (html, headings) döndürür.
    headings: TOC için [(anchor, metin), ...]."""
    lines = md.replace('\r\n', '\n').split('\n')
    out, headings = [], []
    i, n = 0, len(lines)
    used = set()

    def slug(text):
        s = re.sub(r'[^a-z0-9ğüşıöç]+', '-', text.lower()).strip('-') or 'baslik'
        c, base = s, s
        k = 2
        while c in used:
            c = '%s-%d' % (base, k); k += 1
        used.add(c)
        return c

    while i < n:
        line = lines[i]
        s = line.strip()
        if not s:
            i += 1; continue
        # kod bloğu ```
        if s.startswith('```'):
            buf = []
            i += 1
            while i < n and not lines[i].strip().startswith('```'):
                buf.append(lines[i]); i += 1
            i += 1
            out.append('<pre><code>%s</code></pre>' % escape('\n'.join(buf)))
            continue
        # yatay çizgi
        if re.fullmatch(r'-{3,}', s):
            out.append('<hr>'); i += 1; continue
        # başlıklar
        m = re.match(r'(#{2,4})\s+(.*)', s)
        if m:
            level = len(m.group(1))
            txt = _inline(m.group(2))
            if level == 2:
                a = slug(m.group(2)); headings.append((a, txt))
                out.append('<section id="%s"><h2>%s</h2></section>' % (a, txt))
            else:
                out.append('<h%d>%s</h%d>' % (level, txt, level))
            i += 1; continue
        # alıntı
        if s.startswith('>'):
            buf = []
            while i < n and lines[i].strip().startswith('>'):
                buf.append(lines[i].strip()[1:].strip()); i += 1
            out.append('<blockquote><p>%s</p></blockquote>' % _inline(' '.join(buf)))
            continue
        # listeler
        if re.match(r'[-*]\s+', s):
            buf = []
            while i < n and re.match(r'[-*]\s+', lines[i].strip()):
                buf.append('<li>%s</li>' % _inline(re.sub(r'^[-*]\s+', '', lines[i].strip()))); i += 1
            out.append('<ul>%s</ul>' % ''.join(buf)); continue
        if re.match(r'\d+\.\s+', s):
            buf = []
            while i < n and re.match(r'\d+\.\s+', lines[i].strip()):
                buf.append('<li>%s</li>' % _inline(re.sub(r'^\d+\.\s+', '', lines[i].strip()))); i += 1
            out.append('<ol>%s</ol>' % ''.join(buf)); continue
        # paragraf (boş satıra kadar)
        buf = []
        while i < n and lines[i].strip() and not re.match(r'(#{2,4}\s|[-*]\s|\d+\.\s|>|```|-{3,}$)', lines[i].strip()):
            buf.append(lines[i].strip()); i += 1
        out.append('<p>%s</p>' % _inline(' '.join(buf)))
    return '\n'.join(out), headings


# --------------------------------------------------------------------------- #
# Front matter
# --------------------------------------------------------------------------- #
def parse_post(path):
    raw = path.read_text(encoding='utf-8')
    meta, body = {}, raw
    m = re.match(r'^---\s*\n(.*?)\n---\s*\n?(.*)$', raw, re.S)
    if m:
        for ln in m.group(1).split('\n'):
            if ':' in ln:
                k, v = ln.split(':', 1)
                meta[k.strip().lower()] = v.strip().strip('"\'')
        body = m.group(2)
    meta.setdefault('slug', path.stem)
    meta.setdefault('title', path.stem)
    meta.setdefault('description', '')
    meta.setdefault('date', '')
    return meta, body


def render_html_body(html):
    """Ham HTML gövde (ör. content-manager/Tiptap çıktısı). <h2> başlıklara id
    ekler ve TOC için (anchor, metin) listesi döndürür. İçerik olduğu gibi kalır."""
    headings, used = [], set()

    def slug(text):
        s = re.sub(r'<[^>]+>', '', text)
        s = re.sub(r'[^a-z0-9ğüşıöç]+', '-', s.lower()).strip('-') or 'baslik'
        c, k = s, 2
        while c in used:
            c = '%s-%d' % (s, k); k += 1
        used.add(c)
        return c

    def repl(m):
        attrs, inner = m.group(1), m.group(2)
        if re.search(r'\bid=', attrs):
            a = re.search(r'id="([^"]+)"', attrs)
            anchor = a.group(1) if a else slug(inner)
        else:
            anchor = slug(inner)
            attrs = (attrs + ' id="%s"' % anchor).strip()
        headings.append((anchor, re.sub(r'<[^>]+>', '', inner).strip()))
        return '<h2 %s>%s</h2>' % (attrs.strip(), inner) if attrs.strip() else '<h2 id="%s">%s</h2>' % (anchor, inner)

    out = re.sub(r'<h2([^>]*)>(.*?)</h2>', repl, html, flags=re.S)
    return out, headings


def human_date(iso):
    try:
        y, mo, d = (int(x) for x in iso.split('-')[:3])
        return '%d %s %d' % (d, AYLAR[mo], y)
    except Exception:
        return iso


# --------------------------------------------------------------------------- #
# HTML iskeleti
# --------------------------------------------------------------------------- #
# Footer sosyal medya hesapları
SOCIAL = '<ul class="footer-social" aria-label="Sosyal medya hesapları"><li><a href="https://x.com/dernekyazilimi" rel="me noopener">X</a></li><li><a href="https://www.facebook.com/dernekyazilimi" rel="me noopener">Facebook</a></li><li><a href="https://www.instagram.com/dernekyazilimi" rel="me noopener">Instagram</a></li><li><a href="https://www.linkedin.com/company/dernekyazilimi" rel="me noopener">LinkedIn</a></li><li><a href="https://www.threads.com/@dernekyazilimi" rel="me noopener">Threads</a></li></ul>'

def shell(url, title, description, body, breadcrumb=None, article_meta=None):
    full = '%s — Dernek Yazılımı Blog' % title
    graph = [
        {'@type': 'WebSite', '@id': BASE + '/#website', 'url': BASE + '/', 'name': 'Dernek Yazılımı', 'inLanguage': 'tr-TR'},
        {'@type': 'Blog', '@id': BASE + PREFIX + '/#blog', 'url': BASE + PREFIX + '/',
         'name': 'Dernek Yazılımı Blog', 'inLanguage': 'tr-TR', 'isPartOf': {'@id': BASE + '/#website'}},
    ]
    if article_meta:
        art = {'@type': 'BlogPosting', '@id': url + '#post', 'headline': title, 'url': url,
               'description': description, 'inLanguage': 'tr-TR',
               'isPartOf': {'@id': BASE + PREFIX + '/#blog'},
               'mainEntityOfPage': url,
               'image': BASE + '/assets/seo/sosyal-paylasim.png'}
        if article_meta.get('date'):
            art['datePublished'] = article_meta['date']
            art['dateModified'] = article_meta.get('updated', article_meta['date'])
        if article_meta.get('author'):
            art['author'] = {'@type': 'Person', 'name': article_meta['author']}
        else:
            art['author'] = {'@type': 'Organization', 'name': 'Dernek Yazılımı'}
        graph.append(art)
    if breadcrumb:
        graph.append({'@type': 'BreadcrumbList', '@id': url + '#breadcrumb', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Ana sayfa', 'item': BASE + '/'},
            {'@type': 'ListItem', 'position': 2, 'name': 'Blog', 'item': BASE + PREFIX + '/'},
            {'@type': 'ListItem', 'position': 3, 'name': breadcrumb, 'item': url},
        ]})
    sd = json.dumps({'@context': 'https://schema.org', '@graph': graph}, ensure_ascii=False).replace('<', r'<')
    links = ''.join('<a href="%s"%s>%s</a>' % (href, ' aria-current="page"' if cur else '', label)
                    for href, label, cur in NAV)
    policy_links = ''.join('<a href="/%s/">%s</a>' % (s, l) for s, l in POLICIES)
    og_type = 'article' if article_meta else 'website'
    return '''<!doctype html>
<html lang="tr"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="theme-color" content="#163e33"><title>%s — Dernek Yazılımı Blog</title>
<meta name="description" content="%s">
<link rel="canonical" href="%s"><meta property="og:title" content="%s — Dernek Yazılımı Blog">
<meta property="og:description" content="%s"><meta property="og:type" content="%s"><meta property="og:locale" content="tr_TR"><meta property="og:url" content="%s">
<meta name="robots" content="index, follow, max-image-preview:large">
<meta property="og:site_name" content="Dernek Yazılımı">
<meta property="og:image" content="%s/assets/seo/sosyal-paylasim.png">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="%s">
<meta name="twitter:description" content="%s">
<meta name="twitter:image" content="%s/assets/seo/sosyal-paylasim.png">
<script type="application/ld+json">%s</script>
<link rel="alternate" type="application/rss+xml" title="Dernek Yazılımı Blog" href="%s/feed.xml">
<link rel="sitemap" type="application/xml" href="%s/sitemap.xml">
<link rel="icon" href="%s/favicon.svg" type="image/svg+xml"><link rel="stylesheet" href="%s/style.css"><link rel="stylesheet" href="%s/blog.css">
</head><body>
<a class="skip" href="#icerik">İçeriğe geç</a>
<header class="header wrap site-header"><a class="brand" href="/" aria-label="Dernek Yazılımı ana sayfa">%s</a><nav aria-label="Ana menü">%s<a class="nav-cta" href="%s">GitHub ↗</a></nav></header>
%s
<footer class="wrap site-footer"><div class="footer-brand"><a class="brand" href="/">%s</a><p>Ortak ihtiyaçlar. Özgür çözümler.</p>%s</div><nav aria-labelledby="footer-project-title"><span class="footer-title" id="footer-project-title">Proje</span><a href="/hakkinda/#logo">Proje Logosu</a><a href="/lisans/">Proje Lisansı</a><a href="/katki/">Katkıda Bulunma Rehberi</a><a href="%s">GitHub Proje Depoları ↗</a></nav><nav class="footer-legal" aria-labelledby="footer-legal-title"><span class="footer-title" id="footer-legal-title">Sözleşmeler ve politikalar</span>%s</nav></footer>
</body></html>''' % (
        escape(title), escape(description, quote=True), url,
        escape(title, quote=True), escape(description, quote=True), og_type, url,
        ASSETS, escape(full, quote=True), escape(description, quote=True), ASSETS, sd,
        BASE + PREFIX, BASE + PREFIX, ASSETS, ASSETS, BASE + PREFIX,
        BRAND, links, GH, body, BRAND, SOCIAL, GH, policy_links)


# --------------------------------------------------------------------------- #
# Üretim
# --------------------------------------------------------------------------- #
def build():
    posts = []
    for p in sorted(list(POSTS_DIR.glob('*.md')) + list(POSTS_DIR.glob('*.html'))):
        meta, body = parse_post(p)
        if str(meta.get('draft', '')).lower() == 'true':
            continue
        posts.append((meta, body, p.suffix.lower()))
    # tarihe göre yeni→eski
    posts.sort(key=lambda mb: mb[0].get('date', ''), reverse=True)

    # her yazı sayfası
    for meta, body, fmt in posts:
        slug = meta['slug']
        html_body, headings = render_html_body(body) if fmt == '.html' else render_markdown(body)
        url = BASE + PREFIX + '/' + slug + '/'
        toc = ''.join('<a href="#%s">%s</a>' % (a, t) for a, t in headings)
        byline = []
        if meta.get('date'):
            byline.append('<time datetime="%s">%s</time>' % (meta['date'], human_date(meta['date'])))
        if meta.get('author'):
            byline.append(escape(meta['author']))
        byline_html = ' · '.join(byline)
        aside = ('<aside class="toc"><p class="eyebrow">BU YAZIDA</p><nav aria-label="Yazı içeriği">%s</nav></aside>' % toc) if toc else ''
        layout_cls = 'document-layout' if toc else 'document-solo'
        article = '''<main id="icerik"><div class="wrap document-hero"><p class="breadcrumb"><a href="/">Ana sayfa</a> / <a href="%s/">Blog</a> / %s</p><p class="eyebrow">DERNEK YAZILIMI / BLOG</p><h1>%s</h1><p class="intro">%s</p><p class="post-byline">%s</p></div><div class="wrap %s">%s<article class="document">%s<a class="next-page" href="%s/"><span>Blog</span><strong>← Tüm yazılar</strong></a></article></div></main>''' % (
            PREFIX, escape(meta['title']), escape(meta['title']),
            escape(meta.get('description', '')), byline_html, layout_cls, aside, html_body, PREFIX)
        folder = ROOT / slug
        folder.mkdir(exist_ok=True)
        (folder / 'index.html').write_text(
            shell(url, meta['title'], meta.get('description', ''), article,
                  breadcrumb=meta['title'], article_meta=meta), encoding='utf-8')

    # blog ana sayfası (yazı listesi)
    cards = []
    for meta, _, _ in posts:
        d = human_date(meta['date']) if meta.get('date') else ''
        cards.append('''<article><p class="eyebrow">%s</p><h2><a href="%s/%s/">%s</a></h2><p>%s</p></article>''' % (
            escape(d), PREFIX, meta['slug'], escape(meta['title']), escape(meta.get('description', ''))))
    if not cards:
        cards.append('<article><p>Henüz yazı yok. <code>content/posts/</code> içine bir <code>.md</code> dosyası ekleyin.</p></article>')
    index_body = '''<main id="icerik"><div class="wrap document-hero"><p class="breadcrumb"><a href="/">Ana sayfa</a> / Blog</p><p class="eyebrow">DERNEK YAZILIMI / BLOG</p><h1>Blog</h1><p class="intro">Dernek Yazılımı projesinden haberler, sürüm notları, rehberler ve topluluk yazıları.</p></div><div class="wrap blog-list"><div class="doc-cards">%s</div></div></main>''' % ''.join(cards)
    (ROOT / 'index.html').write_text(
        shell(BASE + PREFIX + '/', 'Blog',
              'Dernek Yazılımı projesinden haberler, sürüm notları, rehberler ve topluluk yazıları.',
              index_body), encoding='utf-8')

    # sitemap
    urls = [BASE + PREFIX + '/'] + [BASE + PREFIX + '/' + m['slug'] + '/' for m, _, _ in posts]
    today = date.today().isoformat()
    (ROOT / 'sitemap.xml').write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + ''.join('  <url>\n    <loc>%s</loc>\n    <lastmod>%s</lastmod>\n  </url>\n'
                  % (u, (posts[i-1][0].get('date') or today) if i else today) for i, u in enumerate(urls))
        + '</urlset>\n', encoding='utf-8')

    # RSS feed
    items = []
    for meta, body, _ in posts[:20]:
        link = BASE + PREFIX + '/' + meta['slug'] + '/'
        items.append('<item><title>%s</title><link>%s</link><guid>%s</guid><description>%s</description></item>'
                     % (escape(meta['title']), link, link, escape(meta.get('description', ''))))
    (ROOT / 'feed.xml').write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel>'
        '<title>Dernek Yazılımı Blog</title><link>%s%s/</link>'
        '<description>Dernek Yazılımı projesinden yazılar.</description><language>tr-TR</language>%s'
        '</channel></rss>\n' % (BASE, PREFIX, ''.join(items)), encoding='utf-8')

    print('Üretildi: %d yazı + index, sitemap, feed.' % len(posts))


if __name__ == '__main__':
    build()
