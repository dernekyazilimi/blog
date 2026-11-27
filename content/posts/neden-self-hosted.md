---
title: Neden kendi sunucunuzda bir dernek yazılımı?
date: 2026-11-27
description: Dernek verileri üyelerin en mahrem bilgilerini içerir. Self-hosted ve açık kaynak bir yönetim yazılımı, bu veriler üzerinde kontrolü kime bırakacağınızı yeniden derneğin eline verir.
author: Dernek Yazılımı
draft: false
---

Bir dernek, aslında bir veri yığınıdır: üyelerin kimlik bilgileri, iletişim
adresleri, aidat geçmişi, bağış kayıtları, gönüllü ilgi alanları ve resmî
yazışmalar. Bu bilgiler, çoğu zaman bir kurumun sahip olabileceği en hassas
verilerdir. Peki bu veriler nerede duruyor ve kontrolü kimde?

Çoğu hazır "dernek paneli" hizmetinde yanıt aynıdır: veriler hizmet
sağlayıcının sunucusunda, kontrol ise aboneliğin devam ettiği sürece sizde.
Dernek Yazılımı bu denklemi tersine çevirir.

## Veri, derneğin elinde kalır

Self-hosted yazılım, uygulamayı **kendi sunucunuzda** çalıştırmanız demektir.
Üye kayıtları üçüncü bir şirketin veritabanında değil, sizin seçtiğiniz
altyapıda tutulur. Bu, KVKK gibi veri koruma yükümlülükleri açısından da
somut bir avantajdır: veriyi kimin işlediği ve nerede sakladığı sorusuna net
bir yanıt verebilirsiniz.

- Verinin **nerede** barındırılacağına siz karar verirsiniz.
- Yedekleme ve dışa aktarma sizin denetiminizdedir.
- Hizmet kapanırsa verileriniz rehin kalmaz.

## Açık kaynak, güveni denetlenebilir kılar

"Verileriniz güvende" cümlesi, kaynağı kapalı bir yazılımda bir vaatten
ibarettir. Dernek Yazılımı [GPLv3](https://www.gnu.org/licenses/gpl-3.0.html)
lisansıyla açık kaynaktır: kodun ne yaptığını inceleyebilir, denetleyebilir,
derneğinizin ihtiyaçlarına göre uyarlayabilir ve değişikliklerinizi
paylaşabilirsiniz.

> Özgür yazılım, güveni bir söze değil, incelenebilir bir koda dayandırır.

Bu aynı zamanda **lisans ücreti ya da kullanıcı başına abonelik olmaması**
anlamına gelir. Dernek Yazılımı ücretsizdir ve öyle kalacaktır; maliyet
yalnızca kendi sunucunuzun masrafıdır.

## Modüler: ihtiyacınız kadarı

Her dernek aynı değildir. Üye takip, aidat, bağış, gönüllülük, duyurular ve
e-Yazışma gibi modülleri ihtiyacınıza göre açıp kapatabilirsiniz. Küçük bir
dernek sade bir kurulumla başlar; büyüdükçe modülleri devreye alır.

## Peki ya teknik yük?

Dürüst olalım: kendi sunucunuzu işletmek teknik bilgi gerektirir. Kurulum,
güncelleme ve yedekleme sizin sorumluluğunuzdadır. Bu yükü almak
istemeyen dernekler için iki yol var:

1. Teknik bir gönüllü ya da üye ile [kurulum rehberini](/kurulum/) izleyerek
   kendi kurulumunuzu yapmak.
2. Kurulumun sizin için yapılmasını istiyorsanız
   [ücretli kurulum hizmeti](https://www.kalehost.net/dernek-yazilimi) almak —
   yazılımın kendisi yine ücretsizdir.

Her iki durumda da kontrol, baştan sona derneğin elinde kalır. Önemli olan
da budur: amacınıza odaklanırken, verilerinizin sahibi hep siz olun.

Projeyi incelemek ve katkıda bulunmak için
[GitHub depolarımıza](https://github.com/dernekyazilimi) bekleriz.
