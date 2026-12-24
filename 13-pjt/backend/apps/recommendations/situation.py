"""상황 문장을 AI가 이해해 직접 고르는 추천 (F06·F07). 정진혁 소유.

AI가 고른 곡 중 실제로 있는 곡만 남깁니다: 우리 곡 → 없으면 Genius에서 확인해 추가.
어울리는 곡이 20곡보다 적으면 다른 곡으로 채우지 않습니다.
"""
from collections import Counter

from apps.music import catalog
from . import ai, duo

MIN_SONGS = 5     # 이보다 적게 남으면 플레이리스트로 보기 어려워 수치 기반 추천을 씀
MAX_LOOKUPS = 16  # 추천 한 번에 iTunes를 부르는 최대 횟수 (제한이 분당 약 20회)
DIRECTIONS = {
    'lively': '더 신나고 활기차게', 'calm': '더 잔잔하고 편안하게',
    'cheer': '응원하고 격려하는 곡으로', 'funny': '제목이나 가사가 상황과 재치 있게 맞아떨어져 웃음이 나게',
}


def recommend(text, *, direction, tags, member_tracks, user, count, tuning=(), effort=''):
    """(AI가 이해한 내용 또는 None, [{'track', 'members': [순번], 'reason'}])"""
    plan = ai.situation_songs(text, direction=DIRECTIONS.get(direction, ''), tags=tags,
                              member_tracks=member_tracks, user=user, tuning=tuning, effort=effort)
    if not plan:
        return None, []
    found = [catalog.find_existing(song) for song in plan['songs']]
    missing = [n for n, track in enumerate(found) if track is None][:MAX_LOOKUPS]
    for n, track in zip(missing, catalog.add_many([plan['songs'][n] for n in missing])):
        found[n] = track
    added = {found[n].pk for n in missing if found[n]}

    seeds = [track for tracks in member_tracks for track in tracks]
    used, titles, artists, entries = {t.pk for t in seeds}, set(), Counter(), []
    for song, track in zip(plan['songs'], found):
        if track is None or track.pk in used:
            continue
        lead = duo.lead_artist(track.artist.name)
        key = (lead, duo.base_title(track.title))
        if key in titles or artists[lead] >= duo.MAX_PER_ARTIST:
            continue
        used.add(track.pk)
        titles.add(key)
        artists[lead] += 1
        members = [n - 1 for n in song['for'] if member_tracks[n - 1]]
        if len(member_tracks) == 1 and member_tracks[0]:
            members = [0]
        entries.append({'track': track, 'members': members, 'reason': song['why'] or '지금 상황에 어울려 고른 곡이에요.'})
    tracks = duo.load([entry['track'].pk for entry in entries[:count]])
    entries = [{**entry, 'track': tracks[entry['track'].pk]} for entry in entries[:count]]
    silent = [entry['track'] for entry in entries if entry['track'].pk not in added and not entry['track'].preview_url]
    catalog.fill_previews(silent[:MAX_LOOKUPS - len(missing)])
    return plan, entries
