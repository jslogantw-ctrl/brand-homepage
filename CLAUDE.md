# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

This is a Python CLI tool that batch-publishes Markdown articles to WordPress via the WordPress REST API. The entire codebase is a single script (`publish_to_wordpress.py`) plus article templates.

## Setup

```bash
pip install -r requirements.txt
cp config.example.json config.json
# Edit config.json with WordPress URL, username, and app_password
```

`config.json` is gitignored — never commit it. The `app_password` field accepts the space-separated format directly from WordPress (spaces are stripped internally at `publish_to_wordpress.py:76`).

## Commands

```bash
# Preview articles without publishing (lists titles, statuses, tags, categories)
python publish_to_wordpress.py --dry-run

# Publish all articles in articles/
python publish_to_wordpress.py

# Custom paths
python publish_to_wordpress.py --config path/to/config.json --articles-dir path/to/articles/
```

There is no test suite and no linter configured.

## Architecture

All logic lives in `publish_to_wordpress.py` in three layers:

1. **Config loading** (`load_config`): reads `config.json`
2. **Article parsing** (`parse_article`, `FRONTMATTER_RE`): strips YAML front matter via regex, converts remaining Markdown to HTML using the `markdown` library (falls back to raw text if not installed)
3. **WordPress API client** (`WordPressPublisher`): authenticates via HTTP Basic Auth with an app password, resolves category/tag names to IDs (auto-creating terms if they don't exist), then POSTs to `/wp-json/wp/v2/posts`

The `main()` function handles CLI args, validates paths, and orchestrates the above in order: load config → scan `articles/*.md` → test connection → publish each file.

## Article Format

Articles in `articles/` must be `.md` files with YAML front matter:

```markdown
---
title: "Article title"
status: publish        # or draft
categories:
  - Category Name
tags:
  - Tag One
excerpt: "Summary text"
slug: "optional-url-slug"
---

Markdown content here...
```

All front matter fields are optional. Missing `title` falls back to the filename stem; missing `status` falls back to the `defaults.status` in `config.json` (default: `"publish"`).

## Language Convention

All user-facing strings, comments, and documentation in this repository are written in Traditional Chinese (zh-TW). Maintain this convention when adding output messages or comments.
