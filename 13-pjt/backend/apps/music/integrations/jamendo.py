"""Jamendo API v3: 전체 듣기가 되는 곡과 라이선스. backend/.env의 JAMENDO_CLIENT_ID 필요."""
from django.conf import settings
from django.utils.dateparse import parse_date

from .client import IntegrationError, get_json

URL = 'https://api.jamendo.com/v3.0/tracks/'
MAX_LIMIT = 200


def _date(value):
    try:
        return parse_date(value or '')
    except ValueError:  # 예: 0000-00-00
        return None


def fetch_tracks(*, tags='', search='', limit=50, offset=0):
    if not settings.JAMENDO_CLIENT_ID:
        raise IntegrationError('backend/.env에 JAMENDO_CLIENT_ID를 넣어 주세요.')
    params = {'client_id': settings.JAMENDO_CLIENT_ID, 'format': 'json', 'limit': min(limit, MAX_LIMIT),
              'offset': offset, 'include': 'musicinfo', 'order': 'popularity_total'}
    if tags:
        params['fuzzytags'] = tags
    if search:
        params['search'] = search
    data = get_json(URL, params, name='Jamendo')
    # Jamendo는 키 오류도 HTTP 200으로 응답하므로 본문의 status를 확인.
    headers = data.get('headers', {})
    if headers.get('status') != 'success':
        raise IntegrationError(f"Jamendo 오류 {headers.get('code')}: {headers.get('error_message', '')}")
    tracks = []
    for item in data.get('results', []):
        genres = item.get('musicinfo', {}).get('tags', {}).get('genres', [])
        tracks.append({
            'external_id': str(item['id']), 'title': item['name'], 'artist': item['artist_name'],
            'album': item.get('album_name') or '', 'genre': genres[0] if genres else '',
            'release_date': _date(item.get('releasedate')),
            'cover_url': item.get('image') or item.get('album_image') or '',
            'audio_url': item.get('audio') or '', 'license': item.get('license_ccurl') or '',
        })
    return tracks
