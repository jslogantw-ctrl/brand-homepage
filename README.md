# WordPress 自動上架工具

自動將資料夾內的 Markdown 文章批次上架到 WordPress。

## 快速開始

### 1. 安裝依賴

```bash
pip install -r requirements.txt
```

### 2. 建立設定檔

```bash
cp config.example.json config.json
```

編輯 `config.json`，填入你的 WordPress 資訊：

| 欄位 | 說明 |
|------|------|
| `url` | 你的 WordPress 網址，例如 `https://example.com` |
| `username` | WordPress 登入帳號 |
| `app_password` | 應用程式密碼（見下方說明） |

#### 如何取得應用程式密碼

1. 登入 WordPress 後台
2. 右上角點你的頭像 → **編輯個人資料**
3. 捲到最下方找到「**應用程式密碼**」
4. 輸入任意名稱（例如「自動上架工具」）→ 點「**新增應用程式密碼**」
5. 複製那串密碼貼到 `config.json`

### 3. 準備文章

在 `articles/` 資料夾放你的 `.md` 文章，格式如下：

```markdown
---
title: "文章標題"
status: publish        # publish = 立刻上架，draft = 草稿
categories:
  - 分類名稱
tags:
  - 標籤一
  - 標籤二
excerpt: "文章摘要"
---

這裡是文章內文...
```

### 4. 執行

```bash
# 先模擬看看（不會真的上架）
python publish_to_wordpress.py --dry-run

# 正式上架
python publish_to_wordpress.py
```

## 參數說明

| 參數 | 說明 |
|------|------|
| `--dry-run` | 模擬執行，列出文章但不上架 |
| `--articles-dir <路徑>` | 指定文章資料夾（預設 `articles/`） |
| `--config <路徑>` | 指定設定檔（預設 `config.json`） |
