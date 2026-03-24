import json
from pathlib import Path
from datetime import datetime


class LocalStorageManager:
    def __init__(self, site_name: str, data_dir: str = "data"):
        self.site_dir = Path(data_dir) / site_name
        self.index_path = self.site_dir / "index.json"
        self.site_dir.mkdir(parents=True, exist_ok=True)
        self._index = self._load_index()

    def _load_index(self) -> dict:
        if self.index_path.exists():
            with open(self.index_path) as f:
                return json.load(f)
        return {}

    def _save_index(self):
        with open(self.index_path, "w", encoding="utf-8") as f:
            json.dump(self._index, f, ensure_ascii=False, indent=2)

    def is_duplicate(self, item_id: str) -> bool:
        """O(1) 중복 판별 — 인메모리 인덱스 조회"""
        return item_id in self._index

    def save_item(self, data: dict) -> bool:
        """
        아이템 저장. 성공 시 True, 중복/오류 시 False 반환.
        --initial 모드에서도 중복 저장을 방지한다.
        """
        item_id = data.get("id")
        category = data.get("category", "default")

        if not item_id:
            return False
        if self.is_duplicate(item_id):
            return False

        cat_dir = self.site_dir / category
        cat_dir.mkdir(parents=True, exist_ok=True)
        item_path = cat_dir / f"{item_id}.json"
        with open(item_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        self._index[item_id] = {
            "title":     data.get("title", ""),
            "date":      data.get("date", ""),
            "crawledAt": data.get("crawledAt", datetime.now().isoformat()),
            "category":  category,
        }
        self._save_index()
        return True
