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
| 심화 AI | mood/reason 프롬프트와 AILog | 실제 GMS 연결 전 |

## 기능 추적

| 번호 | 담당 | 작업 자리 | 상태 |
| --- | --- | --- | --- |
| F01 회원 | 양우진 | accounts, AuthForm, accounts store | 가입·로그인·로그아웃 동작 |
| F02 설문 | 양우진 | User.favorite_genres, MeView, MyPageView | 1~3개 저장 동작 |
| F03 곡 검색 | 정진혁 | music, TrackSearch·TrackCard | q 필수, 20개 페이지네이션 동작 |
| F04 그룹 | 양우진 | groups/views, HomeView·GroupRoomView | 생성·참여·상세 501 TODO |
| F05 씨드 3~5곡 | 양우진 | SeedTrack, SeedSerializer, GroupRoomView | 입력/멤버십 경계, 저장 501 TODO |
| F06 분위기 | 정진혁 | RecommendationInputSerializer, RecommendPanel, prompts | 100자/태그 최대3 검증, 해석 TODO |
| F07 추천20곡 | 정진혁 | recommendations/services | 멤버 준비 조건 검증, 알고리즘·저장 501 TODO |
| F08 이유·기여자 | 정진혁 | PlaylistTrack.reason/contributors, prompts | 필드·응답 계약, 생성 TODO |
| F09 미리듣기 | 정진혁 | TrackCard, preview_url/youtube_id | URL 있으면 재생, 외부 조회 TODO |
| F10 공유 | 양우진 | community, PlaylistList·Detail | 공개/소유자 접근 경계, 응답·공개 501 TODO |
| F11 댓글·좋아요 | 양우진 | Comment, Playlist.like_users, community components | 인증 경계, 저장/토글 501 TODO |
| F12 피드백 | 정진혁 | 추후 기능 | Could, 모델·API 미등록 |
| F13 마이페이지 | 양우진 | MyPageView | 내 장르 동작, 내 그룹·목록 탭 TODO |

## 다음 작업 순서

1. 둘이 skeleton 기준 커밋 공유 → migrate / loaddata demo / 회원가입·검색 동일 결과 확인.
2. 정진혁: Track·Artist·Tag 확정, 실제 곡 500개 이상(목표 2,000곡) 수집·정제·fixture → 먼저 병합. 데모 20곡은 과제 데이터로 집계하지 않음.
3. 병렬: 정진혁 F03/F09 곡 검색·미리듣기 / 양우진 F02/F13 회원·설문·마이페이지.
4. 병렬: 양우진 F04/F05 그룹·씨드 / 정진혁 F06~F08 추천 API·GMS·내부 패널. 그룹 화면은 Panel 자리 등록 완료.
5. 양우진 F10/F11 공유·댓글·좋아요. 저장 경계는 community service로 고정.
6. 통합·성능 검증·버그 수정 → README·발표 준비. 원문 D1~D14는 시작일 미정 상대 일정이며 실제 날짜로 임의 확정하지 않음.

## 실제 AI·데이터 구현 시

- 데이터셋+API 혼합: 원문 후보는 멜론/Kaggle, 커버·미리듣기 iTunes, 태그 Last.fm, 영상 YouTube. 실제 라이선스/호출 제한/매칭 건수는 아직 검증하지 않았습니다.
- AI는 문장→허용 태그·수치 범위, 곡별 이유만 생성. 선곡은 알고리즘이 담당.
- 후보 최대300, 멤버별 콘텐츠/공동 등장, 평균−0.5×표준편차, 분위기/취향/공동 등장/좋아요 가중치 .4/.4/.1/.1, 최종20곡을 원문 초안대로 TODO에 반영.
- 멤버별 최소3곡·비율 계산은 평가 데이터로 확인해야 합니다. 지금은 그 품질·10초 성능을 보장하지 않습니다.
- AI 실패 시 태그 기반 기본 추천과 fallback=true. 없는 곡/태그/멤버를 AI 응답에서 허용하지 않음.
- GMS 모델명·주소는 실제 사용 가능 여부 확인 후 환경 변수로 주입. 키 없이 외부 호출하지 않음.
- AILog 입력은 개인정보 최소화, 캐시에는 모델/프롬프트 버전과 허용 태그를 포함. 보존 기간·캐시 유효기간은 구현 시 합의.
