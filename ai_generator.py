#!/usr/bin/env python3
"""
AI destekli README üretimi — Anthropic Claude API kullanır.

Yazar: Servet Kalaycı | E-posta: servetkalaycii@gmail.com | Web: https://servetkalayci.com | Lisans: MIT

Bu modül, analiz edilen proje bağlamını (diller, manifestler, bağımlılıklar,
dosya ağacı ve seçili kaynak dosya parçaları) Claude'a göndererek insan
kalitesinde, bağlama duyarlı bir README üretir.

Gereksinim: `anthropic` paketi ve bir ANTHROPIC_API_KEY ortam değişkeni.
"""

from __future__ import annotations

import os

# readme_generator ile döngüsel içe aktarmayı önlemek için buradan içe alıyoruz;
# readme_generator, bu modülü yalnızca --ai kullanıldığında (tembel) içe aktarır.
from readme_generator import ProjectInfo, is_ignored_dir

# Varsayılan model — istenirse CLI'dan --model ile değiştirilebilir.
DEFAULT_MODEL = "claude-sonnet-5"

MAX_SOURCE_FILES = 6
MAX_CHARS_PER_FILE = 2500
MAX_TOTAL_SOURCE_CHARS = 15000
MAX_OUTPUT_TOKENS = 4096

# Giriş noktası olma olasılığı yüksek dosyalar (önce bunlar okunur).
PRIORITY_FILENAMES: tuple[str, ...] = (
    "main.py", "app.py", "cli.py", "__main__.py",
    "index.js", "index.ts", "app.js", "server.js",
    "main.go", "main.rs", "index.php", "Program.cs", "Main.java",
)

SOURCE_EXTENSIONS: tuple[str, ...] = (
    ".py", ".js", ".ts", ".tsx", ".jsx", ".go", ".rs", ".php",
    ".java", ".kt", ".rb", ".swift", ".c", ".cpp", ".cs",
)


class AIGenerationError(RuntimeError):
    """AI README üretimi sırasında oluşan (kurtarılabilir) hatalar."""


def _read_text(path: str, limit: int) -> str:
    """Bir dosyayı en fazla `limit` karakter olacak şekilde güvenli okur."""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            return handle.read(limit)
    except OSError:
        return ""


def collect_source_snippets(root: str) -> list[tuple[str, str]]:
    """Projeden temsili kaynak dosya parçaları toplar.

    Giriş noktası olması muhtemel dosyalara öncelik verir; toplam karakter
    bütçesini aşmadan en fazla MAX_SOURCE_FILES dosya döndürür.
    """
    root = os.path.abspath(root)
    candidates: list[str] = []
    for current, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if not is_ignored_dir(d)]
        for file_name in files:
            _, ext = os.path.splitext(file_name)
            if ext.lower() in SOURCE_EXTENSIONS:
                candidates.append(os.path.join(current, file_name))

    def priority(path: str) -> tuple[int, int]:
        base = os.path.basename(path).lower()
        is_priority = 0 if base in PRIORITY_FILENAMES else 1
        depth = path.count(os.sep)
        return (is_priority, depth)

    candidates.sort(key=priority)

    snippets: list[tuple[str, str]] = []
    total = 0
    for path in candidates:
        if len(snippets) >= MAX_SOURCE_FILES or total >= MAX_TOTAL_SOURCE_CHARS:
            break
        content = _read_text(path, MAX_CHARS_PER_FILE)
        if not content.strip():
            continue
        rel = os.path.relpath(path, root)
        snippets.append((rel, content))
        total += len(content)
    return snippets


def _system_prompt(lang: str) -> str:
    if lang == "en":
        return (
            "You are a senior software engineer and technical writer. "
            "You write excellent, accurate, professional README.md files that "
            "reflect what the code actually does. Output ONLY the raw Markdown "
            "of the README — no preamble, no explanations, and no surrounding "
            "code fences."
        )
    return (
        "Sen kıdemli bir yazılım mühendisi ve teknik dokümantasyon uzmanısın. "
        "Kodun gerçekte ne yaptığını yansıtan, mükemmel, doğru ve profesyonel "
        "README.md dosyaları yazarsın. YALNIZCA README'nin ham Markdown metnini "
        "döndür — önsöz, açıklama veya dışını saran kod bloğu olmasın."
    )


def _build_user_prompt(info: ProjectInfo, snippets: list[tuple[str, str]], lang: str) -> str:
    languages = ", ".join(f"{name} ({count})" for name, count in info.languages) or "—"
    manifests = ", ".join(info.manifests) or "—"
    deps = ", ".join(info.dependencies[:30]) or "—"
    install = "\n".join(info.install_commands) or "—"

    snippet_blocks: list[str] = []
    for rel, content in snippets:
        snippet_blocks.append(f"### {rel}\n```\n{content}\n```")
    snippets_text = "\n\n".join(snippet_blocks) or "(kaynak dosya bulunamadı)"

    if lang == "en":
        instructions = (
            "Write a complete, professional README.md in ENGLISH for the project "
            "described below. Requirements:\n"
            "- A centered title (project name as a readable heading) and a one-line tagline.\n"
            "- A few relevant shields.io static badges based on the detected stack and MIT license.\n"
            "- A description that INFERS what the project does from the source code (do not leave placeholders).\n"
            "- A '## Features' section with concrete, inferred features.\n"
            "- A '## Tech Stack' section (use the detected languages/ecosystem).\n"
            "- A '## Installation' section using the detected install commands.\n"
            "- A '## Usage' section with realistic examples inferred from the entry points / CLI.\n"
            "- A '## Project Structure' section containing the provided file tree verbatim inside a ```text code block.\n"
            "- A '## License' section (MIT).\n"
            "- End with the exact footer line: "
            "'> This README was generated with README Generator, powered by Claude.'\n"
            "- If the source clearly indicates an author, add an author section; otherwise omit personal author details.\n"
        )
    else:
        instructions = (
            "Aşağıda tanımlanan proje için TÜRKÇE, eksiksiz ve profesyonel bir "
            "README.md yaz. Gereksinimler:\n"
            "- Ortalanmış bir başlık (proje adı okunur bir başlık olarak) ve tek satırlık tagline.\n"
            "- Tespit edilen yığına ve MIT lisansına göre birkaç uygun shields.io statik badge.\n"
            "- Projenin ne yaptığını KAYNAK KODDAN çıkararak yazılmış bir açıklama (yer tutucu bırakma).\n"
            "- Somut, çıkarımsal maddelerle bir '## ✨ Özellikler' bölümü.\n"
            "- Tespit edilen dilleri/ekosistemi kullanan bir '## 🧰 Teknoloji Yığını' bölümü.\n"
            "- Tespit edilen kurulum komutlarını kullanan bir '## 🚀 Kurulum' bölümü.\n"
            "- Giriş noktalarından/CLI'dan çıkarılmış gerçekçi örneklerle bir '## 🎮 Kullanım' bölümü.\n"
            "- Verilen dosya ağacını AYNEN bir ```text kod bloğu içinde koyan bir '## 🗂️ Proje Yapısı' bölümü.\n"
            "- Bir '## ⚖️ Lisans' bölümü (MIT).\n"
            "- Şu satırla bitir (aynen): "
            "'> Bu README, README Generator ile Claude kullanılarak üretilmiştir.'\n"
            "- Kaynak açıkça bir yazar belirtiyorsa yazar bölümü ekle; aksi halde kişisel yazar bilgisi ekleme.\n"
        )

    return (
        f"{instructions}\n"
        "----- PROJE BAĞLAMI -----\n"
        f"Proje adı: {info.name}\n"
        f"Mevcut açıklama (varsa): {info.description or '—'}\n"
        f"Tespit edilen diller: {languages}\n"
        f"Manifest dosyaları: {manifests}\n"
        f"Bağımlılıklar: {deps}\n"
        f"Kurulum komutları:\n{install}\n\n"
        "----- DOSYA AĞACI -----\n"
        f"```text\n{info.tree}\n```\n\n"
        "----- KAYNAK KOD PARÇALARI -----\n"
        f"{snippets_text}\n"
    )


def _strip_code_fence(text: str) -> str:
    """Model tüm çıktıyı ```markdown ... ``` içine sardıysa dış bloğu ayıklar."""
    stripped = text.strip()
    if stripped.startswith("```"):
        lines = stripped.splitlines()
        if len(lines) >= 2 and lines[0].startswith("```") and lines[-1].strip() == "```":
            return "\n".join(lines[1:-1]).strip() + "\n"
    return stripped + "\n"


def generate_with_claude(
    info: ProjectInfo,
    root: str,
    model: str = DEFAULT_MODEL,
    lang: str = "tr",
    api_key: str | None = None,
) -> str:
    """Claude API ile bağlama duyarlı bir README üretir.

    Hata durumunda (paket yok, anahtar yok, API hatası) AIGenerationError
    fırlatır — çağıran taraf heuristic üretime geri dönebilir.
    """
    try:
        from anthropic import Anthropic
    except ImportError as exc:  # pragma: no cover - opsiyonel bağımlılık
        raise AIGenerationError(
            "AI modu için 'anthropic' paketi gerekli. Kurulum: pip install anthropic"
        ) from exc

    key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise AIGenerationError(
            "ANTHROPIC_API_KEY bulunamadı. Ortam değişkenini ayarlayın veya --api-key verin."
        )

    snippets = collect_source_snippets(root)
    system = _system_prompt(lang)
    user_prompt = _build_user_prompt(info, snippets, lang)

    try:
        client = Anthropic(api_key=key)
        response = client.messages.create(
            model=model,
            max_tokens=MAX_OUTPUT_TOKENS,
            system=system,
            messages=[{"role": "user", "content": user_prompt}],
        )
    except Exception as exc:  # Ağ/kimlik/model hatalarını tek noktada sarmala.
        raise AIGenerationError(f"Claude API isteği başarısız: {exc}") from exc

    text = "".join(
        getattr(block, "text", "") for block in response.content
        if getattr(block, "type", "") == "text"
    ).strip()

    if not text:
        raise AIGenerationError("Claude boş yanıt döndürdü.")

    return _strip_code_fence(text)
