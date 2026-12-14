# -*- encoding: utf-8 -*-
"""在文章页标题下方注入阅读数占位元素，由 counter.js 填入实际数值。"""
import re


def on_post_page(output_content: str, page, config, **kwargs) -> str:
    # 只处理文章页（有 h1 且属于 blog/weekly/life 文章路径）
    # MkDocs 中 src_uri 挂在 page.file 上，不是 page 上
    src = (getattr(getattr(page, "file", None), "src_uri", "") or "").replace("\\", "/")
    if not any(src.startswith(p) for p in ("blog/", "weekly/posts/", "life/")):
        return output_content
    if src.endswith("/index.md") and src.count("/") == 0:
        return output_content

    badge = (
        '<p class="page-views">'
        '本文阅读数：<span id="page-view-count">-</span> 次'
        "</p>"
    )
    # 插到第一个 <h1 ...>...</h1> 之后（Material 文章页标题）
    pattern = re.compile(r"(<h1[^>]*>.*?</h1>)", re.DOTALL)
    match = pattern.search(output_content)
    if not match:
        return output_content
    return output_content[: match.end()] + badge + output_content[match.end() :]
