#!/usr/bin/env python3
"""
README Generator — Bir proje klasörünü analiz edip otomatik README.md üretir.

Yazar: Servet Kalaycı | E-posta: servetkalaycii@gmail.com | Web: https://servetkalayci.com | Lisans: MIT

Heuristic mod yalnızca Python standart kütüphanesini kullanır. Verilen
klasördeki dosya uzantılarından programlama dil(ler)ini tespit eder,
paket/manifest dosyalarını tanıyıp proje adı/açıklama/bağımlılık çıkarır,
klasör yapısından ASCII dosya ağacı üretir ve tespit edilen yığına göre
kurulum komutları önerir.

İki üretim modu vardır:
  * Heuristic (varsayılan): çevrimdışı, bağımlılıksız, şablon tabanlı.
  * AI (--ai): analiz sonucunu ve gerçek kaynak parçalarını Claude'a gönderip
    insan kalitesinde, bağlama duyarlı bir README üretir (anthropic + API key).

Kullanım:
    python readme_generator.py <klasör> [-o README.md] [--stdout]
    python readme_generator.py <klasör> --ai            # Claude ile üret
    python readme_generator.py <klasör> --ai --lang en  # İngilizce
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass, field
from datetime import date

# ---------------------------------------------------------------------------
# Sabitler / yapılandırma
# ---------------------------------------------------------------------------

# Uzantı -> insan-okunur dil adı eşlemesi.
LANGUAGE_BY_EXTENSION: dict[str, str] = {
    ".py": "Python",
    ".js": "JavaScript",
    ".mjs": "JavaScript",
    ".cjs": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".jsx": "JavaScript",
    ".php": "PHP",
    ".go": "Go",
    ".rs": "Rust",
    ".java": "Java",
    ".kt": "Kotlin",
    ".kts": "Kotlin",
    ".rb": "Ruby",
    ".swift": "Swift",
    ".c": "C",
    ".h": "C",
    ".cpp": "C++",
    ".cc": "C++",
    ".cs": "C#",
    ".sh": "Shell",
    ".html": "HTML",
    ".css": "CSS",
    ".scss": "SCSS",
    ".vue": "Vue",
    ".dart": "Dart",
    ".sql": "SQL",
    ".r": "R",
    ".scala": "Scala",
    ".ex": "Elixir",
    ".exs": "Elixir",
    ".lua": "Lua",
    ".pl": "Perl",
}

# Manifest dosyaları için, tespit edilen ekosistem ve kurulum komutu.
MANIFEST_FILES: dict[str, str] = {
    "package.json": "Node.js / npm",
    "requirements.txt": "Python / pip",
    "pyproject.toml": "Python",
    "setup.py": "Python",
    "composer.json": "PHP / Composer",
    "go.mod": "Go Modules",
    "Cargo.toml": "Rust / Cargo",
    "pom.xml": "Java / Maven",
    "build.gradle": "Java / Gradle",
    "build.gradle.kts": "Kotlin / Gradle",
    "Gemfile": "Ruby / Bundler",
    "Package.swift": "Swift Package Manager",
}

# Ağaç çıkarılırken ve dil sayımında atlanacak klasör adları.
IGNORED_DIRECTORIES: frozenset[str] = frozenset(
    {
        "node_modules",
        "venv",
        ".venv",
        "env",
        "__pycache__",
        ".git",
        ".svn",
        ".hg",
        "dist",
        "build",
        "target",
        ".idea",
        ".vscode",
        ".next",
        ".nuxt",
        "vendor",
        ".mypy_cache",
        ".pytest_cache",
        ".tox",
        "coverage",
        ".gradle",
        "bin",
        "obj",
    }
)

# ASCII ağacında en fazla gösterilecek girdi (satır kalabalığını önlemek için).
MAX_TREE_ENTRIES: int = 200

# Kurulum komutu önerileri, tespit edilen manifest'e göre.
INSTALL_COMMANDS: dict[str, list[str]] = {
    "package.json": ["npm install", "npm start"],
    "requirements.txt": ["pip install -r requirements.txt"],
    "pyproject.toml": ["pip install ."],
    "setup.py": ["pip install ."],
    "composer.json": ["composer install"],
    "go.mod": ["go mod download", "go build ./..."],
    "Cargo.toml": ["cargo build", "cargo run"],
    "pom.xml": ["mvn install"],
    "build.gradle": ["./gradlew build"],
    "build.gradle.kts": ["./gradlew build"],
    "Gemfile": ["bundle install"],
    "Package.swift": ["swift build"],
}


# ---------------------------------------------------------------------------
# Veri modeli
# ---------------------------------------------------------------------------


@dataclass
class ProjectInfo:
    """Analiz sonucu ortaya çıkan proje bilgisi."""

    name: str
    description: str = ""
    languages: list[tuple[str, int]] = field(default_factory=list)
    manifests: list[str] = field(default_factory=list)
    dependencies: list[str] = field(default_factory=list)
    tree: str = ""
    install_commands: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Analiz fonksiyonları
# ---------------------------------------------------------------------------


def is_ignored_dir(name: str) -> bool:
    """Gizli klasörleri ve gürültü klasörlerini atlamak için yardımcı."""
    if name in IGNORED_DIRECTORIES:
        return True
    # '.' ile başlayan gizli klasörler (ör. .git, .cache) atlanır.
    return name.startswith(".") and name not in {".", ".."}


def detect_languages(root: str) -> list[tuple[str, int]]:
    """Klasörü gezerek uzantı sayımından dilleri tespit eder.

    Dönüş: dosya sayısına göre azalan sırada (dil, sayı) listesi.
    """
    counts: dict[str, int] = {}
    for current, dirs, files in os.walk(root):
        # Gürültü klasörlerini yerinde eleyerek os.walk'ın içine girmesini önle.
        dirs[:] = [d for d in dirs if not is_ignored_dir(d)]
        for file_name in files:
            _, ext = os.path.splitext(file_name)
            language = LANGUAGE_BY_EXTENSION.get(ext.lower())
            if language:
                counts[language] = counts.get(language, 0) + 1
    return sorted(counts.items(), key=lambda item: (-item[1], item[0]))


def find_manifests(root: str) -> list[str]:
    """Kök klasörde tanınan manifest dosyalarını bulur."""
    found: list[str] = []
    try:
        entries = set(os.listdir(root))
    except OSError:
        return found
    for manifest in MANIFEST_FILES:
        if manifest in entries:
            found.append(manifest)
    return found


def _read_text(path: str) -> str:
    """Bir dosyayı güvenli biçimde okur, hata olursa boş string döner."""
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return handle.read()
    except (OSError, UnicodeDecodeError):
        return ""


def parse_package_json(path: str) -> tuple[str, str, list[str]]:
    """package.json'dan ad, açıklama ve bağımlılıkları çıkarır."""
    content = _read_text(path)
    if not content:
        return "", "", []
    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        return "", "", []
    name = str(data.get("name", "") or "")
    description = str(data.get("description", "") or "")
    deps: list[str] = []
    for key in ("dependencies", "devDependencies"):
        block = data.get(key)
        if isinstance(block, dict):
            deps.extend(sorted(block.keys()))
    return name, description, deps


def parse_composer_json(path: str) -> tuple[str, str, list[str]]:
    """composer.json'dan ad, açıklama ve bağımlılıkları çıkarır."""
    content = _read_text(path)
    if not content:
        return "", "", []
    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        return "", "", []
    name = str(data.get("name", "") or "")
    description = str(data.get("description", "") or "")
    deps: list[str] = []
    require = data.get("require")
    if isinstance(require, dict):
        deps = sorted(k for k in require.keys() if k.lower() != "php")
    return name, description, deps


def parse_requirements_txt(path: str) -> list[str]:
    """requirements.txt'ten paket adlarını (sürüm işaretçileri hariç) çıkarır."""
    content = _read_text(path)
    deps: list[str] = []
    for raw in content.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("-"):
            continue
        # 'paket==1.2.3', 'paket>=1.0', 'paket[extra]' gibi durumları ayıkla.
        match = re.match(r"^[A-Za-z0-9_.\-]+", line)
        if match:
            deps.append(match.group(0))
    return deps


def parse_go_mod(path: str) -> tuple[str, list[str]]:
    """go.mod'dan modül adını ve require bloğundaki bağımlılıkları çıkarır."""
    content = _read_text(path)
    name = ""
    deps: list[str] = []
    in_require_block = False
    for raw in content.splitlines():
        line = raw.strip()
        if line.startswith("module "):
            name = line[len("module ") :].strip()
        elif line.startswith("require ("):
            in_require_block = True
        elif in_require_block and line == ")":
            in_require_block = False
        elif in_require_block and line:
            deps.append(line.split()[0])
        elif line.startswith("require ") and "(" not in line:
            parts = line[len("require ") :].split()
            if parts:
                deps.append(parts[0])
    return name, deps


def parse_cargo_toml(path: str) -> tuple[str, str, list[str]]:
    """Cargo.toml'dan ad, açıklama ve bağımlılıkları basitçe çıkarır."""
    content = _read_text(path)
    name = ""
    description = ""
    deps: list[str] = []
    section = ""
    for raw in content.splitlines():
        line = raw.strip()
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip()
            continue
        if section == "package":
            if line.startswith("name"):
                name = _toml_value(line)
            elif line.startswith("description"):
                description = _toml_value(line)
        elif section == "dependencies" and "=" in line and not line.startswith("#"):
            deps.append(line.split("=", 1)[0].strip())
    return name, description, deps


def _toml_value(line: str) -> str:
    """Basit `anahtar = "değer"` satırından değeri ayıklar."""
    if "=" not in line:
        return ""
    value = line.split("=", 1)[1].strip()
    return value.strip('"').strip("'")


def extract_from_manifests(root: str, manifests: list[str]) -> tuple[str, str, list[str]]:
    """Manifestlerden proje adı, açıklama ve birleşik bağımlılık listesi çıkarır."""
    name = ""
    description = ""
    dependencies: list[str] = []

    for manifest in manifests:
        path = os.path.join(root, manifest)
        if manifest == "package.json":
            m_name, m_desc, m_deps = parse_package_json(path)
        elif manifest == "composer.json":
            m_name, m_desc, m_deps = parse_composer_json(path)
        elif manifest == "requirements.txt":
            m_name, m_desc, m_deps = "", "", parse_requirements_txt(path)
        elif manifest == "go.mod":
            module_name, m_deps = parse_go_mod(path)
            # Go modül yolunun son parçasını proje adı olarak al.
            m_name = module_name.rstrip("/").split("/")[-1] if module_name else ""
            m_desc = ""
        elif manifest == "Cargo.toml":
            m_name, m_desc, m_deps = parse_cargo_toml(path)
        else:
            m_name, m_desc, m_deps = "", "", []

        name = name or m_name
        description = description or m_desc
        dependencies.extend(m_deps)

    # Yinelenenleri kaldırıp sırayı koru.
    seen: set[str] = set()
    unique_deps: list[str] = []
    for dep in dependencies:
        if dep and dep not in seen:
            seen.add(dep)
            unique_deps.append(dep)

    return name, description, unique_deps


def build_tree(root: str, max_entries: int = MAX_TREE_ENTRIES) -> str:
    """Klasör yapısından ASCII dosya ağacı üretir.

    Gizli ve gürültü klasörleri atlanır. Girdi sayısı max_entries'i aşarsa
    ağaç kesilir ve bir uyarı satırı eklenir.
    """
    root = os.path.abspath(root)
    lines: list[str] = [os.path.basename(root.rstrip(os.sep)) + os.sep]
    entry_count = [0]  # mutable sayacı iç fonksiyona taşımak için liste.
    truncated = [False]

    def walk(directory: str, prefix: str) -> None:
        if truncated[0]:
            return
        try:
            names = sorted(os.listdir(directory))
        except OSError:
            return
        # Klasörleri önce, dosyaları sonra göster.
        dirs = [n for n in names if os.path.isdir(os.path.join(directory, n)) and not is_ignored_dir(n)]
        files = [n for n in names if os.path.isfile(os.path.join(directory, n))]
        entries = [(n, True) for n in dirs] + [(n, False) for n in files]

        for index, (name, is_dir) in enumerate(entries):
            if entry_count[0] >= max_entries:
                truncated[0] = True
                lines.append(prefix + "└── ... (kısaltıldı)")
                return
            entry_count[0] += 1
            is_last = index == len(entries) - 1
            connector = "└── " if is_last else "├── "
            suffix = os.sep if is_dir else ""
            lines.append(prefix + connector + name + suffix)
            if is_dir:
                extension = "    " if is_last else "│   "
                walk(os.path.join(directory, name), prefix + extension)

    walk(root, "")
    return "\n".join(lines)


def analyze_project(root: str) -> ProjectInfo:
    """Bir proje klasörünü analiz edip ProjectInfo döner."""
    root = os.path.abspath(root)

    languages = detect_languages(root)
    manifests = find_manifests(root)
    manifest_name, description, dependencies = extract_from_manifests(root, manifests)

    # Proje adı: manifest > klasör adı.
    folder_name = os.path.basename(root.rstrip(os.sep)) or "project"
    name = manifest_name or folder_name

    tree = build_tree(root)

    install_commands: list[str] = []
    for manifest in manifests:
        for command in INSTALL_COMMANDS.get(manifest, []):
            if command not in install_commands:
                install_commands.append(command)

    return ProjectInfo(
        name=name,
        description=description,
        languages=languages,
        manifests=manifests,
        dependencies=dependencies,
        tree=tree,
        install_commands=install_commands,
    )


# ---------------------------------------------------------------------------
# README üretimi
# ---------------------------------------------------------------------------


def _title_from_name(name: str) -> str:
    """Paket adını okunur bir başlığa dönüştürür (ör. 'my-app' -> 'My App')."""
    cleaned = re.sub(r"[-_/]+", " ", name).strip()
    if not cleaned:
        return name
    return " ".join(word.capitalize() for word in cleaned.split())


def render_readme(info: ProjectInfo) -> str:
    """ProjectInfo'dan tam bir README.md metni üretir."""
    title = _title_from_name(info.name)
    description = info.description or "_(Proje açıklamasını buraya ekleyin.)_"

    parts: list[str] = []

    # Başlık ve açıklama.
    parts.append(f"# {title}\n")
    parts.append(f"{description}\n")

    # Özellikler (yer tutucu).
    parts.append("## ✨ Özellikler\n")
    parts.append(
        "- _(Öne çıkan özelliği buraya yazın.)_\n"
        "- _(İkinci özelliği buraya yazın.)_\n"
        "- _(Üçüncü özelliği buraya yazın.)_\n"
    )

    # Teknoloji yığını (tespit edilen).
    parts.append("## 🧰 Teknoloji Yığını\n")
    if info.languages:
        parts.append("| Teknoloji | Dosya Sayısı |")
        parts.append("| --- | --- |")
        for language, count in info.languages:
            parts.append(f"| {language} | {count} |")
        parts.append("")
    else:
        parts.append("_(Bilinen bir programlama dili tespit edilemedi.)_\n")

    if info.manifests:
        ecosystems = sorted({MANIFEST_FILES[m] for m in info.manifests})
        parts.append("**Ekosistem:** " + ", ".join(ecosystems) + "\n")

    # Bağımlılıklar (varsa).
    if info.dependencies:
        shown = info.dependencies[:20]
        parts.append("## 📦 Bağımlılıklar\n")
        parts.append("\n".join(f"- `{dep}`" for dep in shown))
        if len(info.dependencies) > len(shown):
            remaining = len(info.dependencies) - len(shown)
            parts.append(f"- _(+{remaining} bağımlılık daha)_")
        parts.append("")

    # Kurulum.
    parts.append("## 🚀 Kurulum\n")
    if info.install_commands:
        parts.append("```bash")
        parts.append(f"# Depoyu klonlayın veya proje klasörüne girin")
        parts.append(f"cd {info.name}")
        parts.append("")
        parts.extend(info.install_commands)
        parts.append("```\n")
    else:
        parts.append(
            "```bash\n"
            "# Bu proje için kurulum adımlarını buraya ekleyin\n"
            "```\n"
        )

    # Proje yapısı.
    parts.append("## 🗂️ Proje Yapısı\n")
    parts.append("```text")
    parts.append(info.tree)
    parts.append("```\n")

    # Lisans.
    parts.append("## ⚖️ Lisans\n")
    parts.append(
        "Bu proje MIT Lisansı ile lisanslanmıştır. Ayrıntılar için `LICENSE` "
        "dosyasına bakın.\n"
    )

    # Alt bilgi.
    parts.append("---\n")
    parts.append(
        "> Bu README, [README Generator](https://servetkalayci.com) aracıyla "
        "otomatik olarak üretilmiştir.\n"
    )

    return "\n".join(parts)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    """argparse CLI ayrıştırıcısını kurar."""
    parser = argparse.ArgumentParser(
        prog="readme_generator.py",
        description="Bir proje klasörünü analiz edip otomatik README.md üretir.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Örnekler:\n"
            "  python readme_generator.py .\n"
            "  python readme_generator.py ./benim-projem -o README.md\n"
            "  python readme_generator.py ./benim-projem --stdout\n"
        ),
    )
    parser.add_argument(
        "folder",
        help="Analiz edilecek proje klasörünün yolu",
    )
    parser.add_argument(
        "-o",
        "--output",
        default="README.md",
        help="Çıktı dosyasının adı (varsayılan: README.md)",
    )
    parser.add_argument(
        "--stdout",
        action="store_true",
        help="Üretilen README'yi dosyaya yazmak yerine ekrana bas",
    )
    parser.add_argument(
        "--ai",
        action="store_true",
        help="Claude API ile insan kalitesinde README üret (anthropic + ANTHROPIC_API_KEY gerekir)",
    )
    parser.add_argument(
        "--model",
        default="claude-sonnet-5",
        help="AI modunda kullanılacak Claude modeli (varsayılan: claude-sonnet-5)",
    )
    parser.add_argument(
        "--lang",
        choices=("tr", "en"),
        default="tr",
        help="AI modunda üretim dili: tr veya en (varsayılan: tr)",
    )
    parser.add_argument(
        "--api-key",
        default=None,
        help="Anthropic API anahtarı (verilmezse ANTHROPIC_API_KEY ortam değişkeni kullanılır)",
    )
    return parser


def _ensure_utf8_stdout() -> None:
    """stdout/stderr'i UTF-8'e ayarlar; eski konsollarda sessizce geçer."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (ValueError, OSError):
                pass


def main(argv: list[str] | None = None) -> int:
    """Programın giriş noktası. Başarıda 0, hatada sıfırdan farklı döner."""
    # Windows konsolunda emoji/UTF-8 karakterlerin düzgün basılması için
    # standart çıktının kodlamasını UTF-8'e sabitle (destekleniyorsa).
    _ensure_utf8_stdout()

    parser = build_parser()
    args = parser.parse_args(argv)

    folder = args.folder
    if not os.path.exists(folder):
        print(f"Hata: '{folder}' bulunamadı.", file=sys.stderr)
        return 1
    if not os.path.isdir(folder):
        print(f"Hata: '{folder}' bir klasör değil.", file=sys.stderr)
        return 1

    try:
        info = analyze_project(folder)
    except OSError as error:
        print(f"Hata: klasör analiz edilemedi: {error}", file=sys.stderr)
        return 1

    # Üretim modu: --ai verilirse Claude ile, aksi halde (veya AI hatasında)
    # çevrimdışı heuristic üretime geri dönülür.
    mode = "heuristic"
    if args.ai:
        try:
            from ai_generator import generate_with_claude, AIGenerationError

            try:
                readme = generate_with_claude(
                    info,
                    folder,
                    model=args.model,
                    lang=args.lang,
                    api_key=args.api_key,
                )
                mode = f"Claude ({args.model})"
            except AIGenerationError as ai_error:
                print(f"⚠ AI modu kullanılamadı: {ai_error}", file=sys.stderr)
                print("  Heuristic moda geri dönülüyor.", file=sys.stderr)
                readme = render_readme(info)
        except ImportError:
            print("⚠ ai_generator modülü içe aktarılamadı; heuristic mod.", file=sys.stderr)
            readme = render_readme(info)
    else:
        readme = render_readme(info)

    if args.stdout:
        print(readme)
        return 0

    output_path = args.output
    # Çıktı yolu göreliyse, hedef klasörün içine değil, çalışılan dizine yazılır.
    try:
        with open(output_path, "w", encoding="utf-8") as handle:
            handle.write(readme)
    except OSError as error:
        print(f"Hata: '{output_path}' yazılamadı: {error}", file=sys.stderr)
        return 1

    language_summary = ", ".join(lang for lang, _ in info.languages[:3]) or "belirlenemedi"
    print(f"✔ README oluşturuldu: {output_path}")
    print(f"  Mod: {mode}")
    print(f"  Proje: {info.name}")
    print(f"  Diller: {language_summary}")
    if info.manifests:
        print(f"  Manifestler: {', '.join(info.manifests)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
