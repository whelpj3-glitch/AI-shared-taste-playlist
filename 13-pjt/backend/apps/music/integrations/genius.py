"""Genius 개발자 API에서 제목과 아티스트가 일치하는 곡의 메타데이터를 조회합니다."""
import re
import unicodedata
from hashlib import sha256
from urllib.parse import urlsplit

from django.conf import settings
from django.core.cache import cache
from django.core.exceptions import ValidationError
from django.core.validators import URLValidator
from django.utils.dateparse import parse_date

from .client import IntegrationError, get_json
from .itunes import BRACKETS, names, same_artist as itunes_same_artist


SEARCH_URL = 'https://api.genius.com/search'
SONG_URL = 'https://api.genius.com/songs/'
# 번역·로마자 표기 페이지: 가수가 'Genius English Translations', 제목이 'IU - 밤편지 (Romanized)' 꼴
TRANSLATOR = re.compile(r'\bgenius\b', re.I)
FEATURING = re.compile(r'\s*[(\[]?\b(?:feat|ft|featuring)\b.*', re.I)
validate_https_url = URLValidator(schemes=['https'])


def trusted_url(value, hosts):
    if not isinstance(value, str) or len(value) > 500:
        return ''
    try:
        validate_https_url(value)
        url = urlsplit(value)
        if url.hostname in hosts and not url.username and not url.password and url.port in (None, 443):
            return value
    except (ValidationError, ValueError):
        pass
    return ''


def clean_text(value):
    """Genius 제목에 섞인 특수 공백과 보이지 않는 글자를 정리."""
    return ' '.join(''.join(c for c in value if unicodedata.category(c) != 'Cf').split())


def request_genius(url, params, *, timeout):
    token = settings.GENIUS_ACCESS_TOKEN
    if not token:
        raise IntegrationError('backend/.env에 GENIUS_ACCESS_TOKEN을 설정하세요.')
    data = get_json(url, params, name='Genius', timeout=timeout, authorization=f'Bearer {token}')
    response = data.get('response') if isinstance(data, dict) else None
    return response if isinstance(response, dict) else {}


def search_hits(query, *, timeout=10, **params):
    hits = request_genius(SEARCH_URL, {'q': query, **params}, timeout=timeout).get('hits')
    if not isinstance(hits, list):
        raise IntegrationError('Genius 검색 응답에 곡 목록이 없습니다.')

    for hit in hits:
        if not isinstance(hit, dict) or hit.get('type') != 'song':
            continue
        song = hit.get('result')
        if not isinstance(song, dict) or not isinstance(song.get('title'), str):
            continue
        primary_artist = song.get('primary_artist')
        found_artist = primary_artist.get('name') if isinstance(primary_artist, dict) else None
        if not isinstance(found_artist, str):
            continue
        genius_url = trusted_url(song.get('url'), {'genius.com', 'www.genius.com'})
        if genius_url:
            yield {
                'genius_id': song.get('id'),
                'title': clean_text(song['title']),
                'artist': clean_text(found_artist),
                'genius_url': genius_url,
                'cover_url': trusted_url(song.get('song_art_image_url'), {'images.genius.com'}),
            }


def search_tracks(query):
    """화면에 보여 줄 곡 최대 10개. 번역 페이지를 빼고도 남도록 넉넉히 받음."""
    key = 'genius:search:v2:' + sha256(query.casefold().encode()).hexdigest()
    results = cache.get(key)
    if results is None:
        hits = {song['genius_url']: song for song in search_hits(query, timeout=4, per_page=20)
                if isinstance(song['genius_id'], int)
                and not (TRANSLATOR.search(song['artist']) and ' - ' in song['title'])}
        results = list(hits.values())[:10]
        cache.set(key, results, timeout=600)
    return results


def get_song(genius_id):
    """곡 하나의 정보. 화면이 보낸 제목을 믿지 않고 담을 때 다시 조회합니다."""
    song = request_genius(f'{SONG_URL}{int(genius_id)}', {'text_format': 'plain'}, timeout=6).get('song')
    artist = song.get('primary_artist') if isinstance(song, dict) else None
    url = trusted_url(song.get('url'), {'genius.com', 'www.genius.com'}) if isinstance(song, dict) else ''
    if not url or not isinstance(artist, dict) or not song.get('title') or not artist.get('name'):
        raise IntegrationError('Genius 곡 정보를 읽을 수 없습니다.')
    return {
        'title': clean_text(song['title'])[:200], 'artist': clean_text(artist['name'])[:200],
        'album': clean_text((song.get('album') or {}).get('name') or '')[:200],
        'language': song.get('language') or '', 'release_date': parse_date(song.get('release_date') or ''),
        'genius_url': url, 'cover_url': trusted_url(song.get('song_art_image_url'), {'images.genius.com'}),
    }


def find_track(title, artist):
    # Genius는 대표 가수만 적으므로 'Daniel Caesar feat. H.E.R.'에서 함께 부른 가수를 뺌
    artist = FEATURING.sub('', artist).strip() or artist
    expected_titles = names(title, bilingual=True)
    expected_artists = names(artist, bilingual=True)
    # '싸이 (PSY) 챔피언 (Champion)'처럼 두 언어를 다 넣으면 검색이 안 되는 곡이 많아 괄호를 뺀 이름부터 찾음
    full = f'{artist} {title}'
    short = ' '.join(BRACKETS.sub(' ', full).split())
    for query in dict.fromkeys([short or full, full]):
        for song in search_hits(query, per_page=20):
            same_artist = (expected_artists & names(song['artist'], bilingual=True)
                           or itunes_same_artist(artist, song['artist']) or itunes_same_artist(song['artist'], artist))
            if same_artist and expected_titles & names(song['title'], bilingual=True):
                return song
    return None
