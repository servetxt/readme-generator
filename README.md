<div align="center">

# 📝 README Generator

### Proje klasörünü analiz edip saniyeler içinde profesyonel bir README.md üreten Python CLI aracı

[![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey?style=for-the-badge)](#)
[![Dependencies](https://img.shields.io/badge/Bağımlılık-Yok%20(stdlib)-brightgreen?style=for-the-badge)](#)

</div>

---

**README Generator**, herhangi bir proje klasörünü tarayarak kullanılan programlama dillerini, paket/manifest dosyalarını ve klasör yapısını otomatik olarak tespit eder; ardından hazır bölümlere sahip, düzenlenmeye açık bir `README.md` dosyası üretir. Tamamen **Python standart kütüphanesi** ile yazılmıştır — kurmanız gereken hiçbir harici bağımlılık yoktur.

## ✨ Özellikler

- 🔍 **Otomatik dil tespiti** — Dosya uzantılarından (`.py`, `.js`, `.ts`, `.php`, `.go`, `.rs`, `.java`, `.kt` ve fazlası) kullanılan dilleri sayarak belirler.
- 📦 **Manifest analizi** — `package.json`, `requirements.txt`, `composer.json`, `go.mod`, `Cargo.toml`, `pom.xml`, `build.gradle` dosyalarını tanıyıp proje adı, açıklama ve bağımlılıkları çıkarır.
- 🌳 **ASCII dosya ağacı** — Klasör yapısını görsel bir ağaç olarak çıkarır; `node_modules`, `venv`, `__pycache__` gibi gürültü ve gizli klasörleri otomatik atlar.
- 🚀 **Akıllı kurulum komutları** — Tespit edilen yığına göre uygun kurulum komutlarını (`npm install`, `pip install -r requirements.txt`, `go mod download`, `cargo build` vb.) önerir.
- 🧩 **Hazır README iskeleti** — Başlık, açıklama, özellikler, teknoloji yığını, kurulum, proje yapısı ve lisans bölümlerini doldurulmuş olarak üretir.
- 🪶 **Sıfır bağımlılık** — Yalnızca Python stdlib; kurulum gerektirmez, her yerde çalışır.
- 🖥️ **Temiz CLI** — `argparse` tabanlı arayüz, dosyaya yazma (`-o`) veya ekrana basma (`--stdout`) desteği ve anlamlı hata mesajları.

## 🧰 Teknoloji Yığını

| Teknoloji | Açıklama |
| --- | --- |
| **Python 3.8+** | Ana programlama dili |
| **argparse** | Komut satırı arayüzü (stdlib) |
| **json** | `package.json` / `composer.json` ayrıştırma (stdlib) |
| **os / re** | Dosya sistemi gezme ve metin analizi (stdlib) |
| **dataclasses** | Analiz sonuçları için tip güvenli veri modeli (stdlib) |

## 🚀 Kurulum

Herhangi bir harici bağımlılık gerektirmez. Yalnızca **Python 3.8 veya üzeri** yeterlidir.

```bash
# Depoyu klonlayın
git clone https://github.com/servetxt/readme-generator.git
cd readme-generator

# Python sürümünü doğrulayın (3.8+)
python --version
```

## 🎮 Kullanım

Temel kullanım — bir klasörü analiz edip çalışılan dizine `README.md` yazar:

```bash
python readme_generator.py ./benim-projem
```

Çıktı dosyasının adını belirtme:

```bash
python readme_generator.py ./benim-projem -o PROJE_README.md
```

Dosyaya yazmadan sonucu doğrudan ekrana basma:

```bash
python readme_generator.py ./benim-projem --stdout
```

Aracın **kendi kendini analiz etmesi** (bu README'yi üreten örnek):

```bash
python readme_generator.py . --stdout
```

Bu komut çalıştığında araç kendi klasörünü tarar; `readme_generator.py` dosyasından **Python** dilini tespit eder, ASCII dosya ağacını çıkarır ve Python'a uygun kurulum önerileriyle birlikte hazır bir README metni üretir.

Örnek çıktı özeti:

```text
✔ README oluşturuldu: README.md
  Proje: readme-generator
  Diller: Python
```

### Komut Satırı Seçenekleri

| Seçenek | Açıklama |
| --- | --- |
| `folder` | Analiz edilecek proje klasörünün yolu (zorunlu) |
| `-o`, `--output` | Çıktı dosyasının adı (varsayılan: `README.md`) |
| `--stdout` | Dosyaya yazmak yerine sonucu ekrana basar |
| `-h`, `--help` | Yardım metnini gösterir |

## 🗂️ Proje Yapısı

```text
readme-generator/
├── readme_generator.py   # Ana CLI: analiz + README üretimi
├── README.md             # Bu dosya
├── LICENSE               # MIT lisans metni
└── .gitignore            # Python için yoksayma kuralları
```

## ⚖️ Lisans

Bu proje **MIT Lisansı** ile lisanslanmıştır. Yazılımı özgürce kullanabilir, kopyalayabilir, değiştirebilir ve dağıtabilirsiniz. Ayrıntılar için [`LICENSE`](LICENSE) dosyasına bakın.

## 👤 Yazar

**Servet Kalaycı**

- 🌐 Web: [servetkalayci.com](https://servetkalayci.com)
- 💻 GitHub: [@servetxt](https://github.com/servetxt)
- 📧 E-posta: servetkalaycii@gmail.com

---

<div align="center">

Bu projeyi faydalı bulduysanız ⭐ vermeyi unutmayın!

</div>
