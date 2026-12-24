"""iTunes Search API: 커버·미리듣기 보강. 키 없음, 분당 약 20회 제한."""
import re
import unicodedata

from .client import get_json
from .kaggle import SAME_RECORDING as SUFFIX_SAME_RECORDING

URL = 'https://itunes.apple.com/search'


BRACKETS = re.compile(r'\(([^)]*)\)|\[([^\]]*)\]')
# 같은 녹음으로 볼 수 있는 표기. Live·Remix 등은 다른 버전이므로 포함하지 않음.
SAME_RECORDING = re.compile(r'^\s*(feat|ft|with|prod|remaster|\d{4}\s+remaster)\b', re.I)
OTHER_VERSION = re.compile(r'\b(live|remix|cover|acoustic|instrumental|inst|demo|karaoke|ver|version|edit|mix)\b|라이브|리믹스|버전', re.I)


def normalize(text):
    """대소문자·공백·기호를 무시하고 비교."""
    return re.sub(r'[\W_]+', '', unicodedata.normalize('NFKC', text).casefold())


def names(text, *, bilingual=False):
    """비교할 표기 모음. bilingual이면 '밤편지 (Through the Night)'처럼 괄호 안팎을 각각 이름으로 인정."""
    # Spotify식 'Song - Remastered 2011'은 'Song'과 같은 녹음으로 봄. 'Song - Live'는 다른 버전이라 그대로.
    forms = {text, SUFFIX_SAME_RECORDING.sub('', text)}
    parts = [a or b for a, b in BRACKETS.findall(text)]
    if parts and all(SAME_RECORDING.search(part) for part in parts):
        forms.add(BRACKETS.sub('', text))
    elif bilingual and parts and not any(OTHER_VERSION.search(part) for part in parts):
        forms.add(BRACKETS.sub('', text))
        forms.update(part for part in parts if not SAME_RECORDING.search(part))
    return {normalize(form) for form in forms} - {''}


def same_artist(ours, found):
    """전체 이름이 같거나, 우리 쪽 대표 가수가 iTunes 표기에 있으면 같은 가수로 봄 (함께 부른 사람 표기가 서로 달라서)."""
    if normalize(found) in names(ours, bilingual=True):
        return True
    return normalize(ours.split(', ')[0]) in {normalize(name) for name in re.split(r'\s*(?:,|&)\s*', found)} - {''}


def find_track(title, artist, *, country='US'):
    """제목과 아티스트가 모두 맞는 첫 결과만 반환. 없으면 None (다른 곡을 잘못 연결하지 않음)."""
    data = get_json(URL, {'term': f'{artist} {title}', 'media': 'music', 'entity': 'song',
                          'country': country, 'limit': 10}, name='iTunes')
    want_titles = names(title, bilingual=True)
    for item in data.get('results', []):
        if same_artist(artist, item.get('artistName', '')) and names(item.get('trackName', '')) & want_titles:
            return {
                'cover_url': item.get('artworkUrl100', '').replace('100x100bb', '600x600bb'),
                'preview_url': item.get('previewUrl', ''),
                'album': item.get('collectionName', ''),
                'genre': item.get('primaryGenreName', ''),
            }
    return None
