---
title: "VSCode 中如何使用 Astral 的 ty 类型检查器"
canonical_url: "https://swhl.github.io/latest/main/blog/vscode-use-astral-ty-type-checker/"
markdown_url: "https://swhl.github.io/latest/main/blog/vscode-use-astral-ty-type-checker.md"
description: "在 12 月 1 号 时，Astral 团队发布了博客：ty 1.0，标志着 ty 这个工具初步步入成熟阶段。对于我来说，1.0 版本也是可以尝鲜使用了。"
---

# VSCode 中如何使用 Astral 的 ty 类型检查器

> Canonical URL: https://swhl.github.io/latest/main/blog/vscode-use-astral-ty-type-checker/
> Markdown URL: https://swhl.github.io/latest/main/blog/vscode-use-astral-ty-type-checker.md

<!-- more -->

在 12 月 1 号 时，Astral 团队发布了博客：[ty 1.0](https://astral.sh/blog/ty-1.0)，标志着 ty 这个工具初步步入成熟阶段。对于我来说，1.0 版本也是可以尝鲜使用了。

很久之前，我尝试过 mypy 工具，体验不是太好。因为项目大的时候，mypy 速度太慢了。后来就一直使用 Pylance 工具了，Pylance 内置的类型检查来自 Pyright 项目，整体体验还可以。

昨天正好看到 ty 1.0 的消息，于是就调研了一下怎么在现有 VSCode 中配置使用 ty。

经过比较发现，ty 1.0 还不能完全替代 Pylance 的全部功能，毕竟 Pylance 是微软 VSCode Python 生态的官方配套扩展。

最终，我使用的方案是 Pylance + ty 结合使用，也算是作为过渡了。

配置方法：

1. VSCode 中安装 ty 插件，目前 ty 插件已经集成了 ty 1.1.0 版本了。

    ![配图](https://raw.githubusercontent.com/SWHL/SWHL.github.io-Assets/main/images/ec/13/ec13642b73bb5a6e939da2d63d87e8f6af3bb515e04391c93bec1b39f0b026e5.jpg)

2. `settings.json` 中配置：

    ```json
    "python.languageServer": "Pylance",
    "ty.disableLanguageServices": true,
    ```

最终是 Pylance 插件 + ty 插件都安装到 VSCode 上。

