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
# Çerez onayı + Google Tag Manager: ana sitedeki scripts/templates dosyalarının kopyası.
# assets/consent.js ve stiller ana sitenin kökünden gelir.
GTM_ID = 'GTM-MW95NM39'
TEMPLATES = ROOT / 'scripts' / 'templates'
CONSENT_HEAD = (TEMPLATES / 'consent-head.html').read_text(encoding='utf-8').replace('{{GTM_ID}}', GTM_ID)
CONSENT_BODY = (TEMPLATES / 'consent-body.html').read_text(encoding='utf-8')
PREFERENCES = '<button type="button" data-cookie-preferences hidden>Çerez tercihleri</button>'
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
# İkonlar: Bootstrap Icons (MIT)
SOCIAL = '<ul class="footer-social" aria-label="Sosyal medya hesapları"><li><a href="https://x.com/dernekyazilimi" rel="me noopener" aria-label="X" title="X"><svg viewBox="0 0 16 16" width="16" height="16" fill="currentColor" aria-hidden="true" focusable="false"><path d="M12.6.75h2.454l-5.36 6.142L16 15.25h-4.937l-3.867-5.07-4.425 5.07H.316l5.733-6.57L0 .75h5.063l3.495 4.633L12.601.75Zm-.86 13.028h1.36L4.323 2.145H2.865z"/></svg></a></li><li><a href="https://www.facebook.com/dernekyazilimi" rel="me noopener" aria-label="Facebook" title="Facebook"><svg viewBox="0 0 16 16" width="16" height="16" fill="currentColor" aria-hidden="true" focusable="false"><path d="M16 8.049c0-4.446-3.582-8.05-8-8.05C3.58 0-.002 3.603-.002 8.05c0 4.017 2.926 7.347 6.75 7.951v-5.625h-2.03V8.05H6.75V6.275c0-2.017 1.195-3.131 3.022-3.131.876 0 1.791.157 1.791.157v1.98h-1.009c-.993 0-1.303.621-1.303 1.258v1.51h2.218l-.354 2.326H9.25V16c3.824-.604 6.75-3.934 6.75-7.951"/></svg></a></li><li><a href="https://www.instagram.com/dernekyazilimi" rel="me noopener" aria-label="Instagram" title="Instagram"><svg viewBox="0 0 16 16" width="16" height="16" fill="currentColor" aria-hidden="true" focusable="false"><path d="M8 0C5.829 0 5.556.01 4.703.048 3.85.088 3.269.222 2.76.42a3.9 3.9 0 0 0-1.417.923A3.9 3.9 0 0 0 .42 2.76C.222 3.268.087 3.85.048 4.7.01 5.555 0 5.827 0 8.001c0 2.172.01 2.444.048 3.297.04.852.174 1.433.372 1.942.205.526.478.972.923 1.417.444.445.89.719 1.416.923.51.198 1.09.333 1.942.372C5.555 15.99 5.827 16 8 16s2.444-.01 3.298-.048c.851-.04 1.434-.174 1.943-.372a3.9 3.9 0 0 0 1.416-.923c.445-.445.718-.891.923-1.417.197-.509.332-1.09.372-1.942C15.99 10.445 16 10.173 16 8s-.01-2.445-.048-3.299c-.04-.851-.175-1.433-.372-1.941a3.9 3.9 0 0 0-.923-1.417A3.9 3.9 0 0 0 13.24.42c-.51-.198-1.092-.333-1.943-.372C10.443.01 10.172 0 7.998 0zm-.717 1.442h.718c2.136 0 2.389.007 3.232.046.78.035 1.204.166 1.486.275.373.145.64.319.92.599s.453.546.598.92c.11.281.24.705.275 1.485.039.843.047 1.096.047 3.231s-.008 2.389-.047 3.232c-.035.78-.166 1.203-.275 1.485a2.5 2.5 0 0 1-.599.919c-.28.28-.546.453-.92.598-.28.11-.704.24-1.485.276-.843.038-1.096.047-3.232.047s-2.39-.009-3.233-.047c-.78-.036-1.203-.166-1.485-.276a2.5 2.5 0 0 1-.92-.598 2.5 2.5 0 0 1-.6-.92c-.109-.281-.24-.705-.275-1.485-.038-.843-.046-1.096-.046-3.233s.008-2.388.046-3.231c.036-.78.166-1.204.276-1.486.145-.373.319-.64.599-.92s.546-.453.92-.598c.282-.11.705-.24 1.485-.276.738-.034 1.024-.044 2.515-.045zm4.988 1.328a.96.96 0 1 0 0 1.92.96.96 0 0 0 0-1.92m-4.27 1.122a4.109 4.109 0 1 0 0 8.217 4.109 4.109 0 0 0 0-8.217m0 1.441a2.667 2.667 0 1 1 0 5.334 2.667 2.667 0 0 1 0-5.334"/></svg></a></li><li><a href="https://www.linkedin.com/company/dernekyazilimi" rel="me noopener" aria-label="LinkedIn" title="LinkedIn"><svg viewBox="0 0 16 16" width="16" height="16" fill="currentColor" aria-hidden="true" focusable="false"><path d="M0 1.146C0 .513.526 0 1.175 0h13.65C15.474 0 16 .513 16 1.146v13.708c0 .633-.526 1.146-1.175 1.146H1.175C.526 16 0 15.487 0 14.854zm4.943 12.248V6.169H2.542v7.225zm-1.2-8.212c.837 0 1.358-.554 1.358-1.248-.015-.709-.52-1.248-1.342-1.248S2.4 3.226 2.4 3.934c0 .694.521 1.248 1.327 1.248zm4.908 8.212V9.359c0-.216.016-.432.08-.586.173-.431.568-.878 1.232-.878.869 0 1.216.662 1.216 1.634v3.865h2.401V9.25c0-2.22-1.184-3.252-2.764-3.252-1.274 0-1.845.7-2.165 1.193v.025h-.016l.016-.025V6.169h-2.4c.03.678 0 7.225 0 7.225z"/></svg></a></li><li><a href="https://www.threads.com/@dernekyazilimi" rel="me noopener" aria-label="Threads" title="Threads"><svg viewBox="0 0 16 16" width="16" height="16" fill="currentColor" aria-hidden="true" focusable="false"><path d="M6.321 6.016c-.27-.18-1.166-.802-1.166-.802.756-1.081 1.753-1.502 3.132-1.502.975 0 1.803.327 2.394.948s.928 1.509 1.005 2.644q.492.207.905.484c1.109.745 1.719 1.86 1.719 3.137 0 2.716-2.226 5.075-6.256 5.075C4.594 16 1 13.987 1 7.994 1 2.034 4.482 0 8.044 0 9.69 0 13.55.243 15 5.036l-1.36.353C12.516 1.974 10.163 1.43 8.006 1.43c-3.565 0-5.582 2.171-5.582 6.79 0 4.143 2.254 6.343 5.63 6.343 2.777 0 4.847-1.443 4.847-3.556 0-1.438-1.208-2.127-1.27-2.127-.236 1.234-.868 3.31-3.644 3.31-1.618 0-3.013-1.118-3.013-2.582 0-2.09 1.984-2.847 3.55-2.847.586 0 1.294.04 1.663.114 0-.637-.54-1.728-1.9-1.728-1.25 0-1.566.405-1.967.868ZM8.716 8.19c-2.04 0-2.304.87-2.304 1.416 0 .878 1.043 1.168 1.6 1.168 1.02 0 2.067-.282 2.232-2.423a6.2 6.2 0 0 0-1.528-.161"/></svg></a></li></ul>'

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
%s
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
<link rel="icon" href="%s/favicon.svg" type="image/svg+xml"><link rel="stylesheet" href="%s/style.css?v=20261230-ikon"><link rel="stylesheet" href="%s/blog.css">
</head><body>
<a class="skip" href="#icerik">İçeriğe geç</a>
<header class="header wrap site-header"><a class="brand" href="/" aria-label="Dernek Yazılımı ana sayfa">%s</a><nav aria-label="Ana menü">%s<a class="nav-cta" href="%s">GitHub ↗</a></nav></header>
%s
<footer class="wrap site-footer"><div class="footer-brand"><a class="brand" href="/">%s</a><p>Ortak ihtiyaçlar. Özgür çözümler.</p>%s</div><nav aria-labelledby="footer-project-title"><span class="footer-title" id="footer-project-title">Proje</span><a href="/hakkinda/#logo">Proje Logosu</a><a href="/lisans/">Proje Lisansı</a><a href="/katki/">Katkıda Bulunma Rehberi</a><a href="%s">GitHub Proje Depoları ↗</a></nav><nav class="footer-legal" aria-labelledby="footer-legal-title"><span class="footer-title" id="footer-legal-title">Sözleşmeler ve politikalar</span>%s%s</nav></footer>
%s
</body></html>''' % (
        CONSENT_HEAD, escape(title), escape(description, quote=True), url,
        escape(title, quote=True), escape(description, quote=True), og_type, url,
        ASSETS, escape(full, quote=True), escape(description, quote=True), ASSETS, sd,
        BASE + PREFIX, BASE + PREFIX, ASSETS, ASSETS, BASE + PREFIX,
        BRAND, links, GH, body, BRAND, SOCIAL, GH, policy_links, PREFERENCES, CONSENT_BODY)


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
