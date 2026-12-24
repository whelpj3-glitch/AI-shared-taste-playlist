# API 계약 v1 (Notion STEP 6)

Base `/api/v1`, JSON, URL 끝 `/` 필수. 인증 `Authorization: Token <key>`.
**501은 스켈레톤의 의도된 TODO 응답**입니다. 각 담당자가 구현하면 오른쪽 목표 응답으로 교체합니다.

| F번호 | Method·URL | 인증 | 현재 | 목표 성공 응답 |
| --- | --- | --- | --- | --- |
| 공통 | GET `/health/` | X | 200 | `{status:"ok"}` |
| F01 | POST `/accounts/signup/` | X | 201 | `{key}` |
| F01 | POST `/accounts/login/` | X | 200 | `{key}` |
| F01 | GET `/accounts/google/` | X | 200 | `{client_id}` 비어 있으면 구글 로그인을 쓰지 않음 |
| F01 | POST `/accounts/google/` | X | 200·201 | `{key,created}` 첫 로그인은 가입하고 201 |
| F01 | POST `/accounts/logout/` | O | 200 | `{detail}` (dj-rest-auth) |
| F02 | GET/PATCH `/accounts/me/` | O | 200 | `{id,username,nickname,favorite_genres,design_theme,design_style,playlist_view}` |
| F03 | GET `/tracks/?q=Demo&page=1` | X | 200 | `{count,next,previous,results:Track[]}` |
| F09 | GET `/tracks/{id}/preview/` | X | 200 | `{youtube_id,youtube_status}`, 검색 성공 시 `youtube_alternates` 포함 |
| F03 | POST `/tracks/genius/` | O | 201·200 | `{genius_id}` → Track. Genius 검색 결과를 우리 곡으로 추가 |
| F06 | GET `/tags/` | X | 200 | `[{id,name}]` (보조 API) |
| F02 | GET `/genres/` | X | 200 | `[string]` 설문 장르 18개 중 곡이 있는 것 (`music/genres.py` 순서) |
| F04 | POST `/groups/` | O | 구현 | 201 `{id,name,invite_code,members}` |
| F04 | POST `/groups/members/` | O | 구현 | 201 `{group_id,members}` (재참여 200) |
| F04 | GET `/groups/{id}/` | O·멤버 | 구현 | 200 `{id,name,invite_code,members,owner_id}` |
| F04 | DELETE `/groups/{id}/` | O·방장 | 구현 | 204. 다른 멤버·비멤버 403, 없는 그룹 404 |
| F05 | PUT `/groups/{id}/seeds/` | O·멤버 | 구현 | 200 `{member,tracks}` |
| F06~08 | POST `/groups/{id}/recommendations/` | O·멤버 | 구현 | 201 `{playlist_id,title,mood_tags,member_ratio,fallback,tracks}` |
| F07 | POST `/recommendations/solo/` | O | 201 | `{playlist_id,title,mood_tags,fallback,understood,member_ratio,tracks}` 1~6명의 상황·취향으로 개인 비공개 플레이리스트 최대 20곡 저장 |
| F07 | POST `/groups/{id}/recommendations/local/` | O·멤버 | 201 | 같은 화면에서 입력한 2~6명의 취향으로 최대 20곡을 그룹에 비공개 저장 |
| F10 | GET `/playlists/?ordering=-likes&page=1&mood=운동` | X | 구현 | 선택한 `mood` 태그로 페이지 구분 전에 필터링. `available_moods`에는 전체 공개 목록에서 쓰는 태그를 반환. |
| F10 | GET `/playlists/?scope=groups` | X | 구현 | 공개 그룹 플레이리스트만 조회. 목록 항목에 `group_id,group_name,is_member` 추가 |
| F10 | GET `/playlists/{id}/` | 공개·소유자·그룹 멤버 | 구현 | 200 `{id,title,owner_id,is_public,mood_tags,tracks,comments,like_count,liked,member_ratio}` |
| F10 | PATCH `/playlists/{id}/` | O·소유자 | 구현 | 200 수정된 상세 응답 |
| F10 | DELETE `/playlists/{id}/` | O·작성자 | 구현 | 204. 조회 가능한 다른 사람의 목록 403, 조회 불가 404 |
| F13 | GET `/groups/` | O | 구현 | 200 `[{id,name,member_count}]` 내가 속한 그룹 |
| F13 | GET `/playlists/mine/?page=1` | O | 구현 | 200 `{count,next,previous,results:[{id,title,mood_tags,like_count}]}`. 내가 만든 것 + 내 그룹의 것, 비공개 포함 |
| F11 | POST `/playlists/{id}/comments/` | O·조회 가능 | 구현 | 201 `{id,user,user_id,content,created_at,can_edit}` |
| F11 | PATCH `/playlists/{id}/comments/{comment_id}/` | O·댓글 작성자 | 구현 | 200 수정된 댓글 |
| F11 | DELETE `/playlists/{id}/comments/{comment_id}/` | O·댓글 작성자 | 구현 | 204. 다른 사람의 댓글은 403 |
| F11 | POST `/playlists/{id}/likes/` | O·조회 가능 | 구현 | 200 `{liked,like_count}` |

## 요청 계약

- 곡을 재생하면 페이지 내 YouTube 플레이어에서 해당 곡을 엽니다. 가수·공식 유통 채널의 뮤직비디오, 가수·Topic 채널의 음원, 조회수순 라이브 공연, 그 밖의 같은 곡 순으로 삽입 가능한 후보를 시도합니다. 한글·영문 표기를 함께 확인하며 첫 검색에서 공식 뮤직비디오가 안 보이면 뮤직비디오를 한 번 더 검색합니다. `youtube_status`는 `available`, `not_found`, `quota_exceeded`, `rate_limited`, `not_configured` 중 하나입니다. 첫 조회에서 영상 주소를 확보할 수 없으면 iTunes 미리듣기를 사용합니다. YouTube 조회가 일시적으로 제한되면 잠시 동안 새 외부 요청을 중단하며 기존 캐시는 계속 사용합니다. 삽입 재생 오류 또는 재생 시작 시간 초과로 후보가 소진되면 `?more=1`로 검색 범위를 한 번 넓힙니다. 후보를 모두 재생할 수 없거나 조회가 실패하면 YouTube 링크와, 주소가 있는 곡의 iTunes 30초 미리듣기를 선택할 수 있습니다. 기타 YouTube 검색 오류에는 503을 반환합니다. 영상 ID는 최대 7일간 backend/.cache/youtube에 캐시하고 API 키는 응답에 포함하지 않습니다.
- signup: username, nickname, password1, password2. 가입 즉시 key 발급. 비밀번호 확인·Django 검증·해시 저장.
- login: username, password. key 문자열.
- google: `{credential}`. 구글 버튼이 준 ID 토큰을 서버가 구글 라이브러리로 검사합니다. 회원은 구글의 고유 번호로 구분하고 이메일은 저장하지 않습니다. 기존 아이디 계정과 합치지 않습니다. 잘못된 토큰 400, 설정 없음 404, 구글 연결 실패 503.
- `me` PATCH는 `favorite_genres` 문자열 배열 1~3개와 `nickname`, `design_theme`, `design_style`을 부분 수정할 수 있습니다. `username`과 `id`는 읽기 전용입니다. 색은 `duotone`, `pastel`, `pop`, `aurora`, `mono`, `earth`, `neon`, `winter`, 스타일은 `default`, `calm`, `wide`를 허용하며 잘못된 값은 400입니다. 기본은 `duotone`과 `default`입니다.
- `playlist_view`는 공유 플레이리스트 화면의 계정별 보기 방식입니다. `cards`(카드형, 기본값)와 `cds`(CD 진열형)를 `me` PATCH로 저장할 수 있으며 잘못된 값은 400입니다.
- 삭제 요청은 로그인하지 않으면 401입니다. 그룹을 삭제하면 멤버와 씨드곡 기록이 함께 삭제됩니다. 그룹에서 만든 플레이리스트는 그룹 연결만 해제되어 작성자에게 남고, 기존 공개 여부를 유지합니다. 플레이리스트를 삭제해도 곡 카탈로그의 Track은 유지됩니다.
- tracks: q 필수1~100자, page 선택. 곡명/아티스트 검색, 페이지당20. 정확히 같은 이름 → 앞부분이 같은 이름 → 포함 순서, 같은 순위는 인기순. 주요 가수·곡은 한글 이름(`아이유`, `봄날`)으로도 검색 (`music/aliases.py`). 로그인 상태에서 `include_genius=1`을 보내면 2자 이상 검색어의 첫 페이지에서 우리 곡이 5개보다 적을 때(사용자가 추가한 곡 제외) `genius_results: [{genius_id,title,artist,genius_url,cover_url}]`를, 외부 호출 실패 시 `genius_unavailable: true`를 반환합니다. 외부 결과는 아래 `tracks/genius/`로 추가해야 추천에 쓸 수 있습니다.
- tracks/genius POST: `{genius_id}`. 서버가 Genius·iTunes·GMS로 곡 정보, 커버·미리듣기, 분위기 수치(AI 추정)를 채워 추가하고 Track을 반환합니다. 새 곡 201, 이미 있는 곡 200, 외부 호출이나 분석 실패 503. 사용자당 분당 15회. 약 5초 걸립니다.
- groups 생성의 name은 1~100자입니다. 새 초대 코드는 영문 대문자와 숫자 8자리이며 소문자로 입력해도 됩니다. 기존 코드는 발급된 대소문자 그대로 사용합니다. 초대 링크의 `?invite=코드` 값은 로그인 또는 회원가입 후 홈의 참여 폼에 채워집니다. 특정 그룹을 골라 참여할 때는 `group_id`도 보내며 해당 그룹의 코드가 필요합니다. 그룹은 최대 6명이고 기존 멤버가 다시 참여해도 중복 추가되지 않습니다. 참여 API는 계정당 분당 30회를 초과하면 429를 반환합니다.
- seeds PUT: 중복 없는 track_ids 1~5개. 요청자 자신의 멤버 씨드만 교체해야 함.
- recommendations/solo: `{people:[{name,track_ids}],mood_text,tags}`. 첫 항목은 로그인한 사람이며, 추가 인원은 이름을 생략하면 `친구 1`부터 표시됩니다. 최대 6명, 이름 최대 30자입니다. `mood_text`에 상황을 입력하면 사람별 곡은 0~5개, 태그는 선택입니다. 태그만으로 분위기를 고르면 기존처럼 사람별 곡 3~5개가 필요합니다. 각 목록 안에서는 곡이 고유해야 하며, 여러 사람이 같은 곡을 고를 수 있습니다. `mood_text`가 있으면 AI가 상황을 이해해 곡을 직접 고르고, 실제로 있는 곡만 최대 20곡 돌려줍니다(부족해도 채우지 않음). 우리 곡에 없는 곡은 Genius에서 확인해 추가합니다. `understood`는 AI가 이해한 내용이며, AI를 쓸 수 없거나 5곡 미만이면 빈 값이고 수치 기반으로 어울리는 곡만 5~20곡 돌려줍니다. 선택 값 `direction`은 `lively`·`calm`·`cheer`·`funny`입니다. 선택 값 `similarity`(담은 곡과 비슷한 정도)와 `situation`(상황 반영도)는 아래 조절값 설명을 따릅니다. 보통 10~20초, `situation`이 63 이상이면 AI가 더 오래 생각해 20~40초 걸립니다. Genius·iTunes 조회는 단계마다 5초까지만 기다리고, 확인하지 못한 곡은 뺍니다. `{mood_text}`만 보내 단독 추천을 요청할 수 있으며 기존 `{track_ids,mood_text,tags}` 형식도 지원합니다.
- recommendations/local: `{people:[{track_ids,mood_text,tags}]}`. 사람별 곡 1~5개, 문장 100자 이하, 태그 최대 3개. 전체 카드 중 한 곳 이상에 분위기 입력이 필요합니다. 카드 입력으로 멤버십이나 저장된 씨드곡이 바뀌지는 않습니다.
- recommendations: mood_text 최대100자 또는 tags 문자열 배열1~3개 중 하나 이상. tags는 DB Tag.name만 허용. user_id는 받지 않음. 모든 멤버1곡 이상·그룹2~6명 검증.
- 추천 조절값: solo·그룹·그룹 local 추천이 모두 최상위에서 받는 0~100 정수이며 기본값 50은 조절하지 않는다는 뜻입니다. 범위를 벗어나면 400입니다.
  - `similarity`: 0은 새로운 발견, 100은 담은 곡과 아주 비슷하게. 담은 곡이 하나도 없으면 무시합니다.
  - `situation`: 0은 상황의 분위기에 맞는 인기곡, 100은 제목부터 상황과 이어지는 곡. AI 추천에는 가장 가까운 단계(0·25·50·75·100)의 지시문으로 들어가고, 수치 추천(그룹 추천과 AI 실패 시)에서는 인기곡 가산점만 바꿉니다.
- fallback=true는 AI 대신 기본 설명이 하나라도 쓰였다는 뜻. GMS 키가 없어도 200/201로 동작.
- playlist PATCH: title, is_public. owner/group/기여자를 임의로 변경하지 못하도록 구현.
- 댓글 작성과 수정 시 `content`는 비어 있지 않은 1,000자 이하의 문자열입니다. 응답의 `can_edit`은 현재 로그인 사용자가 댓글 작성자일 때만 참입니다. 비로그인 수정·삭제는 401, 다른 사람의 댓글 수정·삭제는 403, 조회할 수 없는 플레이리스트나 그 플레이리스트에 속하지 않는 댓글은 404입니다.
- list ordering: `-created_at` 또는 `-likes`, 페이지당 10개. 기본은 최신순.

## 응답 DTO

Track은 `{id,title,artist,album,genre,cover_url,genius_url,preview_url,audio_url,youtube_id,tags,energy,valence,tempo,source,license}`.
artist는 **이름 문자열**, tags는 이름 배열. URL/영상ID는 미확보 시 빈 문자열, 수치는 null 허용.
preview_url은 iTunes 미리듣기, audio_url은 Jamendo 전체 듣기, genius_url은 Genius 곡 정보 페이지 주소입니다. source는 `kaggle`·`jamendo`·`genius`(사용자가 추가, 분위기 수치는 AI 추정) 또는 빈 문자열(데모), license는 Jamendo 라이선스 주소. 화면에 출처를 표시합니다.
추천 tracks는 `[{track:Track,reason:string,contributors:user_id[]}]`, member_ratio는 `[{user_id,nickname,ratio}]` (ratio 합계1).
2명 이상을 입력한 `/recommendations/solo/`의 각 곡에는 표시용 `taste_names: string[]`가 포함되고 `member_ratio`는 빈 배열입니다. `contributors`에는 로그인한 사용자의 씨드곡 취향이 반영된 경우에만 회원 ID가 들어갑니다. 입력할 곡이 없는 참가자는 함께 입력한 분위기를 기준으로 추천에 반영합니다. 친구 이름은 추천 응답에만 표시되며 저장하거나 AI로 전송하지 않습니다.
Group.members는 `[{user_id,nickname,tracks:Track[]}]`. 씨드 저장 응답의 member는 그룹 멤버십 ID입니다.
플레이리스트 상세의 반영 비율은 기여자가 기록된 곡을 기준으로 계산합니다. 한 곡의 기여자가 여러 명이면 같은 비중으로 나눕니다. 댓글의 user는 표시 이름입니다.
공통 예시는 [examples.json](../contracts/examples.json).

## 오류와 권한

400 필드 오류/비밀번호 불일치/준비 미완료,401 인증 없음·유효하지 않은 토큰,403 비멤버·타인 수정,404 없음·비공개,409 정원 초과,405 method 불일치,429 익명 제한.
DRF 기본 형식: `{"detail":"…"}` 또는 `{"필드":["…"]}`. 프론트의 errorMessage가 두 형태를 처리합니다.
501: `{"detail":"F07 구현 예정","code":"NOT_IMPLEMENTED","feature":"F07","owner":"정진혁"}`.
비공개 목록은 소유자와 같은 그룹의 멤버만 볼 수 있고, 수정은 소유자만 할 수 있습니다 (`community/selectors.py`).

## 보안·외부 연동

GMS_API_KEY/GENIUS_ACCESS_TOKEN/JAMENDO_CLIENT_ID/YOUTUBE_API_KEY/DJANGO_SECRET_KEY는 backend/.env만 사용.
VITE_API_BASE_URL은 공개 주소만 포함. 기본값 /api/v1로 개발 proxy 사용.
프론트는 토큰을 탭의 `sessionStorage`에 저장합니다. 새로고침 시 라우터 검사 전에 복원하고 내 정보를 다시 조회합니다. 로그아웃하거나 현재 토큰이 401을 받으면 저장된 토큰을 지우며, 연결 실패 같은 다른 오류에는 유지합니다. 배포 시에는 HTTPS를 사용합니다.
추천은 입력 문장과 곡 정보를 GMS로 보냅니다(닉네임·회원 번호 같은 회원 정보는 보내지 않음). AI 응답은 허용 태그·추천된 곡 ID·길이를 검사하고, 같은 입력은 AILog에서 다시 씁니다. 실패하면 기본 설명으로 대신하며 자동 재시도는 하지 않습니다.
