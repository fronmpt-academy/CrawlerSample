import json
from pathlib import Path

from utils.logger import get_logger

KEYWORDS = ["중요단어", "핵심키워드", "keyword"]
logger = get_logger("hooks.my_hook")


def my_hook(context: dict):
    saved_ids = context.get("saved_ids", {})

    for site_name, ids in saved_ids.items():
        for item_id in ids:
            data = _load_item(site_name, item_id)
            if not data:
                continue

            text = f"{data.get('title', '')} {data.get('content', '')}".lower()
            matched = [kw for kw in KEYWORDS if kw.lower() in text]

            if matched:
                logger.info(f"[{site_name}] 키워드 매칭: {item_id} | {matched}")
                # 여기서 Slack, 이메일, 외부 API 호출 등 가능


def _load_item(site_name: str, item_id: str) -> dict | None:
    from config.settings import Settings
    index_path = Path(Settings.DATA_DIR) / site_name / "index.json"
    if not index_path.exists():
        return None
    with open(index_path) as f:
        index = json.load(f)
    meta = index.get(item_id)
    if not meta:
        return None
    item_path = Path(Settings.DATA_DIR) / site_name / meta["category"] / f"{item_id}.json"
    if not item_path.exists():
        return None
    with open(item_path) as f:
        return json.load(f)
