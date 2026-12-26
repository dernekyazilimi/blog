# Dernek Yazılımı Blog'u

https://www.dernekyazilimi.org.tr/blog/

Türkçe, mobil uyumlu statik blog. Ana siteden **bağımsız** üretir: yazılar bu
depodaki Markdown dosyalarından derlenir. Ortak tasarım (logo, `style.css`,
favicon) ana sitenin kökünden mutlak adreslerle paylaşılır; harici font,
JavaScript veya Python paket bağımlılığı yoktur.

Blog, GitHub Pages **proje sitesi** olarak yayımlanır. Organizasyonun ana
sitesi `www.dernekyazilimi.org.tr` özel alan adını kullandığından, `blog` deposu
otomatik olarak `www.dernekyazilimi.org.tr/blog/` yolundan sunulur. Proje
deposuna ayrı bir `CNAME` eklenmez.

## Yeni yazı ekleme (başka bir yazılımla)

Her yazı `content/posts/` klasöründe bir Markdown (`.md`) dosyasıdır. Dosyayı
**herhangi bir Markdown editörüyle** yazabilirsiniz — Obsidian, Typora,
iA Writer, VS Code, MacDown, StackEdit veya benzeri. Kod bilmek gerekmez.

1. `content/posts/` içine `yazi-adresi.md` adında bir dosya oluşturun.
   Dosya adı, yazının adresidir: `.../blog/yazi-adresi/`.
2. Dosyanın başına front matter (üstbilgi) ekleyin:

   ```
   ---
   title: Yazının başlığı
   date: 2026-11-27
   description: Arama ve paylaşım için bir-iki cümlelik özet.
   author: Ad Soyad        # isteğe bağlı
   draft: false            # true ise yayımlanmaz (taslak)
   ---
   ```

3. Alt tarafa Markdown ile yazıyı yazın.
4. `python3 scripts/build.py` çalıştırın.
5. Kaynak (`.md`) ve üretilen HTML dosyalarını birlikte commit edip push edin.

> **Otomatik derleme (CI):** `content/posts/`, `scripts/` veya `blog.css`
> değişip `main`'e push edilince `.github/workflows/build.yml` derlemeyi
> çalıştırır ve üretilen HTML'i geri commit eder. Yani yalnızca kaynak dosyayı
> (ör. bir `.md`) push etmeniz yeterlidir; HTML'i yerelde üretmek zorunda
> değilsiniz. Bu, içeriğin **başka bir yazılımla** (ör. content-manager) GitHub
> API üzerinden eklenmesini de mümkün kılar.

### HTML gövdeli yazılar

Yazı dosyası `.md` yerine `.html` de olabilir. Bu durumda gövde Markdown'a
çevrilmeden **olduğu gibi** kullanılır; yalnızca `<h2>` başlıklara id eklenip
içindekiler listesi üretilir. Front matter aynıdır. Bu biçim, zengin editör
(Tiptap vb.) çıktısını tam sadakatle yayımlamak için kullanılır.

GitHub Pages `main` dalının kök dizininden yayın yapar; üretilmiş HTML depoda
bulunduğundan Pages tarafında özel derleme gerekmez.

### Desteklenen Markdown

Başlıklar (`##`, `###`, `####`), paragraflar, **kalın**, *italik*, `satır içi
kod`, bağlantılar `[metin](adres)`, sırasız/sıralı listeler, alıntılar (`>`),
kod blokları (```` ``` ````) ve yatay çizgi (`---`). `##` başlıklardan yazı
içi içindekiler listesi otomatik üretilir.

## Üretilen dosyalar

`index.html` (yazı listesi), her yazı için `yazi-adresi/index.html`,
`sitemap.xml` ve `feed.xml` (RSS).

Tarama kuralları yalnızca `https://www.dernekyazilimi.org.tr/robots.txt` adresinde,
ana site deposunda yönetilir. `/blog/robots.txt` arama motorları için geçerli
değildir. Ana sitenin kök dosyasında `/blog/content/` ve `/blog/scripts/`
tarama dışında tutulur; blog sayfaları, sitemap, RSS ve CSS açık kalır.

Derlemeden sonra `python3 scripts/check.py` ile canonical, Open Graph, JSON-LD,
site haritası ve RSS adreslerinin tutarlılığını kontrol edin.

## Yerel önizleme

```
python3 scripts/build.py
python3 -m http.server 8090
```

Önizlemede yazı sayfaları çalışır; ortak `style.css`/logo yalnızca canlı sitede
(aynı alan adının kökünden) yüklendiği için yerelde stil görünmeyebilir.

Kaynak proje: https://github.com/dernekyazilimi/dernekyazilimi
