"""Genius에서 찾은 곡을 우리 곡으로 추가 (F03). 정진혁 소유.

Genius(곡명·가수·발매일) + iTunes(커버·미리듣기·장르) + GMS(분위기 수치 추정)를 합칩니다.
Kaggle 곡의 수치는 측정값이고 여기서 넣는 수치는 AI 추정값이라 source='genius'로 구분합니다.
"""
import logging
import re
from concurrent.futures import ThreadPoolExecutor, wait

from django.db import transaction
from django.db.models import F, Q

from .aliases import ARTISTS
from .integrations import genius, itunes
from .integrations.client import IntegrationError
from .models import Artist, Tag, Track
from .moods import match_tags

logger = logging.getLogger(__name__)
LOOKUP_SECONDS = 5  # 추천 중 Genius·iTunes를 기다리는 최대 시간. 보통 2~4초
# iTunes 장르 → 우리 데이터의 장르 이름. 없는 장르는 비워 둠.
GENRES = {
    'K-Pop': 'k-pop', 'J-Pop': 'j-pop', 'Pop': 'pop', 'Hip-Hop/Rap': 'hip-hop', 'Hip-Hop': 'hip-hop', 'Rap': 'hip-hop',
    'R&B/Soul': 'r-n-b', 'Soul': 'soul', 'Rock': 'rock', 'Alternative': 'alternative', 'Indie Rock': 'indie',
    'Singer/Songwriter': 'singer-songwriter', 'Dance': 'dance', 'Electronic': 'electronic', 'Jazz': 'jazz',
    'Classical': 'classical', 'Country': 'country', 'Metal': 'metal', 'Folk': 'folk', 'Blues': 'blues',
    'Reggae': 'reggae', 'Latin': 'latin', 'Anime': 'anime', 'New Age': 'new-age', 'Musicals': 'show-tunes',
}


class AnalysisUnavailable(Exception):
    """분위기 수치를 추정하지 못함. 수치 없는 곡은 추천에 쓸 수 없어 추가하지 않습니다."""


def artist_forms(name):
    """'IU (아이유)' → ['IU (아이유)', 'IU', '아이유']. 한글 이름만 있으면 별칭표의 영어 이름도."""
    inside = [a or b for a, b in itunes.BRACKETS.findall(name)]
    forms = [name, itunes.BRACKETS.sub('', name), *inside]
    forms = [form.strip() for form in forms if form.strip()]
    return forms + [ARTISTS[key] for form in forms if (key := ''.join(form.split()).casefold()) in ARTISTS]


def find_existing(song):
    """이미 있는 곡이면 새로 만들지 않고 그 곡을 씀."""
    saved = song.get('genius_url') and Track.objects.filter(genius_url=song['genius_url']).first()
    if saved:
        return saved
    condition = Q()
    lead = re.split(r'\s*(?:,|&|\bfeat\b)\s*', song['artist'])[0]  # 함께 부른 가수 표기는 출처마다 다름
    for form in dict.fromkeys([*artist_forms(song['artist']), *artist_forms(lead)]):
        condition |= Q(artist__name__iexact=form) | Q(artist__name__istartswith=f'{form}, ')
    titles = itunes.names(song['title'], bilingual=True)
    tracks = Track.objects.filter(condition).select_related('artist')
    for track in tracks.order_by(F('popularity').desc(nulls_last=True), 'pk'):
        if itunes.names(track.title, bilingual=True) & titles:
            return track
    return None


def add_from_genius(genius_id, *, user):
    """(Track, 새로 만들었는지)"""
    # recommendations가 music을 쓰므로 여기서 불러와 순환 import를 피함
    from apps.recommendations.ai import estimate_features

    external_id = str(genius_id)
    saved = Track.objects.filter(source=Track.Source.GENIUS, external_id=external_id).first()
    if saved:
        fill_features([saved], user=user)
        return saved, False
    song = genius.get_song(genius_id)
    existing = find_existing(song)
    if existing:
        if not existing.genius_url:
            Track.objects.filter(pk=existing.pk, genius_url='').update(genius_url=song['genius_url'])
            existing.refresh_from_db()
        fill_features([existing], user=user)
        return existing, False

    found = preview(song)
    genre = genre_of(song, found)
    released = song['release_date']
    estimate = estimate_features(song['title'], song['artist'], genre=found.get('genre') or genre,
                                 year=released.year if released else None, user=user)
    if not estimate:
        raise AnalysisUnavailable
    return save(external_id, song, found, estimate)


def preview(song):
    """iTunes 커버·미리듣기. 없어도 추천에는 쓸 수 있어 실패하면 빈 값."""
    try:
        return itunes.find_track(song['title'], song['artist']) or {}
    except IntegrationError as error:
        logger.warning('%s', error)
        return {}


def genre_of(song, found):
    # 우리 데이터의 pop·hip-hop은 대부분 해외 곡이라, 한국어 노래는 k-pop으로 두어야 한국 노래끼리 추천됨
    korean = song.get('language') == 'ko' or re.search('[가-힣]', song['title'] + song['artist'])
    return 'k-pop' if korean else GENRES.get(found.get('genre', ''), '')


def mood_names(estimate):
    features = estimate['features']
    return {*match_tags(features['energy'], features['valence'], features['tempo']), *estimate['tags']}


def save(external_id, song, found, estimate=None):
    """(Track, 새로 만들었는지). estimate가 없으면 수치를 비워 두고, 씨드곡으로 쓸 때 fill_features로 채웁니다."""
    with transaction.atomic():
        forms = artist_forms(song['artist'])
        artist = next((a for form in forms if (a := Artist.objects.filter(name__iexact=form).first())), None)
        artist = artist or Artist.objects.get_or_create(name=song['artist'])[0]
        track, created = Track.objects.get_or_create(source=Track.Source.GENIUS, external_id=external_id, defaults={
            **(estimate['features'] if estimate else {}), 'title': song['title'][:200], 'artist': artist,
            'genre': genre_of(song, found), 'release_date': song.get('release_date'),
            'album': (song.get('album') or found.get('album', ''))[:200], 'genius_url': song['genius_url'],
            'cover_url': found.get('cover_url') or song['cover_url'], 'preview_url': found.get('preview_url', ''),
        })
        if created and estimate:
            track.tags.set(Tag.objects.filter(name__in=mood_names(estimate)))
    return track, created


def look_up(wanted):
    """AI가 말한 곡이 실제로 있는지 Genius에서 확인. (곡 정보, iTunes 결과) 또는 None. DB를 쓰지 않아 동시에 실행 가능."""
    try:
        song = genius.find_track(wanted['title'], wanted['artist'])
    except IntegrationError as error:
        logger.warning('%s', error)
        return None
    return (song, preview(song)) if song and isinstance(song['genius_id'], int) else None


def in_time(function, items):
    """여러 곡을 동시에 조회. LOOKUP_SECONDS 안에 끝나지 않은 곡은 None."""
    pool = ThreadPoolExecutor(8)
    futures = [pool.submit(function, item) for item in items]
    done, late = wait(futures, timeout=LOOKUP_SECONDS)
    pool.shutdown(wait=False, cancel_futures=True)
    if late:
        logger.warning('외부 조회가 늦어 %s곡을 건너뜀', len(late))
    return [future.result() if future in done else None for future in futures]


def add_many(songs):
    """우리 곡에 없는 여러 곡을 한꺼번에 추가. 확인되지 않았거나 확인이 늦은 곡은 None. 빨리 끝나도록 분위기 수치는 비워 둡니다."""
    if not songs:
        return []
    results = in_time(look_up, songs)
    return [None if result is None else find_existing(result[0]) or save(str(result[0]['genius_id']), *result)[0]
            for result in results]


def fill_previews(tracks):
    """추천된 곡 중 미리듣기가 없는 곡을 iTunes에서 찾아 바로 들을 수 있게 함."""
    tracks = [track for track in tracks if not track.preview_url and not track.audio_url]
    if not tracks:
        return
    wanted = [{'title': track.title, 'artist': track.artist.name} for track in tracks]
    results = [found or {} for found in in_time(preview, wanted)]
    for track, found in zip(tracks, results):
        fields = [name for name in ('preview_url', 'cover_url') if found.get(name) and not getattr(track, name)]
        for name in fields:
            setattr(track, name, found[name])
        if fields:
            track.save(update_fields=fields)


def fill_features(tracks, *, user):
    """수치 없이 추가된 곡을 씨드곡으로 쓸 때 AI로 추정해 채움. 실패한 곡은 그대로 둠."""
    from apps.recommendations.ai import estimate_features

    for track in tracks:
        if track.source != Track.Source.GENIUS or track.energy is not None:
            continue
        estimate = estimate_features(track.title, track.artist.name, genre=track.genre,
                                     year=track.release_date.year if track.release_date else None, user=user)
        if estimate:
            for name, value in estimate['features'].items():
                setattr(track, name, value)
            track.save(update_fields=list(estimate['features']))
            track.tags.set(Tag.objects.filter(name__in=mood_names(estimate)))
