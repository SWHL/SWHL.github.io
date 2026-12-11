from __future__ import annotations

import html
import re
from pathlib import Path
from urllib.parse import unquote, urlparse

_FENCE = re.compile(r"(?ms)^(?P<fence>`{3,}|~{3,})[^\n]*\n.*?^(?P=fence)[ \t]*$")
_IMAGE = re.compile(r"!\[\s*\]\((?P<url>[^\s)]+)(?P<rest>[^)]*)\)")
_FIGURE = re.compile(r"(?s)<figure\b[^>]*>.*?</figure>")
_CAPTION = re.compile(r"(?s)<figcaption\b[^>]*>(.*?)</figcaption>")
_TAG = re.compile(r"<[^>]+>")


def _clean_text(value: str) -> str:
    text = _TAG.sub("", value)
    return re.sub(r"\s+", " ", html.unescape(text)).strip()


def _alt_from_url(url: str) -> str:
    name = Path(unquote(urlparse(url).path)).stem
    name = re.sub(r"^\d{4}-\d{2}-\d{2}[_-]?", "", name)
    name = re.sub(r"[_-]+", " ", name).strip()
    if not name or re.fullmatch(r"[\d\sA-Fa-f-]{8,}", name):
        return "配图"
    return name[:80]


def _alt_for(match: re.Match[str], block: str) -> str:
    for figure in _FIGURE.finditer(block):
        if figure.start() <= match.start() < figure.end():
            caption = _CAPTION.search(figure.group(0))
            if caption:
                text = _clean_text(caption.group(1))
                if text:
                    return text[:80]
    return _alt_from_url(match.group("url"))


def _fill_block(block: str) -> str:
    return _IMAGE.sub(
        lambda m: f"![{_alt_for(m, block)}]({m.group('url')}{m.group('rest')})",
        block,
    )


def on_page_markdown(markdown: str, page, config, files) -> str:
    parts: list[str] = []
    cursor = 0
    for fence in _FENCE.finditer(markdown):
        parts.append(_fill_block(markdown[cursor : fence.start()]))
        parts.append(fence.group(0))
        cursor = fence.end()
    parts.append(_fill_block(markdown[cursor:]))
    return "".join(parts)
