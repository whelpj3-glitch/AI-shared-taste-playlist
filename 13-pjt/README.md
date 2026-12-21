# Mood Together — 2인 협업 스켈레톤

**AI 기반 취향·분위기 맞춤 플레이리스트 추천 서비스**. 2~6명이 곡을 3~5개씩 담고 함께할 상황을 입력하면, 취향을 고르게 반영한 20곡과 곡별 이유를 제공하는 기획입니다.

[Notion 기획명세 작성 틀](https://app.notion.com/p/PJT-4325daaee3e7817c85d8d669aba93937)을 읽고 앱 5개, 파일 소유권, F번호, 화면, API 계약을 반영했습니다. Notion 원문은 수정하지 않았습니다. PDF에서는 기술 스택만 참고했습니다.

## 현재 구현 범위

- 실행 가능: Django·Vue 초기화, dj-rest-auth Token 로그인/로그아웃, 회원가입, 설문 장르 저장, 곡 검색(20곡 페이지네이션), 관리자, 모델·초기 migration.
- 작업 자리: 그룹 생성/참여/씨드 저장, 그룹 추천, 공유 목록/상세/댓글/좋아요, 내 그룹·저장 목록. 담당자·F번호 TODO가 있으며 API는 **501 NOT_IMPLEMENTED**로 응답합니다. 인증·멤버십·입력 검증 경계는 미리 배치했습니다.
- 미연결: 실제 AI, 음악 API, 데이터셋 정제, 추천 알고리즘·캐싱. 가상의 데모 fixture는 연동 확인용이며 실제 데이터 500개 요건을 충족하지 않습니다.
- Notion의 STEP 2 이후는 원문에서 **검수 필요 초안**입니다. 이 저장소는 그 초안을 구현 출발점으로 반영하며 완료·합의된 서비스로 표시하지 않습니다.

## 담당 파일

| 담당자 | 백엔드 | 프론트엔드 |
| --- | --- | --- |
| 정진혁 | `apps/music`, `apps/recommendations`, music fixture | `components/music`, `components/recommend`, `stores/music.js`, `stores/recommend.js` |
| 양우진 | `apps/accounts`, `apps/groups`, `apps/community` | `views` 전체, `components/accounts`, `components/community`, `stores/accounts.js`, `stores/groups.js`, `stores/community.js` |
| 공통 (양우진이 최초 등록, 이후 상대 검토) | `config`, `apps/common.py`, 의존성·통합 테스트 | `api/http.js`, `stores/index.js`, `router/index.js`, `App.vue`, 의존성·lock |

Notion STEP 4에는 그룹 방 담당이 정진혁으로 적힌 표가 있지만, STEP 7의 구체적인 **충돌 방지 파일 소유표**는 GroupRoomView를 양우진, 내부 TrackSearch·RecommendPanel을 정진혁 소유로 구분합니다. 이 저장소는 STEP 7의 구체적인 구분을 따릅니다. 상세 [협업 규칙](docs/COLLABORATION.md).

## 실행 (Windows PowerShell)

기준 환경: Python **3.11**, Django **5.2**, Node.js **22 LTS**(22.12 이상), Vue **3**, Bootstrap **5.3**, Axios, Pinia.
기본 `python`이 구버전이면 설치한 Python 3.11 실행 파일의 전체 경로를 사용하세요.

저장소 루트에서 한 번:

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements.lock.txt
Copy-Item backend/.env.example backend/.env
Copy-Item frontend/.env.example frontend/.env
```

백엔드 터미널:

```powershell
cd backend
..\.venv\Scripts\python.exe manage.py migrate
..\.venv\Scripts\python.exe manage.py loaddata demo
..\.venv\Scripts\python.exe manage.py runserver
```

프론트 터미널:

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev
```

브라우저에서 `http://127.0.0.1:5173`을 엽니다. 백엔드는 `http://127.0.0.1:8000`.
Vite `/api` proxy가 개발 요청을 전달합니다. 별도 origin을 사용할 때에는 backend `.env`의 `CORS_ALLOWED_ORIGINS`에 해당 주소만 추가하세요.
실서비스에서는 HTTPS, 비밀키, DEBUG=false, 정적 파일·SPA fallback·DB 설정을 별도로 구성해야 합니다.

## 첫 연동 확인

1. `/signup`에서 가입 → `/me`에서 장르 1~3개 저장.
2. `/groups/1` 화면에서 곡 검색에 `Demo` 입력 → 가상의 fixture 곡 검색 확인. 그룹이 아직 없으면 그룹 영역은 404이며 검색 컴포넌트는 독립 동작합니다.
3. 홈의 그룹 만들기는 현재 501과 담당자 안내를 표시합니다. 양우진이 F04를 구현한 뒤 곡 담기 → 정진혁의 F07로 연결하세요.
4. 로그인 토큰은 Pinia 메모리에만 있어 새로고침 시 다시 로그인합니다. 정상 로그아웃하면 서버 토큰도 삭제됩니다.

## 검사

백엔드 폴더에서:

```powershell
..\.venv\Scripts\python.exe manage.py check
..\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
..\.venv\Scripts\python.exe manage.py test
```

프론트 폴더에서 `npm.cmd run build`. GitLab CI에도 Python 3.11 검사와 Vue 빌드를 등록했습니다.
`requirements.txt`는 허용 범위, `requirements.lock.txt`는 검증한 설치 버전입니다. 변경 시 둘을 함께 갱신하세요.
데이터·AI 개발을 시작하는 정진혁은 추가로 `pip install -r requirements-data.txt`를 실행합니다.

## Git 원칙 (Notion STEP 0·7)

GitHub Flow: `master ← 기능 브랜치`, Conventional Commits, 상대 리뷰 후 MR 병합. 요구사항 번호를 브랜치에 포함합니다. 예: `codex/F03-track-search`, `codex/F04-group-room`. 기존 기준 브랜치 이름은 팀의 원격 저장소를 따릅니다.
데일리 스크럼 09:00~09:15, 연락 Webex·오프라인·Mattermost, 기획 변경은 오프라인 공유. 각자의 clone에서 작업하고 공통 파일은 한 명이 수정합니다.
이 스켈레톤을 먼저 기준 커밋으로 공유한 뒤 두 사람의 기능 브랜치를 시작하세요. 본 작업은 commit/push나 원격 설정 변경을 수행하지 않습니다.

## 문서

- [파일 소유권·병합 순서](docs/COLLABORATION.md)
- [Notion STEP 0~7 대응·작업 순서](docs/PLAN.md)
- [API 계약·현재 상태·응답 예시](docs/API.md)
- [모델 관계·컴포넌트 인터페이스](docs/ARCHITECTURE.md)
- [공통 JSON 예시](contracts/examples.json)

회고·GitLab 커밋 스크린샷·실제 데이터 출처 검증은 팀이 개발하면서 README에 추가합니다.
