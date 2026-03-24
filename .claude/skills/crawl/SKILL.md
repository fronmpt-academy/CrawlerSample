---
name: crawl
description: configs/urls.txt에 등록된 URL을 AI가 분석하여 크롤링 설정을 자동 생성하고 데이터를 수집합니다.
---

# /crawl — AI 자동 크롤링

`configs/urls.txt`에 있는 URL들을 분석하여 크롤링 설정(JSON)을 자동 생성하고 데이터를 수집합니다.

## 실행 절차

### Step 1: URL 파일 읽기

`configs/urls.txt` 파일을 Read 도구로 읽는다.

- `#`으로 시작하는 줄과 빈 줄은 건너뛴다.
- `# [완료]`로 표시된 줄도 건너뛴다.
- 처리할 URL이 없으면 사용자에게 다음 안내를 출력하고 종료한다:
  > `configs/urls.txt` 파일에 처리할 URL이 없습니다. URL을 한 줄씩 추가한 뒤 다시 실행해주세요.

---

### Step 2: 목록 페이지 분석

각 URL에 대해 다음을 수행한다.

#### 2-1. 페이지 fetch

WebFetch 도구로 URL의 HTML을 가져온다.

**실패 신호 감지:** 가져온 HTML에서 다음 신호가 발견되면 분석을 중단하고 사용자에게 알린다:
- 페이지 제목이나 URL에 `login`, `signin`, `로그인`, `auth` 포함 → "로그인이 필요한 페이지입니다"
- 반복되는 아이템 패턴이 3개 미만 → "목록 페이지 구조를 찾을 수 없습니다. SPA(React/Vue)일 수 있습니다"
- HTTP 오류 응답 → "페이지 접근에 실패했습니다"

#### 2-2. HTML 구조 분석 — 목록 페이지 셀렉터 추출

HTML을 분석하여 다음 셀렉터를 찾는다.

**`items` 셀렉터**: 동일한 구조가 3개 이상 반복되는 아이템 컨테이너.
- `<ul>/<ol>` 안의 `<li>`, `<table>` 안의 `<tr>`, `<div>` 그리드 등
- 예: `ul.board-list > li`, `table.list tbody tr`, `div.article-item`

**`title` 셀렉터**: 각 아이템 내 제목 텍스트 요소.
- `<a>`, `<h2>`, `<h3>`, `.title`, `.subject` 등
- 예: `a.title`, `td.subject a`, `h3.post-title`

**`link` 셀렉터**: 각 아이템 내 상세 페이지로 가는 `<a>` 태그.
- 대부분 title과 동일한 `<a>` 태그
- 예: `a.title`, `td.subject a`

**`date` 셀렉터**: 날짜/시간 텍스트 요소. 없으면 빈 문자열 `""`.
- `YYYY-MM-DD`, `YYYY.MM.DD`, `MM/DD` 패턴의 텍스트를 가진 요소
- 예: `td.date`, `span.created-at`, `.date`

#### 2-3. 메타데이터 추출

- **`site_name`**: 도메인에서 생성. 특수문자는 `-`로 대체, 소문자 변환.
  - 예: `https://some-blog.com/posts` → `some-blog-com`
- **`base_url`**: scheme + domain.
  - 예: `https://some-blog.com`
- **`target.name`**: URL 경로의 마지막 의미있는 세그먼트. 없으면 `main`.
  - 예: `/board/list` → `list`, `/posts` → `posts`

---

### Step 3: 상세 페이지 분석

목록에서 첫 번째 아이템의 링크를 따라가서 상세 페이지를 분석한다.

#### 3-1. 첫 번째 링크 URL 추출

목록 페이지 HTML에서 `link` 셀렉터로 첫 번째 `<a href="...">` URL을 추출한다.
- 상대 경로(`/path/to/item`)이면 `base_url`을 붙여 절대 URL로 변환한다.
- 프로토콜 상대 경로(`//domain.com/path`)이면 `https:`를 붙인다.

#### 3-2. 상세 페이지 fetch

WebFetch로 상세 페이지 HTML을 가져온다.

#### 3-3. HTML 분석 — 상세 페이지 셀렉터 추출

**`content` 셀렉터**: 본문 콘텐츠가 담긴 컨테이너 요소.
- 텍스트가 가장 많고 의미있는 단일 컨테이너를 찾는다
- `div.content`, `div.article-body`, `div.view-content`, `#content`, `.post-body` 등
- 예: `div.article-content`, `div#viewContent`

**`author` 셀렉터**: 작성자 정보. 없으면 빈 문자열 `""`.
- `span.author`, `td.writer`, `.post-author` 등

#### 3-4. ID 추출 패턴 파악

상세 페이지 URL 패턴을 보고 `id_extraction` 값을 결정한다.
- URL 경로에 숫자 ID가 있으면: `"regex:/(\d+)"`
  - 예: `/board/view/12345` → `"regex:/(\d+)"`
- URL 쿼리스트링에 ID가 있으면: `"regex:[?&](?:id|no|idx)=(\d+)"`
  - 예: `/view?id=12345` → `"regex:[?&](?:id|no|idx)=(\d+)"`
- 숫자 ID가 없으면: **`id_extraction` 키를 JSON에서 생략한다** (MD5 fallback 자동 사용)

---

### Step 4: site JSON 파일 생성

#### 4-1. 충돌 확인

`configs/sites/<site_name>.json` 파일이 이미 존재하는지 확인한다 (Glob 도구 사용).
- 파일이 **이미 존재하면**: 기존 내용을 사용자에게 보여주고 다음을 질문한다:
  > `configs/sites/<site_name>.json` 파일이 이미 존재합니다. 덮어쓸까요, 아니면 건너뛸까요?
- 사용자가 건너뛰기를 선택하면 Step 5(크롤링 실행)로 바로 이동한다.

#### 4-2. JSON 생성

`configs/sites/<site_name>.json` 파일을 Write 도구로 생성한다.

**`id_extraction`을 포함하는 경우 (URL에 숫자 ID가 있을 때):**

```json
{
    "site_name": "실제_site_name",
    "display_name": "실제 표시명",
    "enabled": true,
    "base_url": "https://실제도메인.com",

    "targets": [
        {
            "name": "실제_target_name",
            "url": "원본 URL"
        }
    ],

    "index_page": {
        "max_items": 20,
        "selectors": {
            "items": "분석된 CSS 셀렉터",
            "title": "분석된 CSS 셀렉터",
            "link":  "분석된 CSS 셀렉터",
            "date":  "분석된 CSS 셀렉터 또는 빈문자열"
        }
    },

    "detail_page": {
        "selectors": {
            "content": "분석된 CSS 셀렉터",
            "author":  "분석된 CSS 셀렉터 또는 빈문자열"
        }
    },

    "parsing": {
        "id_extraction": "regex:/실제패턴",
        "id_prefix": "실제_site_name"
    },

    "timing": {
        "page_load_delay": 2,
        "between_items_delay": 1.5
    }
}
```

**`id_extraction`을 생략하는 경우 (URL에 숫자 ID가 없을 때):**

```json
{
    "site_name": "실제_site_name",
    "display_name": "실제 표시명",
    "enabled": true,
    "base_url": "https://실제도메인.com",

    "targets": [
        {
            "name": "실제_target_name",
            "url": "원본 URL"
        }
    ],

    "index_page": {
        "max_items": 20,
        "selectors": {
            "items": "분석된 CSS 셀렉터",
            "title": "분석된 CSS 셀렉터",
            "link":  "분석된 CSS 셀렉터",
            "date":  "분석된 CSS 셀렉터 또는 빈문자열"
        }
    },

    "detail_page": {
        "selectors": {
            "content": "분석된 CSS 셀렉터",
            "author":  "분석된 CSS 셀렉터 또는 빈문자열"
        }
    },

    "parsing": {
        "id_prefix": "실제_site_name"
    },

    "timing": {
        "page_load_delay": 2,
        "between_items_delay": 1.5
    }
}
```

생성 후 사용자에게 JSON 전체 내용을 보여주고 셀렉터가 올바른지 확인을 요청한다.

---

### Step 5: 크롤링 실행

사용자가 설정을 확인하고 진행을 승인하면 Bash 도구로 실행한다:

```bash
python main.py --<실제_site_name>
```

실행이 완료되면 다음을 확인하고 사용자에게 요약한다:
- `data/<site_name>/index.json`의 아이템 개수
- 오류가 있었으면 로그 내용 요약

---

### Step 6: 완료 처리

1. `configs/urls.txt`를 Read 도구로 다시 읽는다.
2. 처리 완료된 URL이 있는 **정확한 줄**을 찾는다 (줄 번호 확인).
3. Edit 도구를 사용하여 해당 줄만 교체한다:
   - 변경 전: `https://some-blog.com/posts`
   - 변경 후: `# [완료] https://some-blog.com/posts`
4. 처리할 URL이 더 있으면 Step 2부터 반복한다.
5. 모든 URL 처리 완료 시 전체 결과를 요약 출력한다.

---

## 주의사항

- **SPA/JS 렌더링 사이트**: React/Vue 등으로 만들어진 사이트는 WebFetch로 가져온 HTML에 실제 콘텐츠가 없을 수 있습니다. 이 경우 `.env`에 `HEADLESS_BROWSER=False`로 설정하고 브라우저에서 직접 셀렉터를 확인한 뒤 `configs/sites/<site_name>.json`을 수동으로 수정하세요.
- **로그인 필요 사이트**: 크롤링이 불가능합니다.
- **robots.txt**: 크롤링이 허용된 사이트만 대상으로 합니다.
- **셀렉터가 틀렸을 때**: 크롤링 후 `data/` 폴더에 데이터가 없거나 비어있으면, `configs/sites/<site_name>.json`의 셀렉터를 직접 수정하고 `python main.py --<site_name> --initial`을 다시 실행하세요.
