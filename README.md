<div align="center">

# 📝 README Generator

### Bir proje klasörünü analiz edip profesyonel bir README.md üreten Python CLI aracı — isteğe bağlı **Claude AI** desteğiyle

[![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)
[![Powered by Claude](https://img.shields.io/badge/Powered%20by-Claude-D97757?style=for-the-badge)](https://www.anthropic.com/claude)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey?style=for-the-badge)](#)

</div>

---

**README Generator**, herhangi bir proje klasörünü tarayarak kullanılan programlama dillerini, paket/manifest dosyalarını ve klasör yapısını otomatik olarak tespit eder; ardından düzenlenmeye açık bir `README.md` dosyası üretir. İki üretim modu vardır:

- 🪶 **Heuristic mod (varsayılan):** Tamamen **Python standart kütüphanesi** ile çalışır — sıfır bağımlılık, çevrimdışı, anında.
- 🤖 **AI modu (`--ai`):** Analiz sonucunu ve gerçek kaynak kod parçalarını **Claude**'a göndererek, projenin ne yaptığını anlayan, insan kalitesinde ve bağlama duyarlı bir README üretir.

## ✨ Özellikler

- 🤖 **Claude AI modu** — `--ai` ile analiz + gerçek kaynak kodu Claude'a gönderir; şablon değil, projeyi **anlayan** gerçek bir README üretir (Türkçe/İngilizce).
- 🔍 **Otomatik dil tespiti** — Dosya uzantılarından (`.py`, `.js`, `.ts`, `.php`, `.go`, `.rs`, `.java`, `.kt` ve fazlası) kullanılan dilleri sayarak belirler.
- 📦 **Manifest analizi** — `package.json`, `requirements.txt`, `composer.json`, `go.mod`, `Cargo.toml`, `pom.xml`, `build.gradle` dosyalarını tanıyıp proje adı, açıklama ve bağımlılıkları çıkarır.
- 🌳 **ASCII dosya ağacı** — Klasör yapısını görsel bir ağaç olarak çıkarır; `node_modules`, `venv`, `__pycache__` gibi gürültü ve gizli klasörleri otomatik atlar.
- 🚀 **Akıllı kurulum komutları** — Tespit edilen yığına göre uygun kurulum komutlarını (`npm install`, `pip install -r requirements.txt`, `go mod download`, `cargo build` vb.) önerir.
- 🧩 **Hazır README iskeleti** — Başlık, açıklama, özellikler, teknoloji yığını, kurulum, proje yapısı ve lisans bölümlerini doldurulmuş olarak üretir.
- 🪶 **Sıfır zorunlu bağımlılık** — Heuristic mod yalnızca Python stdlib; AI modu için yalnızca `anthropic` gerekir.
- 🛟 **Zarif fallback** — AI modu (anahtar/paket yoksa veya API hatasında) otomatik olarak heuristic moda düşer; asla çökmez.
- 🖥️ **Temiz CLI** — `argparse` tabanlı arayüz, dosyaya yazma (`-o`) veya ekrana basma (`--stdout`) desteği ve anlamlı hata mesajları.

## 🤖 Claude ile Güçlendirildi (AI Modu)

Heuristic mod hızlı ve bağımlılıksızdır, ancak yapısı gereği yalnızca **iskelet** üretir — projenin gerçekte ne yaptığını bilemez. Gerçek dokümantasyon bir **dil** işidir, şablon işi değil. İşte bu noktada Claude devreye girer:

`--ai` modu, tespit edilen bağlamı (diller, bağımlılıklar, dosya ağacı) **ve giriş noktası kaynak dosyalarından alınan gerçek kod parçalarını** [Claude](https://www.anthropic.com/claude)'a gönderir; Claude da projeyi analiz ederek doğru bir açıklama, gerçekçi kullanım örnekleri ve anlamlı özellik listesi içeren, insan kalitesinde bir README yazar.

```bash
# 1) SDK'yı kurun ve API anahtarınızı ayarlayın
pip install anthropic
export ANTHROPIC_API_KEY="sk-ant-..."        # Windows: setx ANTHROPIC_API_KEY "sk-ant-..."

# 2) Claude ile üretin
python readme_generator.py ./benim-projem --ai
python readme_generator.py ./benim-projem --ai --lang en          # İngilizce
python readme_generator.py ./benim-projem --ai --model claude-opus-4-8   # farklı model
```

> API anahtarı yoksa veya `anthropic` kurulu değilse araç bir uyarı gösterip **heuristic moda geri döner** — üretim asla yarıda kalmaz.

## 🧰 Teknoloji Yığını

| Teknoloji | Açıklama |
| --- | --- |
| **Python 3.8+** | Ana programlama dili |
| **argparse** | Komut satırı arayüzü (stdlib) |
| **json** | `package.json` / `composer.json` ayrıştırma (stdlib) |
| **os / re** | Dosya sistemi gezme ve metin analizi (stdlib) |
| **dataclasses** | Analiz sonuçları için tip güvenli veri modeli (stdlib) |

## 🚀 Kurulum

**Heuristic mod** için yalnızca **Python 3.8+** yeterlidir; harici bağımlılık yoktur.

```bash
# Depoyu klonlayın
git clone https://github.com/servetxt/readme-generator.git
cd readme-generator

# Python sürümünü doğrulayın (3.8+)
python --version
```

**AI modu** için ek olarak Anthropic SDK ve bir API anahtarı gerekir:

```bash
pip install -r requirements.txt          # anthropic
export ANTHROPIC_API_KEY="sk-ant-..."    # Windows: setx ANTHROPIC_API_KEY "sk-ant-..."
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
| `--ai` | Claude API ile insan kalitesinde README üretir |
| `--model` | AI modunda kullanılacak Claude modeli (varsayılan: `claude-sonnet-5`) |
| `--lang` | AI modunda üretim dili: `tr` veya `en` (varsayılan: `tr`) |
| `--api-key` | Anthropic API anahtarı (yoksa `ANTHROPIC_API_KEY` kullanılır) |
| `-h`, `--help` | Yardım metnini gösterir |

## 🗂️ Proje Yapısı

```text
readme-generator/
├── readme_generator.py   # Ana CLI: proje analizi + heuristic README üretimi
├── ai_generator.py       # Claude API ile AI destekli README üretimi
├── requirements.txt      # AI modu bağımlılığı (anthropic)
├── README.md             # Bu dosya
├── LICENSE               # MIT lisans metni
└── .gitignore            # Python için yoksayma kuralları
```

## 🗺️ Yol Haritası

- [ ] Kaynak koddan otomatik "Özellikler" ve "Kullanım" çıkarımının derinleştirilmesi (AI modu)
- [ ] Rozet (badge) önerilerinin tespit edilen CI/test/paket durumuna göre otomatik eklenmesi
- [ ] Çoklu dil çıktısı (tr/en dışında) ve README stil şablonları
- [ ] `pip install` ile kurulabilir paket ve `readme-gen` konsol komutu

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
