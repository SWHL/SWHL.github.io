from __future__ import annotations

import re

_FENCE = re.compile(r"(?ms)^(?P<fence>`{3,}|~{3,})[^\n]*\n.*?^(?P=fence)[ \t]*$")
_INLINE_CODE = re.compile(r"`[^`\n]*`")
_MATH = re.compile(r"(?<!\\)\$\$|\\\(|\\\[|(?<!\\)\$[^\s$][^$\n]*\$")


def _without_code(markdown: str) -> str:
    parts: list[str] = []
    cursor = 0
    for fence in _FENCE.finditer(markdown):
        parts.append(_INLINE_CODE.sub("", markdown[cursor : fence.start()]))
        cursor = fence.end()
    parts.append(_INLINE_CODE.sub("", markdown[cursor:]))
    return "".join(parts)


def on_page_context(context, page, config, nav):
    markdown = getattr(page, "markdown", "") or ""
    context["has_math"] = bool(_MATH.search(_without_code(markdown)))
    return context
