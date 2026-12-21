# API 계약 v1 (Notion STEP 6)

Base `/api/v1`, JSON, URL 끝 `/` 필수. 인증 `Authorization: Token <key>`.
**501은 스켈레톤의 의도된 TODO 응답**입니다. 각 담당자가 구현하면 오른쪽 목표 응답으로 교체합니다.

| F번호 | Method·URL | 인증 | 현재 | 목표 성공 응답 |
| --- | --- | --- | --- | --- |
| 공통 | GET `/health/` | X | 200 | `{status:"ok"}` |
| F01 | POST `/accounts/signup/` | X | 201 | `{key}` |
| F01 | POST `/accounts/login/` | X | 200 | `{key}` |
| F01 | POST `/accounts/logout/` | O | 200 | `{detail}` (dj-rest-auth) |
| F02 | GET/PATCH `/accounts/me/` | O | 200 | `{id,username,nickname,favorite_genres}` |
| F03 | GET `/tracks/?q=Demo&page=1` | X | 200 | `{count,next,previous,results:Track[]}` |
| F06 | GET `/tags/` | X | 200 | `[{id,name}]` (보조 API) |
| F04 | POST `/groups/` | O | 501 | 201 `{id,name,invite_code,members}` |
| F04 | POST `/groups/members/` | O | 501 | 201 `{group_id,members}` |
| F04 | GET `/groups/{id}/` | O·멤버 | 501 | 200 `{id,name,invite_code,members}` (화면 조회용 보조 API) |
| F05 | PUT `/groups/{id}/seeds/` | O·멤버 | 501 | 200 `{member,tracks}` |
| F06~08 | POST `/groups/{id}/recommendations/` | O·멤버 | 501 | 201 `{playlist_id,mood_tags,member_ratio,fallback,tracks}` |
| F10 | GET `/playlists/?ordering=-likes&page=1` | X | 501 | 200 `{count,next,previous,results:[{id,title,mood_tags,like_count}]}` |
| F10 | GET `/playlists/{id}/` | 공개 또는 소유자 | 501 | 200 `{id,title,owner_id,is_public,tracks,comments,like_count,liked,member_ratio}` |
| F10 | PATCH `/playlists/{id}/` | O·소유자 | 501 | 200 수정 결과 |
| F11 | POST `/playlists/{id}/comments/` | O·조회 가능 | 501 | 201 `{id,user,content,created_at}` |
| F11 | POST `/playlists/{id}/likes/` | O·조회 가능 | 501 | 200 `{liked,like_count}` |

## 요청 계약

- signup: username, nickname, password1, password2. 가입 즉시 key 발급. 비밀번호 확인·Django 검증·해시 저장.
- login: username, password. key 문자열.
- me PATCH: favorite_genres 문자열 배열 1~3개, nickname 선택. username/id 변경 불가.
- tracks: q 필수1~100자, page 선택. 곡명/아티스트 검색, 페이지당20.
- groups 생성: name 1~100자. 참여: invite_code 문자열. 정원2~6명은 완성 목표, 생성 직후 방장1명 허용.
- seeds PUT: 중복 없는 track_ids 3~5개. 요청자 자신의 멤버 씨드만 교체해야 함.
- recommendations: mood_text 최대100자 또는 tags 문자열 배열1~3개 중 하나 이상. tags는 DB Tag.name만 허용. user_id는 받지 않음. 모든 멤버3곡 이상·그룹2~6명 검증.
- playlist PATCH: title, is_public. owner/group/기여자를 임의로 변경하지 못하도록 구현.
- comments: content 비어 있지 않은 문자열. 최대1000자 제한은 저장 구현 시 serializer에도 추가.
- list ordering: `-created_at` 또는 `-likes`, 페이지당10개 (구현 예정).

## 응답 DTO

Track은 `{id,title,artist,album,genre,cover_url,preview_url,youtube_id,tags,energy,valence,tempo}`.
artist는 **이름 문자열**, tags는 이름 배열. URL/영상ID는 미확보 시 빈 문자열, 수치는 null 허용.
추천 tracks는 `[{track:Track,reason:string,contributors:user_id[]}]`, member_ratio는 `[{user_id,nickname,ratio}]` (ratio 합계1).
Group.members는 `[{user_id,nickname,tracks:Track[]}]`. 상세의 owner_id로 공개 전환 버튼을 제어합니다.
공통 예시는 [examples.json](../contracts/examples.json). 합의되지 않은 API(F13 내 그룹/저장목록)는 임의 등록하지 않았습니다.

## 오류와 권한

400 필드 오류/비밀번호 불일치/준비 미완료,401 인증 없음·유효하지 않은 토큰,403 비멤버·타인 수정,404 없음·비공개,409 정원 초과(구현 예정),405 method 불일치,429 익명 제한.
DRF 기본 형식: `{"detail":"…"}` 또는 `{"필드":["…"]}`. 프론트의 errorMessage가 두 형태를 처리합니다.
501: `{"detail":"F04 구현 예정","code":"NOT_IMPLEMENTED","feature":"F04","owner":"양우진"}`.
비공개 목록은 소유자만 접근하도록 기본 경계를 둡니다. 그룹 멤버가 저장 결과를 함께 열람하는 정책은 구현 시 팀 합의 후 selectors에 추가하세요.

## 보안·외부 연동

GMS_API_KEY/LASTFM_API_KEY/YOUTUBE_API_KEY/DJANGO_SECRET_KEY는 backend/.env만 사용.
VITE_API_BASE_URL은 공개 주소만 포함. 기본값 /api/v1로 개발 proxy 사용.
토큰은 Pinia 메모리에 보관하며 새로고침 시 재로그인. HTTPS 배포 전제. AI 실제 호출·크레딧 사용 없음.
AI 출력 검증/캐시/timeout/retry/fallback은 정진혁 구현 영역이며 현재 서비스가 갖춘 기능으로 표기하지 않습니다.
