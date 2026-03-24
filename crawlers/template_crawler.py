import re
import hashlib
import time
from datetime import datetime

from crawlers.base_crawler import BaseCrawler


class TemplateCrawler(BaseCrawler):

    def _parse_index_page(self, page) -> list[dict]:
        cfg = self.config.get("index_page", {})
        sels = cfg.get("selectors", {})
        base_url = self.config.get("base_url", "")

        items = []
        items_sel = sels.get("items", "")
        if not items_sel:
            return items
        for container in page.css(items_sel):
            title_el = (container.css(sels["title"]) or [None])[0] if "title" in sels else None
            link_el  = (container.css(sels["link"])  or [None])[0] if "link"  in sels else title_el
            date_el  = (container.css(sels["date"])  or [None])[0] if "date"  in sels else None

            if not title_el:
                continue

            url = link_el.attrib.get("href", "") if link_el else ""
            if url.startswith("/") and base_url:
                url = base_url.rstrip("/") + url

            items.append({
                "title": title_el.text.strip() if title_el else "",
                "url":   url,
                "date":  date_el.text.strip() if date_el else "",
            })
        return items

    def _fetch_detail(self, url: str) -> dict:
        page_load_delay = self.config.get("timing", {}).get("page_load_delay", 2)
        sels = self.config.get("detail_page", {}).get("selectors", {})

        page = self.session.fetch(url, network_idle=True)
        time.sleep(page_load_delay)

        content_sel = sels.get("content", "")
        author_sel  = sels.get("author", "")
        content_el = (page.css(content_sel) or [None])[0] if content_sel else None
        author_el  = (page.css(author_sel)  or [None])[0] if author_sel  else None

        content = self._extract_text(content_el) if content_el else ""
        author  = author_el.text.strip() if author_el else ""

        return {
            "content":   content,
            "author":    author,
            "crawledAt": datetime.now().isoformat(),
        }

    def _extract_text(self, el) -> str:
        """HTML 태그를 제거하고 텍스트만 추출 (단락 구조 보존)"""
        texts = el.css("::text").getall()
        return "\n".join(t.strip() for t in texts if t.strip())

    def _extract_id(self, url: str) -> str:
        """ID 추출 — 3단 fallback: regex → 경로 숫자 → MD5"""
        prefix = self.config.get("parsing", {}).get("id_prefix", "item")
        pattern = self.config.get("parsing", {}).get("id_extraction", "")

        if pattern.startswith("regex:"):
            m = re.search(pattern[len("regex:"):], url)
            if m:
                return f"{prefix}_{m.group(1)}"

        m = re.search(r"/(\d+)(?:[/?#]|$)", url)
        if m:
            return f"{prefix}_{m.group(1)}"

        return f"{prefix}_{hashlib.md5(url.encode()).hexdigest()[:12]}"
