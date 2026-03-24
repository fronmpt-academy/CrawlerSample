import time
import random
from abc import ABC, abstractmethod

from scrapling.fetchers import StealthySession

from config.settings import Settings
from utils.local_storage_manager import LocalStorageManager
from utils.logger import get_logger


class BaseCrawler(ABC):
    def __init__(self, site_name, config, headless=None):
        self.site_name = site_name
        self.config = config
        self.headless = headless if headless is not None else Settings.HEADLESS_BROWSER
        self.session = None
        self.logger = get_logger(f"crawler.{site_name}")
        self.storage = LocalStorageManager(site_name, Settings.DATA_DIR)

    @abstractmethod
    def _parse_index_page(self, page) -> list[dict]:
        """목록 페이지에서 아이템 메타데이터 리스트 반환"""

    @abstractmethod
    def _fetch_detail(self, url: str) -> dict:
        """상세 페이지를 로드하고 파싱 결과 반환"""

    @abstractmethod
    def _extract_id(self, url: str) -> str:
        """URL에서 고유 ID 추출"""

    def _crawl_target(self, target: dict, initial=False) -> list[str]:
        url = target["url"]
        category = target["name"]
        page_load_delay = self.config.get("timing", {}).get("page_load_delay", 2)
        between_delay = self.config.get("timing", {}).get("between_items_delay", 1.5)
        max_items = self.config.get("index_page", {}).get("max_items", 0)

        self.logger.info(f"[{category}] 목록 페이지 로드: {url}")
        page = self.session.fetch(url, network_idle=True)
        time.sleep(page_load_delay)

        items = self._parse_index_page(page)
        if max_items:
            items = items[:max_items]

        saved_ids = []
        for item in items:
            item_url = item.get("url", "")
            item_id = self._extract_id(item_url)
            if not item_id:
                continue

            if not initial and self.storage.is_duplicate(item_id):
                self.logger.debug(f"  스킵 (중복): {item_id}")
                continue

            detail = self._fetch_detail(item_url)
            data = {**item, **detail, "id": item_id, "category": category}
            if self.storage.save_item(data):
                saved_ids.append(item_id)
                self.logger.info(f"  저장: {item_id}")

            time.sleep(random.uniform(between_delay * 0.8, between_delay * 1.3))

        return saved_ids

    def crawl(self) -> list[str]:
        """증분 크롤링 — 신규 아이템만 수집"""
        return self._run_all_targets(initial=False)

    def initial_crawl(self) -> list[str]:
        """전체 크롤링 — 모든 아이템 수집 (저장 레벨에서 중복 방지)"""
        return self._run_all_targets(initial=True)

    def _run_all_targets(self, initial: bool) -> list[str]:
        all_ids = []
        targets = self.config.get("targets", [])
        for i, target in enumerate(targets):
            if i > 0:
                time.sleep(random.uniform(2, 4))
            saved = self._crawl_target(target, initial=initial)
            all_ids.extend(saved)
        return all_ids

    def run(self) -> list[str]:
        with StealthySession(headless=self.headless) as session:
            self.session = session
            return self.crawl()

    def run_initial(self) -> list[str]:
        with StealthySession(headless=self.headless) as session:
            self.session = session
            return self.initial_crawl()
