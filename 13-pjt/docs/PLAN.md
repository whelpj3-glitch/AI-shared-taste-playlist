# Notion STEP 0~7 대응표

출처: [관통 PJT 기획명세 단계별 작성 틀](https://app.notion.com/p/PJT-4325daaee3e7817c85d8d669aba93937).
원문을 수정하지 않고 읽기 사본에서 확인했습니다. PDF에서는 기술 스택만 반영했습니다.
원문 STEP 2 이후는 검수 필요 초안입니다. 수치·API 계약을 출발점으로 반영하되 실제 구현/검증 여부를 아래에 표시합니다.

| STEP | 코드·문서 대응 | 현재 상태 |
| --- | --- | --- |
| 0 그라운드룰·팀 구성 | README, COLLABORATION, 기능별 소유 폴더 | 반영 |
| 1 문제 정의·서비스 기획 | 여러 사람의 취향 + 함께할 상황, HomeView | 화면 골격 |
| 2 요구사항 명세 | F01~F13별 TODO와 계약 | 아래 추적표 |
| 3 데이터·추천 설계 | music 모델/fixture, recommendations 서비스·프롬프트 | 데모 데이터 및 교체 지점 |
| 4 프로젝트 구조 | accounts/music/groups/recommendations/community 5개 앱, 11개 모델 | 모델·migration |
| 5 화면 설계 | 6개 화면군(로그인·가입 분리 7개 View), 입력/결과 한 페이지 | 라우트·빈/로딩/오류 상태 |
| 6 API·보안 | API.md, contracts, Token, .env, CORS | 인증·검증 경계, 기능별 TODO |
| 7 작업·일정 | 기능별 F번호, 선행 관계, 고정 파일 소유표 | D1~D14 일정 참고 |
| 심화 AI | mood/reason 프롬프트와 AILog | 노래 추천(`/solo`)과 그룹 추천에 GMS 연결 |

## 기능 추적

| 번호 | 담당 | 작업 자리 | 상태 |
| --- | --- | --- | --- |
| F01 회원 | 양우진 | accounts, AuthForm, accounts store | 가입·로그인·로그아웃 동작 |
| F02 설문 | 양우진 | User.favorite_genres, MeView, MyPageView | 곡 장르 목록에서 1~3개 선택·저장 동작 |
| F03 곡 검색 | 정진혁 | music, TrackSearch·TrackCard | q 필수, 20개 페이지네이션, 정확도·인기순 정렬, 실제 61,112곡 |
| F04 그룹 | 양우진 | groups/views, HomeView·GroupRoomView | 생성, 초대 코드·링크 참여, 상세, 삭제 동작 |
| F05 씨드 1~5곡 | 양우진 | SeedTrack, SeedSerializer, GroupRoomView | 멤버별 1~5곡 저장 동작 |
| F06 분위기 | 정진혁 | recommendations/ai·prompts, MoodFields | 노래 추천과 그룹 추천에서 GMS 해석, 실패 시 단어 규칙. `/solo`는 AI가 상황을 이해해 직접 선곡 |
| F07 추천20곡 | 정진혁 | recommendations/group·services, SoloRecommendView·RecommendPanel | `/solo` 1~6명 상황 추천 최대 20곡, 그룹 방 2~6명 → 최대 20곡 저장 |
| F08 이유·기여자 | 정진혁 | PlaylistTrack.reason/contributors, ai·prompts | GMS 이유 생성, 실패 시 기본 문장. 기여자에는 실제 회원만 기록 |
| F09 미리듣기 | 정진혁 | TrackCard, preview_url/youtube_id | URL 있으면 재생, iTunes·Jamendo 명령 동작, YouTube TODO |
| F10 공유 | 양우진 | community, PlaylistList·Detail | 목록·상세, 공개 전환, 제목 수정, 삭제 동작 |
| F11 댓글·좋아요 | 양우진 | Comment, Playlist.like_users, community components | 댓글 작성·본인 댓글 삭제, 좋아요 토글 동작 |
| F12 피드백 | 정진혁 | 추후 기능 | Could, 모델·API 미등록 |
| F13 마이페이지 | 양우진 | MyPageView | 내 장르, 내 그룹, 내 플레이리스트 동작 |

## 역할 분담 (12/21 확정)

**정진혁: 음악 데이터 + AI 추천**
1. Kaggle 곡 500개 이상 정제해서 fixture 올리기
2. 곡에 분위기 태그 붙이기 (`backend/apps/music/moods.py` 기준)
3. F09 미리듣기 (iTunes, Jamendo, YouTube)
4. F06 분위기 해석 / 5. F07 추천 20곡 / 6. F08 추천 이유
- 백엔드: `apps/music`, `apps/recommendations` (추천 API view 포함)
- 프론트: `components/music`, `components/recommend`, `stores/music.js`, `stores/recommend.js`
- 키: `JAMENDO_CLIENT_ID`, `YOUTUBE_API_KEY`, `GMS_*`

**양우진: 그룹 + 커뮤니티 + 화면**
1. F04 그룹 생성·참여·상세 / 2. F05 씨드곡 1~5개 저장
3. F10 플레이리스트 공유 / 4. F11 댓글·좋아요 / 5. F13 마이페이지
6. 커뮤니티 샘플 데이터 (fixture)
- 백엔드: `apps/accounts`, `apps/groups`, `apps/community`
- 프론트: `views` 전체(추천 화면은 RecommendPanel을 import만), `components/accounts`, `components/community`, `stores/accounts.js`, `stores/groups.js`, `stores/community.js`
- 키: 없음

**같이**
- 시작 전: chore/data-sources 병합 ✅ → chore/kickoff 병합 → pull → migrate → loaddata demo
- 분위기 태그 18개 확정 ✅ (아래)
- 마지막: 통합 테스트, ERD 수정, README, 발표자료

**규칙**
- 자기 담당 폴더만 수정 (경로 표는 COLLABORATION.md)
- 공통 파일(config, router, requirements, package.json, 문서, tests)은 먼저 말하고 한 명만 수정
- 기능 하나 끝날 때마다 MR 올리고 병합

## 분위기 태그 (18개 확정)

정의 위치: `backend/apps/music/moods.py`. `migrate` 하면 `music/migrations/0003_seed_mood_tags.py`가 DB에 자동 생성하고, 화면은 `GET /api/v1/tags/`로 읽습니다.

| 수치 규칙으로 자동 부여 (12) | GMS·수동 부여 (6) |
| --- | --- |
| 차분, 신남, 잔잔, 감성, 우울, 설렘, 파티, 운동, 집중, 휴식, 드라이브, 산책 | 새벽, 비오는날, 여행, 아침, 위로, 몽환 |

태그를 바꾸려면 moods.py와 새 migration을 함께 추가합니다(0003은 수정 금지).

## 실제 AI·데이터 구현 시

- 데이터 출처 확정: Kaggle(기본 곡), iTunes(커버·미리듣기, 키 없음), Jamendo(전체 듣기·라이선스), YouTube(영상). 이 밖의 출처는 사용하지 않습니다.
- 분위기 태그: 위 18개로 확정. energy·valence·tempo 수치 규칙(`moods.match_tags`)으로 부여하고, 규칙이 없는 태그와 수치가 없는 곡만 GMS로 분류해 fixture에 저장.
- AI는 문장→허용 태그·수치 범위, 곡별 이유만 생성. 선곡은 알고리즘이 담당.
- 그룹 추천(`recommendations/group.py`): 멤버가 돌아가며 한 곡씩 고르는 방식(6명이어도 각자 3곡 이상). 분위기 .35 / 취향 .65, 취향 중 차례 멤버 .8, 같은 장르·인기 가산점. 좋아요와 공동 등장은 사용하지 않음.
- 비율은 실제 61,112곡으로 취향이 다른 그룹을 비교해 정함. 사용자 평가는 아직 하지 않음.
- AI 실패 시 태그 기반 기본 추천과 fallback=true. 없는 곡/태그/멤버를 AI 응답에서 허용하지 않음.
- GMS는 OpenAI Responses 형식(`{GMS_BASE_URL}/responses`)으로 호출(12/22 실제 응답 확인). 모델명·주소는 환경 변수로 주입하고 키가 없으면 호출하지 않음.
- AILog 입력은 개인정보 최소화, 캐시에는 모델/프롬프트 버전과 허용 태그를 포함. 보존 기간·캐시 유효기간은 구현 시 합의.
