# -*- encoding: utf-8 -*-
"""在文章页注入阅读数占位元素，由 counter.js 填入实际数值。
- 博客文章（blog/、weekly/posts/）：注入左侧「元数据」列表
- 普通文章（life/）：注入文末事实栏首位，与其他图标并列
"""
import re

# Material Design eye 图标
EYE_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
    '<path d="M12 4.5C7 4.5 2.73 7.61 1 12c1.73 4.39 6 7.5 11 7.5'
    's9.27-3.11 11-7.5c-1.73-4.39-6-7.5-11-7.5M12 17c-2.76 0-5-2.24-5-5'
    's2.24-5 5-5 5 2.24 5 5-2.24 5-5 5m0-8c-1.66 0-3 1.34-3 3'
    's1.34 3 3 3 3-1.34 3-3-1.34-3-3-3z"/></svg>'
)

# 侧边栏元数据列表形式（博客文章）
VIEW_META_ITEM = (
    '<li class="md-nav__item md-post__views">'
    '<div class="md-nav__link">'
    + EYE_SVG
    + '<span class="md-ellipsis">阅读数：<span id="page-view-count">-</span> 次</span>'
    '</div>'
    '</li>'
)

# 文末事实栏形式（普通文章）
VIEW_FACT = (
    '<span class="md-source-file__fact">'
    '<span class="md-icon" title="阅读数">' + EYE_SVG + '</span>'
    '<span>阅读数：<span id="page-view-count">-</span> 次</span>'
    '</span>'
)

# 无事实栏时的降级形式
VIEW_BOTTOM = (
    '<p class="page-views page-views--bottom">'
    '<span class="md-icon" title="阅读数">' + EYE_SVG + '</span>'
    '本文阅读数：<span id="page-view-count">-</span> 次'
    '</p>'
)

BLOG_PREFIXES = ("blog/", "weekly/posts/")
ARTICLE_PREFIXES = ("life/",)


def on_post_page(output_content: str, page, config, **kwargs) -> str:
    # MkDocs 中 src_uri 挂在 page.file 上
    src = (getattr(getattr(page, "file", None), "src_uri", "") or "").replace("\\", "/")
    if "page-view-count" in output_content:  # 幂等
        return output_content

    # 博客文章 → 左侧元数据列表
    if any(src.startswith(p) for p in BLOG_PREFIXES):
        return _insert_meta(output_content)

    # 普通文章 → 文末事实栏首位
    if any(src.startswith(p) for p in ARTICLE_PREFIXES):
        return _insert_fact(output_content)

    return output_content


def _insert_fact(output_content: str) -> str:
    # 插到 md-source-file 开头，排在日期、贡献者等事实之前
    match = re.search(r'(<aside class="md-source-file">)', output_content)
    if match:
        return output_content[: match.end()] + VIEW_FACT + output_content[match.end():]
    return _insert_bottom(output_content)  # 页面结构缺失时降级


def _insert_meta(output_content: str) -> str:
    # 插到 md-post__meta 内层列表末尾，与日期、分类、阅读时间并列
    match = re.search(
        r'(<ul class="md-post__meta md-nav__list">[\s\S]*?<ul class="md-nav__list">)'
        r'([\s\S]*?)(</ul>)',
        output_content,
    )
    if match:
        return output_content[: match.start(3)] + VIEW_META_ITEM + output_content[match.start(3):]
    return _insert_bottom(output_content)  # 页面结构缺失时降级


def _insert_bottom(output_content: str) -> str:
    # 插到 </article> 前（正文末尾、评论之上）
    idx = output_content.rfind("</article>")
    if idx > 0:
        return output_content[:idx] + VIEW_BOTTOM + output_content[idx:]
    # 无 article 时降级到 h1 后
    match = re.search(r"(<h1[^>]*>.*?</h1>)", output_content, re.DOTALL)
    if match:
        return output_content[: match.end()] + VIEW_BOTTOM + output_content[match.end() :]
    return output_content
