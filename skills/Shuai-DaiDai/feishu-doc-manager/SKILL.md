---
name: feishu-doc-manager
description: |
  📄 Feishu Doc Manager | 飞书文档管理器
  
  Seamlessly publish Markdown content to Feishu Docs with automatic formatting.
  Solves key pain points: Markdown table conversion, permission management, batch writing.
  
  将 Markdown 内容无缝发布到飞书文档，自动渲染格式。
  解决核心痛点：Markdown 表格转换、权限管理、批量写入。
  
author: Shuai-DaiDai
source: https://github.com/Shuai-DaiDai/feishu-doc-manager
---

# 📄 Feishu Doc Manager | 飞书文档管理器

> Seamlessly publish Markdown content to Feishu Docs with automatic formatting.
> 
> 将 Markdown 内容无缝发布到飞书文档，自动渲染格式。

## 🎯 Problems Solved | 解决的痛点

Based on real-world publishing experience | 基于实际发布经验：

| Pain Point | Solution | 痛点 | 解决方案 |
|------------|----------|------|----------|
| ❌ **Markdown tables don't render** | ✅ Auto-convert to formatted lists | Markdown 表格无法渲染 | 自动转换为格式化列表 |
| ❌ **Permission management complexity** | ✅ One-click collaborator management | 权限管理复杂 | 一键协作者管理 |
| ❌ **Long content causes 400 errors** | ✅ Auto-split and batch write | 长内容导致 400 错误 | 自动分段批量写入 |
| ❌ **Formatting inconsistencies** | ✅ `write`/`append` auto-render Markdown | 格式不一致 | write/append 自动渲染 |

## ✨ Key Features | 核心功能

- 📝 **Smart Markdown Publishing** - Automatic formatting when using `write`/`append`
- 🔐 **Permission Management** - Add/remove collaborators with one command
- 📄 **Document Operations** - Create, write, append, update blocks

## 🚀 Quick Start | 快速开始

```bash
git clone https://github.com/Shuai-DaiDai/feishu-doc-manager.git
```

## 📋 Supported Markdown | 支持的 Markdown

| Markdown | Result |
|----------|--------|
| `# Title` | Heading 1 |
| `- Item` | Bullet list |
| `**bold**` | **Bold** |
| `> quote` | Blockquote |

## 🔧 Important Distinction | 重要区分

**Use `write`/`append` for Markdown**, not `update_block`:

| Feature | `write`/`append` | `update_block` |
|---------|------------------|----------------|
| Markdown Rendering | ✅ Yes | ❌ No (plain text) |

## 📦 Required Permissions | 必需权限

- `docx:document`
- `docx:document:write_only`
- `docs:permission.member`

## 📄 Source

https://github.com/Shuai-DaiDai/feishu-doc-manager
