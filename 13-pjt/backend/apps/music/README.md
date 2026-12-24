# 정진혁 소유: F03/F09 및 데이터

Track·Artist·Tag와 fixture는 이 앱에서만 변경합니다. 실제 곡은 `fixtures/tracks.json.gz`(Kaggle 61,112곡), `demo.json`은 테스트용 가상 20곡입니다.
다른 앱은 `'music.Track'` 문자열 FK와 공개 TrackSerializer 계약만 사용하고, 외부 API를 직접 호출하지 않습니다.

## 분위기 태그

확정 18개는 `moods.py`의 `MOOD_TAGS`. `match_tags(energy, valence, tempo)`로 수치 규칙에 맞는 태그를 고릅니다. DB에는 `migrations/0003_seed_mood_tags.py`가 만듭니다.

## 곡 데이터 받기 (팀원)

```powershell
..\.venv\Scripts\python.exe manage.py migrate
..\.venv\Scripts\python.exe manage.py loaddata tracks
```

1분 정도 걸립니다. 데모 곡(1~20번)은 실제 곡으로 덮어씌워지므로, 데모 곡으로 담아 둔 씨드곡은 다른 곡을 가리키게 됩니다. 깨끗하게 하려면 `db.sqlite3`를 지우고 migrate부터 다시 하세요.

## Kaggle 곡 데이터

- 원본: Kaggle Spotify Tracks 데이터(114,000줄, 장르 114개 × 1,000곡). 원본 파일은 저장소에 넣지 않습니다. 라이선스는 ODbL 1.0(내용은 원저작자)이며, 출처별 이용 조건은 루트 README의 '데이터 이용 조건'에 있습니다.
- 정제 결과 61,112곡, 가수 25,818명. 곡마다 energy·valence·tempo·danceability·acousticness·instrumentalness·speechiness·loudness·popularity 저장.
- 86%의 곡에 수치 규칙 분위기 태그(`moods.py`)가 1개 이상 붙어 있습니다.
- 한계: 장르마다 1,000곡씩 뽑은 데이터라 가수별 곡 수가 고르지 않고(예: Coldplay 2곡), K-pop은 401곡입니다. 원본이 k-pop으로 잘못 분류한 인도 가수 등의 곡 458개는 `kaggle.py`의 `KPOP_GENRE_FIXES`로 장르를 고쳤습니다. 수집 시점 이후의 최신 곡은 없습니다.

| 단계 | 기준 | 남은 곡 |
| --- | --- | --- |
| 원본 | | 114,000줄 |
| 같은 곡 ID 합치기 | 여러 장르에 있으면 설문 장르 줄 우선 | 89,740 |
| 제외 | 인기도 20 미만, comedy·kids·children·sleep 장르, 노래방·8비트·자장가 등 원곡 아닌 음원 | 63,811 |
| 버전 합치기 | 곡명+대표 가수가 같으면(리마스터·싱글 버전 등) 인기도가 가장 높은 것 하나 | **61,112** |

가수는 함께 부른 사람까지 `The Chainsmokers, Coldplay`처럼 저장해 누구 이름으로도 검색됩니다.
데이터의 K-pop 이름은 거의 영어라서 `아이유` 같은 한글 검색어는 `aliases.py`의 이름표로 연결합니다. 가수를 추가하면 여기에도 한글 이름을 적습니다.
설문 장르는 `genres.py`의 18개만 보여 주고, 나머지 장르의 곡도 추천 후보로 남습니다.

### 다시 만들기 (정진혁)

데모 곡이 섞이지 않게 **빈 DB**에서 만듭니다. Windows는 `PYTHONUTF8=1`이 있어야 내보내기가 깨지지 않습니다.

```powershell
$env:PYTHONUTF8 = "1"
Move-Item db.sqlite3 db.backup.sqlite3   # 기존 DB 보관
..\.venv\Scripts\python.exe manage.py migrate
..\.venv\Scripts\python.exe manage.py import_kaggle "C:\경로\dataset.xlsx"          # 약 15초, --dry-run으로 곡 수만 확인 가능
..\.venv\Scripts\python.exe manage.py enrich_itunes --min-popularity 70 --limit 3000  # 선택, 약 3시간
..\.venv\Scripts\python.exe manage.py dumpdata music.artist music.tag music.track -o apps/music/fixtures/tracks.json.gz
```

기준은 `--min-popularity`, `--exclude-genres` 옵션으로 바꿀 수 있습니다. fixture는 손으로 고치지 말고 명령으로 다시 만드세요.

## 데이터 출처

| 출처 | 역할 | 키 (`backend/.env`) | 파일 | 상태 |
| --- | --- | --- | --- | --- |
| Kaggle | 기본 곡 | 없음 | `integrations/kaggle.py` | 동작 (61,112곡) |
| iTunes | 커버·미리듣기 | 없음 | `integrations/itunes.py` | 동작 (인기도 70 이상 2,988곡 중 2,517곡) |
| Genius | 없는 곡 검색·추가, 기존 곡의 정보 페이지와 커버 보강 | `GENIUS_ACCESS_TOKEN` | `integrations/genius.py` | Client Access Token 필요 |
| Jamendo | 전체 듣기·라이선스 | `JAMENDO_CLIENT_ID` | `integrations/jamendo.py` | 구현, 실제 키로 확인 필요 |
| YouTube | 곡의 영상 미리보기 | `YOUTUBE_API_KEY` | `integrations/youtube.py` | 재생 시 조회, 결과 캐시 |

## 명령 (backend 폴더에서)

```powershell
..\.venv\Scripts\python.exe manage.py import_jamendo --tags chill --limit 50
..\.venv\Scripts\python.exe manage.py enrich_itunes --min-popularity 70 --limit 20
..\.venv\Scripts\python.exe manage.py enrich_genius --query "BTS" --limit 10
..\.venv\Scripts\python.exe manage.py sync_track_artwork
```

- `sync_track_artwork`: 기존 곡의 외부 ID로 데이터 파일의 커버와 미리듣기를 찾아 빈 값만 채웁니다. pull한 뒤 미리듣기가 안 나오면 한 번 실행하세요. 저장한 그룹, 플레이리스트, 곡 ID는 그대로 사용할 수 있습니다. `--playlist 5`처럼 지정하면 해당 목록에서 아직 커버가 없는 곡을 iTunes에서 추가 조회합니다.
- `import_jamendo`: 같은 곡은 중복 저장하지 않고 갱신합니다. 분위기 Tag는 자동으로 붙이지 않습니다.
- `enrich_itunes`: 인기 높은 순서로 빈 커버·미리듣기만 채웁니다. 곡당 약 3초(인기도 70 이상 2,988곡이면 약 3시간). 끝에 출력된 `--offset` 값으로 이어서 실행합니다.
- `enrich_genius`: 마이그레이션을 적용하고 `backend/.env`에 `GENIUS_ACCESS_TOKEN`을 추가한 뒤 실행합니다. 곡명과 가수가 일치하면 Genius 곡 정보 링크와 비어 있는 커버를 저장합니다. `--query`는 기존 곡 중 조회할 곡명 또는 가수를 좁힙니다. 생략하면 출처가 있는 기존 곡을 인기순으로 조회합니다. 다음 배치는 같은 검색어와 출력된 `--offset`으로 이어서 실행할 수 있습니다. 음원, 가사, 추천용 특성값은 가져오지 않습니다. `loaddata tracks`를 다시 실행하면 저장한 링크가 지워지므로 그 뒤에 실행합니다.
- iTunes는 한국 스토어(KR)의 음악 검색 결과가 없어 US를 사용합니다. 한국 곡은 영문 제목으로 나오므로 `밤편지`만으로는 연결되지 않습니다. `밤편지 (Through the Night)`, `아이유 (IU)`처럼 영문 표기가 있으면 연결됩니다.

## 검색에서 곡 추가 (`catalog.py`)

우리 곡이 5개보다 적게 나오면 Genius 결과를 함께 보여 주고, `담기`를 누르면 우리 곡으로 저장합니다.

1. Genius에서 곡명·가수·앨범·발매일을 다시 조회 (번역·로마자 페이지는 검색에서 제외)
2. 이미 있는 곡이면 그 곡을 사용
3. iTunes에서 커버·미리듣기·장르를 찾음. 없으면 Genius 커버만 저장. 한국어 노래이거나 이름에 한글이 있으면 장르를 `k-pop`으로 둠
4. GMS가 분위기 수치를 추정. 실패하면 추천에 쓸 수 없으므로 저장하지 않음

- 추가한 곡은 `source='genius'`이고 수치는 측정값이 아닌 **추정값**입니다. 실제 수치를 아는 40곡으로 비교했을 때 평균 오차는 energy 0.11, valence 0.14였고, 모든 항목에서 장르 평균보다 정확했습니다 (2026-12-22).
- `GENIUS_ACCESS_TOKEN`과 GMS 키가 모두 필요하고, 추가한 곡은 그 PC의 DB에만 저장됩니다.
- fixture에 곡을 더 넣으면 번호(pk)가 추가한 곡과 겹쳐 덮어쓸 수 있으니, 그때는 새 DB에서 `loaddata`를 실행하세요.

## 남은 일

iTunes 스토어 링크와 제공 문구 표시, Genius 곡 정보의 AI 활용 허용 여부 확인.
