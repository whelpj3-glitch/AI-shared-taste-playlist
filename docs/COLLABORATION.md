# 파일 소유권과 협업 규칙

기준은 Notion STEP 7의 구체적인 파일 소유표입니다. STEP 2 이후는 원문에서도 검수 필요 초안입니다.

| 담당 | 전담 경로 |
| --- | --- |
| 정진혁 | `backend/apps/music/**`, `backend/apps/recommendations/**`, `frontend/src/components/music/**`, `frontend/src/components/recommend/**`, `frontend/src/stores/music.js`, `frontend/src/stores/recommend.js` |
| 양우진 | `backend/apps/accounts/**`, `backend/apps/groups/**`, `backend/apps/community/**`, `frontend/src/views/**`, `frontend/src/components/accounts/**`, `frontend/src/components/community/**`, `frontend/src/stores/accounts.js`, `frontend/src/stores/groups.js`, `frontend/src/stores/community.js` |
| 공통 | `backend/config/**`, `backend/apps/common.py`, `frontend/src/api/**`, `frontend/src/router/**`, `frontend/src/stores/index.js`, `frontend/src/App.vue`, 전역 CSS, 의존성·lock, `contracts/**`, 문서, 통합 테스트, CI |

## 합의된 방식의 적용

- 기능별 풀스택 개발, 저장소 하나에 backend/frontend 분리, GitHub Flow, Conventional Commits, Notion 일정 관리.
- 데일리 스크럼 09:00~09:15. Webex·오프라인·Mattermost로 공유. 기획 변경은 오프라인 합의.
- 기준 브랜치 master, 기능 브랜치에 F번호 포함. 예 `codex/F03-track-search`, `codex/F04-group-room`. codex/ 접두사는 이 작업 환경 기본이며 팀이 feature/를 사용하면 같은 F번호 규칙을 유지합니다.
- 각자의 별도 clone에서 작업합니다. 같은 작업 폴더를 두 사람이 편집하면 파일이 섞입니다.
- 공통 파일은 기본 골격에서 모두 등록했습니다. 이후 변경은 상대에게 먼저 공유하고 한 명만 수정합니다.
- 다른 담당자의 모델·화면 파일을 직접 고치지 않고 변경을 요청합니다. shared 모델 Track·Artist·Tag는 정진혁만 변경.
- migration은 자기 앱에만 생성. 이미 공유된 migration은 수정·삭제하지 않음. pull 뒤 migrate.
- 데이터 fixture와 데이터 수집 스크립트는 정진혁만 수정. DB·.env는 공유하지 않음.
- 라이브러리 추가 시 package.json/package-lock.json 또는 requirements 두 파일을 한 사람이 함께 갱신.
- 하루 한 번 이상 작게 병합, 브랜치는 2일 이내 권장. 검증 없이 master에 직접 push하지 않음.

## 기능 간 고정 경계

1. GroupRoomView(양우진)는 TrackSearch·RecommendPanel(정진혁)을 import하고 props/events만 연결합니다.
2. `TrackSearch`: `select(track)` 이벤트. 부모가 내 씨드 최대 5개를 관리하고 groups store로 저장.
3. `RecommendPanel`: `groupId`, `ready` props / `generated(result)` 이벤트. 부모의 그룹·멤버 관리는 수정하지 않음.
4. 추천이 그룹 취향을 읽을 때 `groups.selectors.recommendation_context()` 사용. 반환 계약은 ARCHITECTURE 문서에 고정.
5. 추천 결과 저장은 `community.services.save_recommendation()` 사용. Playlist·PlaylistTrack은 양우진 소유.
6. 다른 앱에서 음악 모델은 `'music.Track'`, `'music.Tag'` 문자열 참조. 공개 DTO에 artist는 이름 문자열.
7. API 필드를 바꾸면 docs/API와 contracts 예시, 양쪽 코드, 통합 테스트를 한 MR에서 수정.

## 병합 체크

1. 최신 master를 자기 기능 브랜치에 반영하고 충돌 원인을 함께 확인합니다.
2. backend check / migration drift / test, frontend build를 실행합니다.
3. 담당 폴더 밖 수정, API·DB 변경, 비밀키 포함 여부를 확인합니다.
4. 상대 리뷰 후 MR 병합. 다음 작업은 새 master에서 시작합니다.

소유표는 협업 약속이며 자동 쓰기 제한이 아닙니다. 충돌을 완전히 없애지는 못하지만 같은 파일을 함께 고치는 상황을 줄입니다.
