# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Setup

```bash
pip install -r requirements.txt
scrapling install          # Playwright 브라우저 다운로드
```

## Common Commands

```bash
python main.py                          # 증분 크롤링 (활성화된 전체 사이트)
python main.py --<site_name>            # 특정 사이트 증분 크롤링
python main.py --initial                # 전체 수집
python main.py --<site_name> --initial  # 특정 사이트 전체 수집
```

## /crawl — AI 자동 크롤링

Claude Code에서 `/crawl` 명령으로 실행. `configs/urls.txt`에 URL을 한 줄씩 등록하면 AI가 페이지를 분석하여 `configs/sites/<site_name>.json`을 자동 생성하고 크롤링을 실행한다. 상세 절차는 `.claude/skills/crawl/SKILL.md` 참조.

## Environment Variables (`.env`)

| 변수 | 기본값 | 설명 |
|---|---|---|
| `HEADLESS_BROWSER` | `True` | `False`로 설정 시 브라우저 UI 표시 — 셀렉터 디버깅 시 필수 |
| `REQUEST_DELAY` | `1.0` | 요청 간 기본 딜레이(초) — **현재 미사용**. 실제 딜레이는 사이트 JSON의 `timing` 설정이 제어 |
| `BROWSER_TIMEOUT` | `30` | 페이지 로드 타임아웃(초) — **현재 미사용** |
| `DATA_DIR` | `data` | 아이템 저장 루트 경로 |
| `LOG_DIR` | `logs` | 로그 저장 경로 (`logs/crawler.log`, 10MB rotate, 5개 보관) |

## Architecture

### Data Flow

1. `main.py` — argparse로 사이트 필터 파싱 → `TemplateCrawler` 실행 → `run_all_hooks()` 호출
2. `TemplateCrawler` (`crawlers/template_crawler.py`) → `BaseCrawler._crawl_target()` 루프 실행
3. `BaseCrawler` (`crawlers/base_crawler.py`) — `StealthySession`으로 목록/상세 페이지 fetch → `LocalStorageManager`로 저장
4. `LocalStorageManager` (`utils/local_storage_manager.py`) — 인메모리 인덱스로 중복 판별 → `data/<site_name>/<category>/<id>.json` 저장
5. `.claude/skills/crawl/SKILL.md` — `/crawl` 명령의 실행 절차 정의 (Claude Code 전용)

### 사이트 추가 방법

`configs/sites/<site_name>.json` 파일 하나만 추가하면 된다 (코드 변경 없음). `enabled: true` 설정 시 자동으로 `main.py`의 argparse 플래그로 등록된다.

JSON 핵심 필드:
- `site_name` — 사이트 식별자 (argparse 플래그명, 저장 디렉토리명으로 사용)
- `display_name` — 로그에 표시되는 사이트 이름
- `base_url` — 사이트 기본 URL. 상대 경로 링크를 절대 URL로 변환할 때 사용
- `targets[].url` — 크롤링할 목록 페이지 URL
- `index_page.max_items` — 목록에서 처리할 최대 아이템 수 (0 또는 미지정 시 전체)
- `index_page.selectors.items` — 아이템 컨테이너 CSS 셀렉터. 빈 문자열이면 목록 파싱 건너뜀
- `index_page.selectors.title`, `link`, `date` — `TemplateCrawler`가 추출하는 필드 (이 세 가지만 구현됨)
- `detail_page.selectors.content`, `author` — `TemplateCrawler`가 추출하는 필드. 빈 문자열(`""`)이면 해당 필드 추출 건너뜀
- `parsing.id_extraction` — `"regex:패턴"` 형태, 미지정 시 경로 숫자 → MD5 순으로 fallback
- `parsing.id_prefix` — 아이템 ID 접두사 (기본값 `"item"`)
- `timing.page_load_delay` / `between_items_delay` — 요청 간 딜레이(초)

`configs/sites/example_site.json` (`enabled: false`)을 템플릿으로 참고한다.

> **주의:** example_site.json의 `wait_for`, `wait_timeout`, `index_page.selectors.summary`, `parsing.date_formats` 필드는 스키마 예시용이며 `TemplateCrawler`에 구현되어 있지 않다. 이 필드가 필요하면 `BaseCrawler`를 직접 서브클래싱해야 한다.

### TemplateCrawler vs BaseCrawler 직접 서브클래싱

- **`TemplateCrawler`** — JSON 셀렉터만으로 파싱 가능한 표준 구조 사이트에 사용. 코드 변경 없이 JSON만으로 동작.
- **`BaseCrawler` 직접 서브클래싱** — 페이지네이션, JavaScript 인터랙션, 복잡한 파싱 로직이 필요할 때. `_parse_index_page`, `_fetch_detail`, `_extract_id` 세 메서드를 구현하면 된다.

### Hook 추가 방법

1. `hooks/<name>.py` — `def <name>(context: dict)` 함수 정의
2. `hooks/__init__.py` — import 후 `HOOKS` 리스트에 추가

`context["saved_ids"]` 구조: `{site_name: [item_id, ...], ...}`

Hook 내부에서 아이템 파일을 읽으려면 `index.json`에서 `category`를 조회한 뒤 `data/<site_name>/<category>/<item_id>.json`을 로드한다 (`hooks/my_hook.py`의 `_load_item()` 참고).

### 저장 구조

```
data/<site_name>/
  index.json               # {item_id: {title, date, crawledAt, category}}
  <category>/<item_id>.json
```

`index.json`은 중복 판별에 사용되며, 아이템 저장 시마다 즉시 flush된다. 대량 초기 수집 시 성능 병목이 될 수 있다.
