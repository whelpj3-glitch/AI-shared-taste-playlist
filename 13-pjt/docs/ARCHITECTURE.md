# 모델과 인터페이스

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

모델의 기준은 각 app/models.py입니다. User는 최초 migration 전에 커스텀 모델로 등록했습니다.


Playlist·PlaylistTrack·Comment는 community(양우진), AILog는 recommendations(정진혁) 소유입니다.
Track의 수치·URL·source·external_id는 미확보 상태를 허용합니다. 멤버 중복, 씨드 중복, 목록 순서·곡 중복, 같은 출처의 곡 중복(source+external_id)은 DB 제약이 있습니다.
그룹 정원6명·씨드1~5개는 API/service가 transaction으로 보장해야 하며 현재 저장 로직은 TODO입니다.

## 그룹 읽기 계약 (양우진 → 정진혁)

`groups.selectors.recommendation_context(group_id, user)`:

```json
{"group_id":1,"members":[{"user_id":1,"nickname":"A","favorite_genres":["R&B"],"track_ids":[1,2,3]}]}
```

실제 성공 호출에는 멤버 2~6명, 각 씨드 1개 이상이 필요합니다. 비멤버403, 그룹 없음404, 준비 미완료400.
API는 다른 사용자의 user_id/취향을 임의로 입력받지 않습니다. 그룹 참여한 사용자만 이 경계를 통과합니다.

## 추천 저장 계약 (정진혁 → 양우진)

`community.services.save_recommendation(owner, group_id, title, mood_text, tag_ids, entries)`는 keyword-only 인자를 받습니다.
entries는 `[{track_id, reason, contributors:[user_id]}]`. 전달 순서대로 order 1부터 저장하며 transaction으로 묶입니다.
호출자가 준비된 그룹, 허용 태그·곡·기여자, 최대 20곡을 검증한 뒤 호출합니다. 프론트는 이 내부 함수를 직접 부르지 않습니다.

## 컴포넌트 계약

| 컴포넌트 | 입력 | 출력 | 소유 |
| --- | --- | --- | --- |
| TrackSearch | 없음 | `select(track)` 이벤트 | 정진혁 |
| TrackCard | track, selectable | `select(track)` 이벤트 | 정진혁 |
| RecommendPanel | groupId, ready | `generated(result)` 이벤트 | 정진혁 |
| GroupRoomView | 라우트 id | 그룹/씨드 관리, 내부 패널 연결 | 양우진 |

추천 패널은 groups store를 수정하지 않습니다. 부모는 recommend store 내부를 변경하지 않습니다.
공통 DTO는 API.md와 contracts/examples.json에 고정합니다.
