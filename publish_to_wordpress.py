#!/usr/bin/env python3
"""
WordPress 自動上架腳本
用法: python publish_to_wordpress.py [--dry-run] [--articles-dir ./articles]
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path

import requests
from requests.auth import HTTPBasicAuth

try:
    import yaml
except ImportError:
    print("請先安裝依賴: pip install -r requirements.txt")
    sys.exit(1)

try:
    import markdown
except ImportError:
    markdown = None


# ── 讀取設定 ─────────────────────────────────────────────

def load_config(config_path: str) -> dict:
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


# ── 解析 Markdown 文章 ────────────────────────────────────

FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)


def parse_article(filepath: Path) -> dict:
    """解析帶有 YAML front matter 的 Markdown 文章。"""
    text = filepath.read_text(encoding="utf-8")

    meta = {}
    body = text

    m = FRONTMATTER_RE.match(text)
    if m:
        meta = yaml.safe_load(m.group(1)) or {}
        body = text[m.end():]

    # 將 Markdown 轉成 HTML（如果有安裝 markdown 套件）
    if markdown:
        content_html = markdown.markdown(body, extensions=["extra", "nl2br"])
    else:
        content_html = body  # 保持原始格式

    return {
        "title": meta.get("title", filepath.stem),
        "content": content_html,
        "status": meta.get("status", "publish"),
        "excerpt": meta.get("excerpt", ""),
        "categories_names": meta.get("categories", []),
        "tags_names": meta.get("tags", []),
        "slug": meta.get("slug", ""),
    }


# ── WordPress REST API ────────────────────────────────────

class WordPressPublisher:
    def __init__(self, url: str, username: str, app_password: str):
        self.base = url.rstrip("/")
        self.auth = HTTPBasicAuth(username, app_password.replace(" ", ""))
        self.session = requests.Session()
        self.session.auth = self.auth
        self.session.headers.update({"Content-Type": "application/json"})

    def _api(self, path: str) -> str:
        return f"{self.base}/wp-json/wp/v2/{path}"

    def test_connection(self) -> bool:
        """測試連線與認證是否正常。"""
        try:
            r = self.session.get(self._api("users/me"), timeout=10)
            if r.status_code == 200:
                name = r.json().get("name", "")
                print(f"連線成功！登入身份：{name}")
                return True
            else:
                print(f"認證失敗（HTTP {r.status_code}）：{r.text[:200]}")
                return False
        except requests.RequestException as e:
            print(f"無法連線到 WordPress：{e}")
            return False

    def get_or_create_term(self, taxonomy: str, name: str) -> int | None:
        """取得或建立分類／標籤，回傳 term ID。"""
        r = self.session.get(self._api(taxonomy), params={"search": name}, timeout=10)
        items = r.json() if r.ok else []
        for item in items:
            if item["name"].lower() == name.lower():
                return item["id"]
        # 建立新的
        r = self.session.post(self._api(taxonomy), json={"name": name}, timeout=10)
        if r.ok:
            return r.json()["id"]
        print(f"  警告：無法建立 {taxonomy} '{name}'")
        return None

    def publish(self, article: dict, defaults: dict) -> dict:
        """上架一篇文章，回傳 API 回應。"""
        # 解析分類與標籤
        category_ids = [
            tid for name in article["categories_names"]
            if (tid := self.get_or_create_term("categories", name))
        ]
        tag_ids = [
            tid for name in article["tags_names"]
            if (tid := self.get_or_create_term("tags", name))
        ]

        payload = {
            "title": article["title"],
            "content": article["content"],
            "status": article.get("status") or defaults.get("status", "publish"),
            "excerpt": article.get("excerpt", ""),
            "comment_status": defaults.get("comment_status", "open"),
            "ping_status": defaults.get("ping_status", "open"),
        }
        if category_ids:
            payload["categories"] = category_ids
        if tag_ids:
            payload["tags"] = tag_ids
        if article.get("slug"):
            payload["slug"] = article["slug"]

        r = self.session.post(self._api("posts"), json=payload, timeout=30)
        r.raise_for_status()
        return r.json()


# ── 主程式 ────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="自動將 Markdown 文章上架到 WordPress")
    parser.add_argument("--config", default="config.json", help="設定檔路徑（預設：config.json）")
    parser.add_argument("--articles-dir", default="articles", help="文章資料夾（預設：articles/）")
    parser.add_argument("--dry-run", action="store_true", help="模擬執行，不實際上架")
    args = parser.parse_args()

    # 載入設定
    if not os.path.exists(args.config):
        print(f"找不到設定檔：{args.config}")
        print(f"請複製 config.example.json 為 {args.config} 並填入你的資訊。")
        sys.exit(1)

    config = load_config(args.config)
    wp_cfg = config["wordpress"]
    defaults = config.get("defaults", {})

    # 掃描文章
    articles_dir = Path(args.articles_dir)
    if not articles_dir.exists():
        print(f"找不到文章資料夾：{articles_dir}")
        sys.exit(1)

    md_files = sorted(articles_dir.glob("*.md"))
    if not md_files:
        print(f"在 {articles_dir} 裡找不到任何 .md 文章。")
        sys.exit(0)

    print(f"找到 {len(md_files)} 篇文章\n")

    if args.dry_run:
        print("【模擬模式】以下是即將上架的文章：\n")
        for f in md_files:
            a = parse_article(f)
            print(f"  [{a['status']:8}] {a['title']}  (標籤: {a['tags_names']}, 分類: {a['categories_names']})")
        print("\n模擬完成，未實際上架。移除 --dry-run 即可正式上架。")
        return

    # 建立 publisher 並測試連線
    publisher = WordPressPublisher(wp_cfg["url"], wp_cfg["username"], wp_cfg["app_password"])
    if not publisher.test_connection():
        sys.exit(1)

    print()
    success, failed = 0, 0

    for f in md_files:
        article = parse_article(f)
        print(f"上架中：{article['title']} ... ", end="", flush=True)
        try:
            result = publisher.publish(article, defaults)
            post_url = result.get("link", "")
            print(f"成功！  {post_url}")
            success += 1
        except requests.HTTPError as e:
            print(f"失敗 ({e.response.status_code}): {e.response.text[:100]}")
            failed += 1
        except Exception as e:
            print(f"失敗: {e}")
            failed += 1

    print(f"\n完成！成功 {success} 篇，失敗 {failed} 篇。")


if __name__ == "__main__":
    main()
