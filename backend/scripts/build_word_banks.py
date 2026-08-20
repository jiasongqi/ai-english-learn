"""从公开词表生成内置 CET-4 / CET-6 JSON 词库。"""

from __future__ import annotations

import json
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "app" / "data" / "word_banks"

SOURCES = {
    "cet4": "https://raw.githubusercontent.com/KyleBing/english-vocabulary/master/3%20%E5%9B%9B%E7%BA%A7-%E4%B9%B1%E5%BA%8F.txt",
    "cet6": "https://raw.githubusercontent.com/KyleBing/english-vocabulary/master/4%20%E5%85%AD%E7%BA%A7-%E4%B9%B1%E5%BA%8F.txt",
}

WORD_RE = re.compile(r"^([A-Za-z][A-Za-z\-']{1,})\s+(.+)$")
POS_RE = re.compile(
    r"\b(n|v|vi|vt|adj|adv|prep|conj|pron|art|num|int|aux|pl|abbr|det|modal)\.\s*",
    re.I,
)
CEFR = {"cet4": "B1", "cet6": "C1"}


def parse_line(line: str, cefr: str) -> dict | None:
    line = line.strip()
    if not line:
        return None
    match = WORD_RE.match(line)
    if not match:
        return None
    word, rest = match.group(1), match.group(2)
    pos_parts = [part.lower() for part in POS_RE.findall(rest)]
    pos = "/".join(f"{part}." for part in dict.fromkeys(pos_parts)) if pos_parts else ""
    meaning = re.sub(r"\s+", " ", POS_RE.sub(" ", rest)).strip(" ;,")
    if not meaning:
        meaning = rest.strip()
    return {"word": word.lower(), "pos": pos, "meaning": meaning, "cefr": cefr}


def parse_text(text: str, cefr: str) -> list[dict]:
    seen: set[str] = set()
    items: list[dict] = []
    for line in text.splitlines():
        item = parse_line(line, cefr)
        if not item:
            continue
        key = item["word"]
        if key in seen:
            continue
        seen.add(key)
        items.append(item)
    items.sort(key=lambda row: row["word"])
    return items


def fetch(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": "ai-english-learn-wordbank/1.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read().decode("utf-8")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for bank, url in SOURCES.items():
        items = parse_text(fetch(url), CEFR[bank])
        path = OUT_DIR / f"{bank}.json"
        path.write_text(json.dumps(items, ensure_ascii=False, indent=0), encoding="utf-8")
        print(f"{bank}: {len(items)} words -> {path}")


if __name__ == "__main__":
    main()
