"""Look up music videos that can be requested in the YouTube player."""
import json
import re
from html import unescape
from unicodedata import normalize
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.conf import settings

from ..aliases import ARTISTS, TITLES
from .client import IntegrationError


VIDEO_ID = re.compile(r'[A-Za-z0-9_-]{11}')
QUOTA_ERRORS = {'quotaExceeded', 'dailyLimitExceeded', 'dailyLimitExceededUnreg'}
RATE_LIMIT_ERRORS = {'rateLimitExceeded', 'userRateLimitExceeded'}
MUSIC_VIDEO = re.compile(r'\b(?:official(?: hd| 4k| remastered)? video|music video|mv|m v|뮤직\s*비디오)\b')
LIVE_PERFORMANCE = re.compile(r'\b(?:live|concert|sketchbook|run to you|music core|music bank|inkigayo|라이브|세로라이브|공연|실황|직캠|음악중심|뮤직뱅크|열린 음악회)\b')
HANGUL = re.compile(r'[가-힣]')
OFFICIAL_MUSIC_PUBLISHERS = {
    'UCweOkPb1wVVH0Q0Tlj4a5Pw',  # 1theK (원더케이)
}


class YouTubeQuotaExceeded(IntegrationError):
    pass


class YouTubeRateLimited(IntegrationError):
    def __init__(self, retry_after):
        super().__init__('YouTube 요청이 일시적으로 제한되었습니다.')
        seconds = 60
        if retry_after.isascii() and retry_after.isdecimal() and len(retry_after) < 8:
            seconds = int(retry_after)
        self.retry_after = min(300, max(1, seconds))


def words(value):
    return ' '.join(re.findall(r'[^\W_]+', normalize('NFKC', unescape(value)).casefold()))


def get_items(resource, params, *, timeout=6):
    request = Request(f'https://www.googleapis.com/youtube/v3/{resource}?{urlencode(params)}')
    request.add_unredirected_header('X-Goog-Api-Key', settings.YOUTUBE_API_KEY.strip())
    try:
        with urlopen(request, timeout=timeout) as response:
            return json.load(response)['items']
    except HTTPError as error:
        try:
            body = json.load(error).get('error', {})
            # 검색의 하루 한도(100회)는 reason이 rateLimitExceeded라서 한도 이름으로 구분
            daily = any('PerDay' in item.get('metadata', {}).get('quota_limit', '') for item in body.get('details', []))
            reasons = {item.get('reason') for item in body.get('errors', [])}
            if daily:
                raise YouTubeQuotaExceeded('YouTube API 할당량을 사용했습니다.') from None
        except (ValueError, AttributeError, TypeError):
            reasons = set()
        if reasons & QUOTA_ERRORS:
            raise YouTubeQuotaExceeded('YouTube API 할당량을 사용했습니다.') from None
        if error.code == 429 or reasons & RATE_LIMIT_ERRORS:
            retry_after = error.headers.get('Retry-After', '') if error.headers else ''
            raise YouTubeRateLimited(retry_after) from None
        raise IntegrationError('YouTube 검색에 실패했습니다.') from None
    except (OSError, ValueError, KeyError, TypeError):
        raise IntegrationError('YouTube 검색에 실패했습니다.') from None


def search(query, *, max_results, timeout=6):
    return get_items('search', {
        'part': 'snippet', 'q': query, 'type': 'video', 'maxResults': max_results,
        'videoCategoryId': '10', 'videoEmbeddable': 'true', 'videoSyndicated': 'true',
    }, timeout=timeout)


def video_details(video_ids):
    if not video_ids:
        return {}
    rows = get_items('videos', {
        'part': 'status,statistics',
        'id': ','.join(video_ids),
        'fields': 'items(id,status(embeddable),statistics(viewCount))',
    }, timeout=4)
    return {row['id']: row for row in rows}


def is_artist_channel(channel, artist_words):
    artist = artist_words.replace(' ', '')
    return channel.replace(' ', '') in {
        artist, f'{artist}vevo', f'{artist}official', f'official{artist}', f'{artist}music',
    }


def candidate_priority(name, title_words, artist_channel, topic_channel, publisher):
    description = name.replace(title_words, '', 1)
    if LIVE_PERFORMANCE.search(description):
        return 1
    if (artist_channel or publisher) and MUSIC_VIDEO.search(description):
        return 4 if artist_channel else 3
    if artist_channel or topic_channel:
        return 2
    return 0


def track_names(title, primary_artist):
    base_title = re.split(r'\s*\((?:feat\.|ft\.|radio edit|remaster)', title, maxsplit=1, flags=re.I)[0]
    artist_words = words(primary_artist)
    native_artist = max((alias for alias, name in ARTISTS.items() if words(name) == artist_words),
                        key=len, default=primary_artist)
    title_names = {words(base_title)}
    bilingual = re.fullmatch(r'(.+?)\s*\(([^()]+)\)', base_title)
    if bilingual:
        first, second = (words(part) for part in bilingual.groups())
        if bool(HANGUL.search(first)) != bool(HANGUL.search(second)) and not LIVE_PERFORMANCE.search(second):
            title_names.update({first, second})
    title_names.update(
        korean for korean, (known_title, artist) in TITLES.items()
        if words(artist) == artist_words and words(known_title) in title_names
    )
    return base_title, native_artist, sorted(filter(None, title_names), key=lambda name: (-len(name), name))


def contains_name(text, name):
    if HANGUL.search(name) and all(character.isspace() or HANGUL.fullmatch(character) for character in name):
        return name.replace(' ', '') in text.replace(' ', '')
    return f' {name} ' in f' {text} '


def matching_candidates(results, title_names, artist_names, exclude):
    matches = {}
    for result in results:
        video_id = result.get('id', {}).get('videoId', '')
        snippet = result.get('snippet', {})
        name, channel = words(snippet.get('title', '')), words(snippet.get('channelTitle', ''))
        title_words = next((title for title in title_names if contains_name(name, title)), '')
        if video_id in exclude or not VIDEO_ID.fullmatch(video_id) or not title_words:
            continue
        artist_channel = any(is_artist_channel(channel, artist) for artist in artist_names)
        topic_channel = any(channel == f'{artist} topic' for artist in artist_names)
        if not (artist_channel or topic_channel or any(contains_name(name, artist) for artist in artist_names)):
            continue
        if any(f' {variant} ' in f' {name} ' and f' {variant} ' not in f' {title_words} '
               for variant in ('cover', 'karaoke', 'reaction', 'tutorial')):
            continue
        publisher = snippet.get('channelId') in OFFICIAL_MUSIC_PUBLISHERS
        matches[video_id] = candidate_priority(name, title_words, artist_channel, topic_channel, publisher)
    return matches


def find_video_ids(title, artist, *, expanded=False, exclude=()):
    primary_artist = artist.split(', ', 1)[0]
    base_title, native_artist, title_names = track_names(title, primary_artist)
    artist_names = {words(primary_artist), words(native_artist)} - {''}
    if not title_names or not artist_names:
        return []

    results = search(f'{base_title} {primary_artist}', max_results=40 if expanded else 20)
    matches = matching_candidates(results, title_names, artist_names, exclude)
    if not expanded and max(matches.values(), default=0) < 3:
        native_title = next((name for name in reversed(title_names) if HANGUL.search(name)), base_title)
        try:
            music_videos = search(f'{native_artist} {native_title} official music video', max_results=10, timeout=3)
        except IntegrationError:
            if not matches:
                raise
        else:
            matches.update(matching_candidates(music_videos, title_names, artist_names, exclude))

    details = video_details(matches)
    ranked = []
    for video_id, priority in matches.items():
        detail = details.get(video_id, {})
        if not detail.get('status', {}).get('embeddable'):
            continue
        # Use the provider's view count to order concert videos, not to override the source order.
        views = int(detail.get('statistics', {}).get('viewCount') or 0) if priority == 1 else 0
        ranked.append((priority, views, video_id))
    ranked.sort(key=lambda entry: entry[:2], reverse=True)
    return [video_id for _, _, video_id in ranked[:5 if expanded else 3]]
