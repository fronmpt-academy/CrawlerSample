import argparse
import json
from pathlib import Path

from crawlers.template_crawler import TemplateCrawler
from hooks import run_all_hooks
from utils.logger import get_logger

logger = get_logger("main")


def load_site_configs(site_filter=None):
    configs = []
    for path in Path("configs/sites").glob("*.json"):
        with open(path) as f:
            cfg = json.load(f)
        if not cfg.get("enabled", False) or not cfg.get("site_name"):
            continue
        if site_filter and cfg["site_name"] not in site_filter:
            continue
        configs.append(cfg)
    return configs


def main():
    parser = argparse.ArgumentParser(description="scrapling 기반 범용 크롤러")
    parser.add_argument("--initial", action="store_true", help="전체 수집 모드 (신규 아이템만 수집하지 않고 전체 수집)")

    # 사이트별 플래그 — configs/sites/*.json 에서 site_name을 동적으로 추가하거나 아래에 고정 지정
    # parser.add_argument("--my_site", action="store_true")

    args, unknown = parser.parse_known_args()

    # 동적으로 활성화된 사이트 플래그를 추가
    all_configs = load_site_configs()
    for cfg in all_configs:
        parser.add_argument(f"--{cfg['site_name']}", action="store_true", help=f"{cfg.get('display_name', cfg['site_name'])} 크롤링")

    args = parser.parse_args()

    site_filter = []
    for cfg in all_configs:
        if getattr(args, cfg["site_name"], False):
            site_filter.append(cfg["site_name"])

    configs = load_site_configs(site_filter if site_filter else None)
    if not configs:
        logger.warning("활성화된 사이트 설정 없음 — configs/sites/*.json 을 확인하세요")
        return

    all_saved = {}
    for cfg in configs:
        site_name = cfg["site_name"]
        logger.info(f"=== {cfg.get('display_name', site_name)} 크롤링 시작 ===")
        crawler = TemplateCrawler(site_name, cfg)
        saved_ids = crawler.run_initial() if args.initial else crawler.run()
        all_saved[site_name] = saved_ids
        logger.info(f"=== {site_name} 완료: {len(saved_ids)}건 저장 ===")

    run_all_hooks({"saved_ids": all_saved})


if __name__ == "__main__":
    main()
