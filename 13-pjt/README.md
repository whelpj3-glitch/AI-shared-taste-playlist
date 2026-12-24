# Mood Together

> 상황을 한 문장으로 적으면 AI가 이해해 노래를 골라 주고, 친구들과 취향을 모아 함께 들을 플레이리스트를 만드는 서비스

SSAFY 16기 Python 13회차 관통 프로젝트 (자율 주제: 음악)

**목차**: [A. 팀원](#a-팀원-정보-및-업무-분담) · [B. 요구사항과 구현 정도](#b-목표-서비스-및-실제-구현-정도) · [C. ERD](#c-데이터베이스-모델링-erd) · [D. 추천 알고리즘](#d-추천-알고리즘) · [E. 핵심 기능](#e-핵심-기능) · [F. 생성형 AI](#f-생성형-ai-활용) · [G. 서비스 URL](#g-서비스-url) · [H. Git 활용](#h-git-활용) · [I. 배운 점](#i-어려웠던-점과-배운-점) · [J. 실행 화면](#j-실행-화면) · [K. 실행 방법](#k-실행-방법-windows-powershell)

## A. 팀원 정보 및 업무 분담

| 이름 | 역할 | 담당 요구사항 | 담당 폴더 |
| --- | --- | --- | --- |
| 정진혁 | 음악 데이터, AI 추천 | F03, F06, F07, F08, F09, F12 | `apps/music`, `apps/recommendations`, `components/music`, `components/recommend` |
| 양우진 | 회원, 그룹, 커뮤니티 | F01, F02, F04, F05, F10, F11, F13 | `apps/accounts`, `apps/groups`, `apps/community`, `views` |

## B. 목표 서비스 및 실제 구현 정도

요구사항 번호는 두 가지입니다. **F01~F13**은 우리 팀이 정한 기능 번호, **F13xx·NF13xx**는 과제 명세서의 번호입니다.

### B-1. 우리 팀 요구사항 (F01~F13)

상태: ✅ 구현, ⚠️ 일부 구현, ❌ 미구현

필수 여부: ● 필수는 과제 필수 요구사항과 연결된 기능, ○ 선택은 우리 팀이 추가한 기능입니다.

| 번호 | 필수 여부 | 요구사항 | 구현 내용 | 과제 번호 | 담당 | 상태 |
| --- | --- | --- | --- | --- | --- | --- |
| F01 | ● 필수 | 회원가입·로그인 | 토큰 로그인, 새로고침해도 로그인 유지 | F1304 | 양우진 | ✅ |
| F02 | ○ 선택 | 장르 설문 | 좋아하는 장르 1~3개 저장 | - | 양우진 | ✅ |
| F03 | ● 필수 | 곡 검색 | 61,112곡, 한글 이름 검색, 없는 곡은 Genius에서 추가 | F1302, NF1303 | 정진혁 | ✅ |
| F04 | ● 필수 | 그룹 | 생성, 초대 코드·링크로 참여, 삭제 (최대 6명) | F1303 | 양우진 | ✅ |
| F05 | ● 필수 | 좋아하는 곡 담기 | 그룹 멤버마다 1~5곡 | F1301 | 양우진 | ✅ |
| F06 | ● 필수 | 상황·분위기 이해 | 상황 문장을 AI가 해석 | F1301, F1302 | 정진혁 | ✅ |
| F07 | ● 필수 | 플레이리스트 추천 | 어울리는 곡만 최대 20곡 | F1301 | 정진혁 | ✅ |
| F08 | ● 필수 | 추천 이유·반영 비율 | 곡마다 이유, 그룹은 멤버별 반영 비율 | F1301 | 정진혁 | ✅ |
| F09 | ● 필수 | 미리듣기 | 사이트에서 YouTube 영상을 재생하고, 영상 후보가 없거나 할당량을 초과하면 iTunes 30초 미리듣기로 전환 | F1302 | 정진혁 | ✅ |
| F10 | ● 필수 | 플레이리스트 공유 | 공개·비공개 전환, 목록, 상세, 삭제 | F1303 | 양우진 | ✅ |
| F11 | ● 필수 | 댓글·좋아요 | 공유된 플레이리스트에 작성 | F1303 | 양우진 | ✅ |
| F12 | ○ 선택 | 추천 피드백 | 우선순위가 낮아 추후 개발 | - | 정진혁 | ❌ |
| F13 | ● 필수 | 마이페이지 | 내 장르, 내 그룹, 내 플레이리스트 | NF1304 | 양우진 | ✅ |

### B-2. 과제 요구사항

| 과제 번호 | 필수 여부 | 요구사항 | 충족 방법 | 우리 번호 | 상태 |
| --- | --- | --- | --- | --- | --- |
| F1301 | ● 필수 | 추천 | 상황과 취향으로 다음에 들을 곡 추천 | F05~F08 | ✅ |
| F1302 | ● 필수 | API 활용 | GMS(상황 이해), Genius(곡 확인·추가), iTunes(미리듣기) | F03, F06, F09 | ✅ |
| F1303 | ● 필수 | 커뮤니티 | 공유, 댓글, 좋아요, 그룹. 샘플을 fixture(`community.json`)로 제공 | F04, F10, F11 | ✅ |
| F1304 | ● 필수 | RESTful 원칙 | 자원 중심 URL, 알맞은 메서드와 상태 코드 ([API 문서](docs/API.md)) | 전체 | ✅ |
| NF1301 | ● 필수 | Git 활용 | 브랜치와 MR로 협업. 원칙, 점검 결과, 브랜치 용도, 커밋 화면을 [H](#h-git-활용)에 정리 | 전체 | ✅ |
| NF1302 | ● 필수 | API 키 관리 | `backend/.env`에만 저장하고 Git에서 제외 | 전체 | ✅ |
| NF1303 | ● 필수 | 데이터 확보 | 실제 곡 61,112곡을 fixture로 제공. 출처별 [이용 조건](#데이터-이용-조건) 확인 | F03 | ✅ |
| NF1304 | ● 필수 | 페이지 다양성 | 8개 페이지 (기준 5개) | F01~F13 | ✅ |
| F1305 | ○ 선택 | 서비스 배포 | 배포하지 않음. 배포 방법만 정리 | - | ➖ |

필수 8개, 선택 1개입니다. 필수 여부는 과제 명세서의 우선순위를 따랐습니다.

### B-3. 페이지

| 주소 | 화면 | 관련 번호 |
| --- | --- | --- |
| `/` | 홈, 그룹 만들기·참여 | F04 |
| `/login`, `/signup` | 로그인, 회원가입 | F01 |
| `/solo` | 노래 추천받기 | F03, F06~F09 |
| `/groups/:id` | 그룹 방 | F04~F09 |
| `/playlists` | 공유 플레이리스트 | F10 |
| `/playlists/:id` | 플레이리스트 상세 | F08~F11 |
| `/me` | 마이페이지 | F02, F13 |

### B-4. 기술과 데이터

| 구분 | 사용 |
| --- | --- |
| 백엔드 | Python 3.11, Django 5.2, Django REST Framework, dj-rest-auth |
| 프론트엔드 | Vue 3, Vue Router, Pinia, Axios, Bootstrap 5.3, Vite |

### 데이터 이용 조건

2026년 12월 23일에 각 사이트에서 확인했습니다. 수업용 비상업 프로젝트를 기준으로 정리했습니다.

| 데이터 출처 | 가져온 것 | 이용 조건 | 지금 상태 |
| --- | --- | --- | --- |
| [Kaggle Spotify Tracks Dataset](https://www.kaggle.com/datasets/maharshipandya/-spotify-tracks-dataset) | 곡 61,112곡과 분위기 수치 | 데이터베이스는 [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/) (출처 표시, 가공한 DB를 공개하면 같은 조건 적용). 내용의 권리는 원저작자 | 출처 표시함 |
| [iTunes Search API](https://performance-partners.apple.com/search-api) | 앨범 커버, 30초 미리듣기 | 곡 홍보 목적으로만 사용, 저장하지 않고 스트리밍, iTunes 제공 문구와 스토어 링크 표시, 분당 약 20회 | 음원은 저장하지 않고 스트리밍. **스토어 링크와 정해진 제공 문구는 아직 없음** |
| [Genius API](https://docs.genius.com/) | 없는 곡 확인·추가, 곡 정보 링크 | 상업적 이용은 별도 계약 필요. [서비스 약관](https://genius.com/static/terms)은 콘텐츠 복제와 AI 활용을 제한 | 가사는 가져오지 않고 출처 링크 표시. **새 곡의 제목·가수를 AI 수치 추정에 쓰는 것은 허용 여부 확인 필요** |

공개 배포나 상업적 이용 전에는 굵게 표시한 부분을 먼저 해결해야 합니다.

곡 정제 기준은 [음악 데이터 문서](backend/apps/music/README.md)에 있습니다.

## C. 데이터베이스 모델링 (ERD)

```mermaid
erDiagram
    User ||--o{ Group : owns
    User ||--o{ GroupMember : joins
    Group ||--o{ GroupMember : contains
    GroupMember ||--o{ SeedTrack : selects
    Track ||--o{ SeedTrack : selected
    Artist ||--o{ Track : creates
    Track }o--o{ Tag : classified
    User ||--o{ Playlist : owns
    Group ||--o{ Playlist : produces
    Playlist ||--o{ PlaylistTrack : orders
    Track ||--o{ PlaylistTrack : included
    Playlist }o--o{ Tag : mood
    User }o--o{ Playlist : likes
    Playlist ||--o{ Comment : receives
    User ||--o{ Comment : writes
    User ||--o{ AILog : requests
```

| 모델 | 저장하는 것 | 관련 번호 |
| --- | --- | --- |
| User | 회원, 좋아하는 장르, 디자인 설정 | F01, F02 |
| Group, GroupMember | 그룹과 멤버 | F04 |
| SeedTrack | 멤버가 담은 곡 | F05 |
| Artist, Track, Tag | 가수, 곡, 분위기 태그 18개 | F03, F06, F09 |
| Playlist, PlaylistTrack | 추천 결과, 곡 순서와 이유 | F07, F08, F10 |
| Comment | 댓글 (좋아요는 Playlist와 User의 관계) | F11 |
| AILog | 다시 쓰기 위한 AI 응답 | F06, F08 |

## D. 추천 알고리즘

| 구분 | 상황 추천 (`/solo`) | 그룹 추천 (`/groups/:id`) |
| --- | --- | --- |
| 관련 번호 | F06, F07, F08 | F05, F06, F07, F08 |
| 곡을 고르는 주체 | AI | 수치 계산 |
| 입력 | 상황 문장, 좋아하는 곡(선택), 방향, 조절값 | 멤버별 1~5곡, 분위기 문장·태그, 조절값 |
| 결과 | 최대 20곡. 부족해도 채우지 않음 | 최대 20곡. 부족해도 채우지 않음 |
| AI 실패 시 | 수치 기반 추천으로 변경 | 단어 규칙과 기본 이유 사용 |

**상황 추천 순서**

| 순서 | 하는 일 | 코드 |
| --- | --- | --- |
| 1 | AI가 필요한 분위기를 파악하고 최대 22곡과 이유를 고름 (확인 단계에서 빠질 곡을 고려) | `recommendations/ai.py` |
| 2 | 우리 DB에서 찾고, 없으면 Genius에서 실제 곡인지 확인해 추가 | `music/catalog.py` |
| 3 | 확인되지 않은 곡, 중복 곡, 한 가수의 세 번째 곡부터 제외 | `recommendations/situation.py` |
| 4 | 5곡 이상이면 저장, 아니면 수치 기반 추천으로 변경 | `recommendations/services.py` |

### D-1. 센스 있게 답하게 하는 방법 (F06, F08)

상황 추천은 점수를 계산하지 않고, AI에 아래 규칙을 주어 고르게 합니다. 규칙은 `recommendations/prompts.py`에 있습니다.

| 규칙 | 예 |
| --- | --- |
| 말하지 않은 속마음을 먼저 파악 | "공부해야 하네" → 조용한 곡보다 의욕이 필요 |
| 농담에는 재치 있게, 힘든 일에는 다정하게 | 다이어트 중 옆집 치킨 → "치킨 냄새엔 스쿼트 100개" / 장례식 → "오늘은 마음에 이불" |
| 제목만 보지 않고 가사 내용까지 확인 | 고백하러 가는 길에 이별 노래 제외 |
| 어디에나 어울리는 인기곡을 습관처럼 넣지 않음 | 이 상황이 아니면 고르지 않았을 곡을 절반 이상 |
| 슬픈 일에는 공감부터, 힘은 끝으로 갈수록 천천히 | 이별 3일째 → 공감하는 곡으로 시작 |
| 함께 듣는 사람의 세대에 맞춤 | 부모님과 여행 → 부모님 세대의 곡도 포함 |

AI는 곡 목록과 함께 이해한 내용 한 문장, 플레이리스트 제목, 곡마다 고른 이유를 씁니다. 확실하지 않은 가사나 사실은 지어내지 않게 하고, 실제로 있는 곡인지는 서버가 다시 확인합니다.

### D-2. 수치와 가중치 (F07)

그룹 추천과, AI를 쓸 수 없을 때의 상황 추천이 이 계산을 씁니다. 코드는 `recommendations/duo.py`, `group.py`입니다.

**1. 두 음악이 얼마나 비슷한가**

곡의 8개 수치를 0~1로 맞춘 뒤 차이를 비교합니다. 중요한 수치일수록 가중치가 큽니다.

| 수치 | 에너지 | 밝기 | 춤추기 좋은 정도 | 어쿠스틱 | 연주곡 | 말소리 | 빠르기 | 음량 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 가중치 | 1.5 | 1.5 | 1.0 | 1.0 | 0.8 | 0.8 | 0.7 | 0.5 |

```text
거리   = √( Σ(가중치 × 차이²) ÷ Σ가중치 )
비슷함 = 1 − 2 × 거리      (0~1, 취향과 비교할 때 담은 곡과 장르가 같으면 +0.12)
```

- **취향 목표**는 그 사람이 담은 곡들의 평균 수치입니다.
- **분위기 목표**는 태그마다 정해 둔 수치입니다. 예: 신남은 에너지 0.85·밝기 0.80, 잔잔은 에너지 0.20·밝기 0.45. 태그가 여러 개면 평균을 씁니다.

**2. 곡의 최종 점수**

```text
취향 = 0.8 × 이번 차례 멤버와 비슷함 + 0.2 × 다른 멤버들의 평균
점수 = 0.35 × 분위기 + 0.65 × 취향 + 0.2 × 인기도(0~1)
```

멤버가 돌아가며 자기 점수가 가장 높은 곡을 하나씩 고릅니다. 그래서 한 사람의 취향으로 쏠리지 않습니다. 한 가수는 최대 2곡이고, 제목이 같은 곡은 한 번만 넣습니다.

**20곡은 최대치입니다.** 분위기 비슷함이 0.4보다 낮거나 취향 비슷함이 0.6보다 낮은 곡은 자리가 남아도 넣지 않습니다. 취향과 분위기가 정반대일 때도 가장 가까운 5곡은 추천합니다. 유사도를 0으로 하면 취향 기준을, 100으로 하면 분위기 기준을 쓰지 않습니다.

**3. 사용자가 정하는 조절값** (`recommendations/tuning.py`)

유사도는 5단계, 상황 반영도는 1씩 움직이며 50이 기본값입니다. 상황 반영도는 AI가 고를 때 가장 가까운 단계의 지시문을 씁니다. AI가 고를 때는 단계별 지시문으로, 수치로 고를 때는 아래 값으로 반영합니다.

| 담은 곡과의 유사도 | 0 새로운 발견 | 25 | 50 기본 | 75 | 100 아주 비슷하게 |
| --- | --- | --- | --- | --- | --- |
| 취향 비중 | 0.10 | 0.375 | 0.65 | 0.80 | 0.95 |
| 분위기 비중 | 0.90 | 0.625 | 0.35 | 0.20 | 0.05 |
| 같은 장르 가산점 | 0 | 0.06 | 0.12 | 0.18 | 0.24 |

| 상황 반영도 | 0 분위기만 맞게 | 25 | 50 기본 | 75 | 100 제목부터 센스 있게 |
| --- | --- | --- | --- | --- | --- |
| AI가 고를 때 | 분위기에 맞는 인기곡 | 인기곡 위주 | 지시문 없음 | 제목·가사가 이어지는 곡 위주 | 제목이 이어지는 곡 우선 |
| AI가 생각하는 정도 | 낮음 (10~20초) | 낮음 | 낮음 | 모델 기본값 | 모델 기본값 (20~40초) |
| 인기곡 가산점 (수치로 고를 때) | 최대 0.4 | 최대 0.3 | 최대 0.2 | 최대 0.15 | 최대 0.1 |

제목이 상황과 이어지는지는 AI만 판단할 수 있어서, 그룹 추천이나 AI 실패 시에는 인기곡 가산점만 바뀝니다. 단계가 높아도 가사 내용이 상황과 어긋나는 곡은 빼도록 지시합니다. 담은 곡이 없으면 유사도는 쓰지 않습니다.

## E. 핵심 기능

| 기능 | 설명 | 관련 번호 |
| --- | --- | --- |
| 상황 이해 추천 | "날씨 흐린데 공부해야 하네"에서 공부를 시작할 의욕이 필요하다는 것까지 파악 | F06, F07 |
| 방향 바꾸기 | 더 신나게, 더 잔잔하게, 응원해 줘, 웃기게 | F06, F07 |
| 그룹 취향 섞기 | 2~6명의 취향을 반영하고 멤버별 비율 표시 | F04, F05, F07, F08 |
| 없는 곡 추가 | 검색 결과가 적으면 Genius에서 찾아 추가 | F03 |
| 이어 듣기 | 카세트 화면에서 미리듣기를 이어서 재생 | F09 |
| 커뮤니티 | 플레이리스트 공개, 댓글, 좋아요 | F10, F11 |

## F. 생성형 AI 활용

| 활용 | 내용 | 믿을 수 있게 한 방법 | 관련 번호 |
| --- | --- | --- | --- |
| 상황 이해와 선곡 | 필요한 분위기를 파악해 곡과 이유 작성 | 실제로 있는 곡만 표시, 실패 시 수치 추천 | F06, F07, F08 |
| 분위기 해석 | 문장을 태그로 변환 | 정해 둔 18개 태그만 허용 | F06 |
| 추천 이유 | 그룹 추천곡마다 한 문장 | 추천된 곡 번호와 길이 검사 | F08 |
| 새 곡 수치 추정 | 에너지, 밝기 등 8개 | 40곡을 원본과 비교: 평균 오차 에너지 0.11, 밝기 0.14 (0~1 기준) | F03 |
| 개발 보조 | 📝 사용한 도구와 맡긴 일 | 📝 직접 검토한 방법 | - |

- 같은 입력은 저장한 응답을 다시 써서 GMS 크레딧을 아낍니다.
- 닉네임과 회원 번호는 AI에 보내지 않습니다.
- 한계: 상황 추천은 보통 20~40초, 길면 1분쯤 걸립니다. 추천 만족도는 아직 측정하지 않았습니다.

## G. 서비스 URL

배포하지 않았습니다 (F1305 선택 과제). 방법은 [K. 실행 방법](#k-실행-방법-windows-powershell)의 배포 항목에 있습니다.

## H. Git 활용

과제 번호 **NF1301**에 해당합니다. 자세한 규칙은 [협업 문서](docs/COLLABORATION.md)에 있습니다.

| 원칙 | 내용 | 점검 결과 |
| --- | --- | --- |
| 브랜치 | GitHub Flow, 이름에 요구사항 번호 포함 | 기능 브랜치는 대부분 지킴. 디자인·삭제 브랜치에는 번호가 없음 |
| 커밋 메시지 | `feat`, `fix`, `chore`로 목적 표시 | 대부분 지킴. 초기 테스트 커밋과 `genius API 데이터셋 보완`은 지키지 못함 |
| 커밋 시점 | 기능 하나가 끝나면 커밋하고 하루 한 번 이상 병합 | 본 개발 기간(12월 21~23일)에 매일 병합함 |
| 병합 | MR로만 `master`에 병합, 상대가 확인 | 첫 커밋을 빼고 모두 MR로 병합함. 작성자가 직접 병합한 경우가 많아 상대 확인은 부족했음 |

| 브랜치 | 용도 | 관련 번호 | 담당 |
| --- | --- | --- | --- |
| `chore/mr-template`, `feature/test`, `1211.mergetest`, `test2` | MR 양식, 병합 연습 | - | 공통 |
| `chore/data-sources`, `chore/kickoff` | 데이터 출처, 태그·역할 확정 | - | 공통 |
| `feature/F03-kaggle-data` | 곡 데이터 정제 | F03 | 정진혁 |
| `feature/F03-korean-search` | 한글 검색 | F03 | 정진혁 |
| `feature/F07-duo-recommend` | 두 사람 추천 (이후 `/solo`로 통합) | F06~F08 | 정진혁 |
| `feature/F07-group-recommend` | 그룹 추천 | F06~F08 | 정진혁 |
| `feature/design-themes` | 화면 디자인, 카세트 재생 | F09 | 정진혁 |
| `feature/F09-itunes-covers` | 커버와 미리듣기 | F09 | 정진혁 |
| `feature/F09-genius-add` | Genius에서 곡 추가 | F03 | 정진혁 |
| `feature/F06-situation-ai` | AI 상황 추천 | F06, F07, F09 | 정진혁 |
| `codex/F04-group-room` | 그룹 생성·참여 | F04 | 양우진 |
| `codex/F05-F10-F11-F13-foundation` | 곡 담기, 공유, 댓글·좋아요, 마이페이지 | F05, F10, F11, F13 | 양우진 |
| `codex/F07-solo-recommendation` | 노래 추천받기 화면 | F07 | 양우진 |
| `codex/F10-home-group-playlists` | 홈의 그룹 플레이리스트, Genius 정보 | F10 | 양우진 |
| `codex/F07-situation-playlist` | 상황만 적는 추천, 그룹 초대 링크 | F04, F07 | 양우진 |
| `codex/session-design-deletion` | 로그인 유지, 디자인 저장, 삭제 | F01, F04, F10 | 양우진 |
| `docs/readme-requirements` | README와 구현 상태 정리 | - | 정진혁 |
| `feature/F10-community-fixture` | 커뮤니티 샘플 fixture, 데이터 이용 조건 | F10, F11 | 정진혁 |

**브랜치 문제와 원인**

| 문제 | 원인 | 해결 |
| --- | --- | --- |
| `feature/F09-itunes-covers` 병합 때 README 충돌 | 두 브랜치가 README의 같은 부분을 수정 | `master`를 먼저 합쳐 양쪽 내용을 남김 |

**GitLab 커밋 내역** (`master`, 2026년 12월 23일)

| 최근 커밋 | 이전 커밋 |
| --- | --- |
| ![GitLab 최근 커밋 목록](docs/images/commits-1.jpg) | ![GitLab 이전 커밋 목록](docs/images/commits-2.jpg) |

## I. 어려웠던 점과 배운 점

| 관련 번호 | 문제 | 원인 | 해결 | 배운 점·느낀 점 |
| --- | --- | --- | --- | --- |
| F03 | 한글로 가수를 검색하면 안 나옴 | 데이터의 이름이 영어 | 한글 이름을 영어 이름과 연결 | 📝 |
| F06, F07 | AI가 고른 곡을 우리 DB에서 못 찾음 | 이름 표기가 다르거나 DB에 없음 | 이름을 맞추고 Genius에서 한 번 더 확인 | 📝 |
| F06 | 공부 상황에 처지는 노래를 추천 | 단어를 태그로만 바꿔서 해석 | AI가 상황을 이해해 직접 고르게 변경 | 📝 |
| F06 | 상황이 달라도 같은 인기곡이 반복 (12개 상황 중 9개에 같은 곡) | 어디에나 어울리는 곡을 AI가 습관처럼 고름 | 가사까지 확인하고 상황에 맞는 곡만 고르게 지시문 수정 | 📝 |
| F07 | 여러 명이 동시에 추천받으면 저장 실패 | SQLite는 한 번에 한 명만 저장 가능 | 저장 차례를 기다리게 설정 (`transaction_mode`) | 📝 |
| F09 | 팀원 화면에서만 미리듣기가 안 됨 | 데이터 동기화 명령이 커버만 복사 | 미리듣기도 채우게 수정 | 📝 |

## J. 실행 화면

화면 속 회원과 댓글은 캡처용 샘플입니다.

| 홈 (F04) | 노래 추천받기: 상황을 이해한 내용과 추천곡 (F06~F09) |
| --- | --- |
| ![홈](docs/images/home.jpg) | ![노래 추천받기: 상황을 이해한 내용과 추천곡](docs/images/solo.jpg) |

| 그룹 방: 멤버별 반영 비율과 추천 이유 (F04~F09) | 공유 플레이리스트 (F10) |
| --- | --- |
| ![그룹 방: 멤버별 반영 비율과 추천 이유](docs/images/group.jpg) | ![공유 플레이리스트](docs/images/playlists.jpg) |

| 플레이리스트 상세, 댓글·좋아요 (F08~F11) | 마이페이지 (F02, F13) |
| --- | --- |
| ![플레이리스트 상세, 댓글·좋아요](docs/images/playlist.jpg) | ![마이페이지](docs/images/me.jpg) |

## K. 실행 방법 (Windows PowerShell)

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
..\.venv\Scripts\python.exe manage.py loaddata tracks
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

`loaddata tracks`는 실제 곡 61,112곡을 넣으며 1분쯤 걸립니다. **이미 쓰던 DB에는 다시 실행하지 말고** 아래 명령으로 빈 커버와 미리듣기만 채우세요.

```powershell
..\.venv\Scripts\python.exe manage.py migrate
..\.venv\Scripts\python.exe manage.py sync_track_artwork
```

### API 키 (NF1302)

키는 `backend/.env`에만 넣습니다. 이 파일은 Git에 올라가지 않으므로 각자 설정합니다. 키가 없어도 기본 추천은 동작합니다.

| 이름 | 용도 | 관련 번호 |
| --- | --- | --- |
| `GMS_API_KEY`, `GMS_BASE_URL`, `GMS_MODEL` | 상황 이해, 추천 이유 | F06~F08 |
| `GENIUS_ACCESS_TOKEN` | 없는 곡 찾기 | F03 |
| `YOUTUBE_API_KEY` | 곡 재생 시 YouTube 영상 조회. 키를 설정하지 않으면 저장된 미리듣기 사용 | F09 |
| `JAMENDO_CLIENT_ID` | Jamendo 곡 데이터가 필요할 때 설정 | F09 |
| `GOOGLE_CLIENT_ID` | 구글 로그인. 비워 두면 버튼이 보이지 않음 | F01 |

Kaggle 원본을 다시 정제할 때만 `pip install -r requirements-data.txt`가 필요합니다.

### 커뮤니티 샘플 (F10, F11)

`loaddata tracks`를 마친 DB에서 실행하면 공개 플레이리스트 3개와 댓글 4개, 좋아요가 들어갑니다. 샘플 계정으로는 로그인할 수 없습니다.

```powershell
..\.venv\Scripts\python.exe manage.py loaddata community
```

### 검사

백엔드 폴더에서:

```powershell
..\.venv\Scripts\python.exe manage.py check
..\.venv\Scripts\python.exe manage.py makemigrations --check --dry-run
..\.venv\Scripts\python.exe manage.py test
```

프론트 폴더에서 `npm.cmd run build`. GitLab CI에도 Python 3.11 검사와 Vue 빌드를 등록했지만, 연결된 러너가 없어 아직 실행된 적은 없습니다. push할 때마다 실패로 표시되지 않도록 수동 실행으로 바꿨으며, 러너를 연결하면 GitLab의 Build > Pipelines에서 실행할 수 있습니다.

### 다른 기기에서 그룹 초대 테스트

같은 사설 네트워크라면 한 사람만 Django 서버를 위와 같이 실행하고, 프론트 터미널에서는 `npm.cmd run dev:lan`을 실행하세요. Vite가 표시하는 **Network** 주소를 두 사람 모두 브라우저에서 엽니다. 그룹을 만든 사람이 그룹 방에서 초대 링크를 복사하거나 코드를 공유합니다. 초대받은 사람은 같은 사이트에서 로그인 또는 회원가입한 뒤 **참여하기**를 누릅니다.

팀원 PC에서 Network 주소가 열리지 않으면 두 기기가 같은 네트워크에 연결되어 있는지, 해당 포트가 Windows 방화벽의 사설 네트워크에서 허용되어 있는지 확인하세요. 학교나 회사 네트워크가 기기 간 연결을 차단하면 같은 Wi-Fi에서도 접속할 수 없습니다. `127.0.0.1`은 브라우저를 실행한 기기 자신을 가리킵니다. 각자 실행한 Django는 각자의 DB에서 초대 코드를 조회하므로 한 서버를 함께 사용해야 합니다.

### 다른 네트워크에서 접속할 수 있게 배포

Vue와 Django를 하나의 공개 HTTPS 주소에서 제공하고, 그룹과 회원 데이터는 그 Django가 사용하는 하나의 DB에 저장합니다. 아래는 Linux 호스트 한 대에 배포하는 예시입니다.

1. 프론트에서 `VITE_API_BASE_URL=/api/v1`과 `VITE_PUBLIC_SITE_URL=https://music.example.com`을 설정한 뒤 `npm ci`, `npm run build`를 실행합니다. 주소는 실제 도메인으로 바꿉니다.
2. 백엔드는 `DJANGO_DEBUG=false`, 배포용 `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS=music.example.com`을 설정합니다. `DJANGO_DB_PATH`는 영속 디스크의 쓰기 가능한 폴더 안에 둡니다. 기존 그룹과 코드를 사용하려면 운영할 DB에 해당 그룹 데이터가 있어야 합니다.
3. 백엔드 가상환경에 `requirements.lock.txt`와 배포용 WSGI 서버(예: Gunicorn)를 설치합니다. `backend`에서 `python manage.py migrate`를 실행하고 `gunicorn --bind 127.0.0.1:8000 config.wsgi:application`으로 실행합니다. 운영 환경에서는 서비스 관리자로 프로세스를 유지합니다.
4. 도메인을 호스트에 연결하고, Caddy에서 빌드된 Vue와 Django API를 아래처럼 제공하세요. 서버의 실제 `frontend/dist` 경로를 지정합니다. [Caddy SPA 구성](https://caddyserver.com/docs/caddyfile/patterns#single-page-apps-spas)

```caddyfile
music.example.com {
    handle /api/* {
        reverse_proxy 127.0.0.1:8000
    }
    handle {
        root * /srv/mood-together/frontend/dist
        try_files {path} /index.html
        file_server
    }
}
```

배포 주소의 `/api/v1/health/`가 응답하면, 해당 주소에서 두 계정으로 그룹 생성과 링크 접속·참여를 확인합니다.

## 문서

- [API 명세](docs/API.md)
- [모델과 인터페이스](docs/ARCHITECTURE.md)
- [협업 규칙](docs/COLLABORATION.md)
- [기획 대응과 일정](docs/PLAN.md)
- [Notion 기획명세](https://app.notion.com/p/PJT-4325daaee3e7817c85d8d669aba93937)
