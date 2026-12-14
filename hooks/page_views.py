# -*- encoding: utf-8 -*-
"""在文章页元信息栏注入阅读数，由 counter.js 填入实际数值。"""
import re

# Material Design eye 图标（与 md-source-file 其他 fact 风格一致）
EYE_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
    '<path d="M12 4.5C7 4.5 2.73 7.61 1 12c1.73 4.39 6 7.5 11 7.5'
    's9.27-3.11 11-7.5c-1.73-4.39-6-7.5-11-7.5M12 17c-2.76 0-5-2.24-5-5'
    's2.24-5 5-5 5 2.24 5 5-2.24 5-5 5m0-8c-1.66 0-3 1.34-3 3'
    's1.34 3 3 3 3-1.34 3-3-1.34-3-3-3z"/></svg>'
)

# 放进 md-source-file 元信息栏，与"最后更新/创建日期/贡献者"并列
VIEW_FACT = (
    '<span class="md-source-file__fact">'
    '<span class="md-icon" title="阅读数">' + EYE_SVG + '</span>'
    '<span>阅读数：<span id="page-view-count">-</span> 次</span>'
    '</span>'
)

# 降级：无元信息栏时插到 h1 后
VIEW_FALLBACK = (
    '<p class="page-views">'
    '本文阅读数：<span id="page-view-count">-</span> 次'
    '</p>'
)


def on_post_page(output_content: str, page, config, **kwargs) -> str:
    # MkDocs 中 src_uri 挂在 page.file 上
    src = (getattr(getattr(page, "file", None), "src_uri", "") or "").replace("\\", "/")
    if not any(src.startswith(p) for p in ("blog/", "weekly/posts/", "life/")):
        return output_content
    if "page-view-count" in output_content:  # 幂等
        return output_content

    # 优先注入元信息栏
    match = re.search(r'(<aside class="md-source-file">)', output_content)
    if match:
        return output_content[: match.end()] + VIEW_FACT + output_content[match.end():]

    # 降级：标题后
    match = re.search(r"(<h1[^>]*>.*?</h1>)", output_content, re.DOTALL)
    if match:
        return output_content[: match.end()] + VIEW_FALLBACK + output_content[match.end():]
    return output_content
