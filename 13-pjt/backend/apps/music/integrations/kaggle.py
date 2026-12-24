"""Kaggle Spotify 곡 데이터 정제. 정진혁 소유.

원본(엑셀 .xlsx 또는 .csv)은 저장소에 넣지 않고, import_kaggle 명령으로 DB에 넣은 뒤 fixture로 내보냅니다.
엑셀은 표준 라이브러리로 읽어 추가 설치가 필요 없습니다.
"""
import csv
import io
import re
import unicodedata
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

from apps.music.genres import SURVEY_GENRES

DEFAULT_MIN_POPULARITY = 20
# 수치가 비슷해도 추천하면 안 되는 음원(개그·동요·수면용 소리)
DEFAULT_EXCLUDE_GENRES = ['comedy', 'kids', 'children', 'sleep']
# 노래방 반주·흉내 커버·8비트·자장가 버전 등 원곡이 아닌 음원
NOT_ORIGINAL = re.compile(
    r'karaoke|backing track|originally performed|in the style of|made famous by|8[\s-]?bit|lullaby|music box|반주', re.I)
# 같은 녹음의 다른 표기. 'Song - Remastered 2011', 'Song (Radio Edit)'는 'Song'과 한 곡으로 봄.
SAME_RECORDING = re.compile(
    r'\s*(?:-\s*|\(|\[)\s*(?:\d{4}\s+)?(?:remaster(?:ed)?(?:\s+\d{4})?(?:\s+version)?|single version|album version'
    r'|radio edit|mono|stereo|original mix)\s*[)\]]?\s*$', re.I)
# 원본이 k-pop으로 잘못 분류한 곡의 장르 교정. k-pop 대표 가수 121명을 직접 확인해 정함 (2026-12).
_INDIAN_ARTISTS = [
    'Yuvan Shankar Raja', 'Alka Yagnik', 'Jubin Nautiyal', 'Anuradha Paudwal', 'Ilaiyaraaja', 'Vijay Antony',
    'Vidyasagar', 'Dhanush', 'Jagjit Singh', 'Raghu Dixit', 'All Ok', 'T. M. Soundararajan', 'Kamal Haasan',
    'Charan Raj', 'Prem', 'Madhusree', 'Sangeetha Rajeev', 'Adhvik', 'Siddhi Ture', 'Shachina Heggar', 'Bharan',
]
KPOP_GENRE_FIXES = {**{name: 'indian' for name in _INDIAN_ARTISTS}, 'Jack Harlow': 'hip-hop', 'Izzamuzzic': 'electronic'}
NUMBER_FIELDS = ['energy', 'valence', 'tempo', 'danceability', 'acousticness', 'instrumentalness', 'speechiness', 'loudness']
_NS = '{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'


def read_rows(path):
    """엑셀(.xlsx) 첫 시트 또는 CSV를 {컬럼명: 문자열} dict로 하나씩 반환."""
    path = Path(path)
    if path.suffix.lower() == '.csv':
        with path.open(encoding='utf-8-sig', newline='') as file:
            yield from csv.DictReader(file)
        return
    with zipfile.ZipFile(path) as book:
        shared = []
        if 'xl/sharedStrings.xml' in book.namelist():
            for item in ET.fromstring(book.read('xl/sharedStrings.xml')).iter(_NS + 'si'):
                shared.append(''.join(t.text or '' for t in item.iter(_NS + 't')))
        header = None
        with book.open('xl/worksheets/sheet1.xml') as sheet:
            for _, row in ET.iterparse(sheet):
                if row.tag != _NS + 'row':
                    continue
                values = {}
                for cell in row.iter(_NS + 'c'):
                    kind, value = cell.get('t'), cell.find(_NS + 'v')
                    if kind == 'inlineStr':
                        text = ''.join(t.text or '' for t in cell.iter(_NS + 't'))
                    elif value is None:
                        continue
                    else:
                        text = shared[int(value.text)] if kind == 's' else value.text
                    values[_column(cell.get('r'))] = text
                row.clear()
                cells = [values.get(i, '') for i in range(max(values, default=-1) + 1)]
                if header is None:
                    header = cells
                elif any(cells):
                    yield dict(zip(header, cells + [''] * (len(header) - len(cells))))


def _column(ref):
    number = 0
    for char in re.match(r'[A-Z]+', ref).group():
        number = number * 26 + ord(char) - 64
    return number - 1


def _number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def fixed_genre(row):
    genre = row.get('track_genre') or ''
    if genre != 'k-pop':
        return genre
    return KPOP_GENRE_FIXES.get((row.get('artists') or '').split(';')[0].strip(), genre)


def version_key(title, artist):
    """버전만 다른 같은 곡을 하나로 묶는 기준 (곡명+대표 가수, 대소문자·기호 무시)."""
    base = SAME_RECORDING.sub('', title)
    return tuple(re.sub(r'[\W_]+', '', unicodedata.normalize('NFKC', text).casefold()) for text in (base or title, artist))


def build_tracks(rows, *, min_popularity=DEFAULT_MIN_POPULARITY, exclude_genres=DEFAULT_EXCLUDE_GENRES,
                 preferred_genres=SURVEY_GENRES):
    """원본 줄 → Track 필드 dict 목록과 단계별 곡 수.

    1) 같은 곡 ID가 여러 장르에 있으면 설문 장르 줄을 우선해 한 번만
    2) 인기도·장르·원곡 아닌 음원 제외
    3) 곡명+가수가 같은 다른 버전은 인기도가 가장 높은 것 하나만
    """
    exclude, preferred = set(exclude_genres), set(preferred_genres)
    by_id, total = {}, 0
    for row in rows:
        total += 1
        row = {**row, 'track_genre': fixed_genre(row)}
        track_id = (row.get('track_id') or '').strip()
        if not track_id or not (row.get('track_name') or '').strip() or not (row.get('artists') or '').strip():
            continue
        current = by_id.get(track_id)
        if current is None or (row.get('track_genre') in preferred and current.get('track_genre') not in preferred):
            by_id[track_id] = row
    stats = {'원본 줄': total, '곡 ID 중복 제거': len(by_id)}

    kept = []
    for track_id, row in by_id.items():
        popularity = _number(row.get('popularity'))
        if popularity is None or popularity < min_popularity or row.get('track_genre') in exclude:
            continue
        title = row['track_name'].strip()
        if NOT_ORIGINAL.search(title) or NOT_ORIGINAL.search(row.get('album_name') or ''):
            continue
        track = {
            'external_id': track_id[:64], 'title': title[:200],
            # 함께 부른 가수도 검색되도록 전원 표기 (예: 'The Chainsmokers, Coldplay')
            'artist': ', '.join(a.strip() for a in row['artists'].split(';') if a.strip())[:200],
            'album': (row.get('album_name') or '').strip()[:200], 'genre': (row.get('track_genre') or '')[:50],
            'popularity': int(popularity),
            **{field: _number(row.get(field)) for field in NUMBER_FIELDS},
        }
        if not track['tempo']:  # 0은 측정 실패
            track['tempo'] = None
        kept.append(track)
    stats['인기도·장르·원곡 필터 후'] = len(kept)

    versions = {}
    for track in kept:
        key = version_key(track['title'], track['artist'].split(', ')[0])
        if key not in versions or track['popularity'] > versions[key]['popularity']:
            versions[key] = track
    tracks = sorted(versions.values(), key=lambda t: (-t['popularity'], t['artist'], t['title']))
    stats['버전 중복 제거 (최종)'] = len(tracks)
    return tracks, stats
