"""정진혁 소유. 아래 각 단계를 교체해도 groups/community 화면 파일은 수정하지 않습니다."""
import re

from rest_framework.exceptions import ValidationError

from apps.community.services import save_recommendation
from apps.music import catalog
from apps.music.models import Tag
from . import ai, duo, group, situation, tuning

PLAYLIST_SIZE = 20  # 최대 곡 수. 어울리는 곡이 적으면 적은 대로 추천


def apply_reasons(items, written):
    """AI가 쓴 이유로 바꿈. 하나라도 기본 문장이 남으면 True(fallback)."""
    for item in items:
        item['reason'] = written.get(item['track'].pk, item['reason'])
    return len(written) < len(items)


def situation_tags(text):
    if re.search(r'패배|졌|속상|아깝|아쉬|허탈', text):
        return ['위로', '감성']
    if re.search(r'당직|야근|밤샘|밤근무', text):
        return ['집중', '새벽']
    return ['감성']


def group_playlist(context, mood, user, *, persist_contributors=True, include_taste_names=False, allow_text_only=False,
                   use_ai=True):
    """씨드곡과 분위기로 추천하고 그룹 또는 개인 플레이리스트에 저장합니다."""
    text = mood['mood_text'].strip()
    read = ai.mood_tags([text], user=user) if text and use_ai else None
    found = ((read or [[]])[0] or duo.tags_from_text(text)) if text else []
    tags = [name for name in dict.fromkeys([*mood['tags'], *found]) if name in duo.MOOD_TARGETS]
    if not tags and allow_text_only and text:
        tags = situation_tags(text)
    if not tags:
        raise ValidationError({'detail': '분위기를 알아듣지 못했어요. "비 오는 밤"처럼 적거나 태그를 골라 주세요.'})

    seeds = duo.load({pk for member in context['members'] for pk in member['track_ids']})
    catalog.fill_features(seeds.values(), user=user)
    member_tracks = [[seeds[pk] for pk in member['track_ids']] for member in context['members']]
    mood_target = duo.mood_target(tags)
    tastes = [
        (mood_target, set()) if allow_text_only and not tracks else group.taste(tracks)
        for tracks in member_tracks
    ]
    for member, (target, _) in zip(context['members'], tastes):
        if not target:
            raise ValidationError({'detail': f"{member['nickname']}님이 담은 곡에는 분위기 수치가 없어요. 다른 곡으로 바꿔 주세요."})

    entries = group.playlist(tastes, mood_target, seeds.values(), count=PLAYLIST_SIZE,
                             similarity=mood.get('similarity', 50) if seeds else 50,
                             situation=mood.get('situation', 50))
    if not entries:
        raise ValidationError({'detail': '추천할 곡이 없습니다. 곡 데이터를 먼저 넣어 주세요 (loaddata tracks).'})
    written = ai.group_reasons(member_tracks, {'text': text, 'tags': tags}, entries, user=user) if seeds and use_ai else {}
    for entry in entries:
        matched = [
            context['members'][n] for n in entry.pop('members')
            if not allow_text_only or member_tracks[n]
        ]
        if not matched:
            entry['reason'] = f'{tags[0]} 분위기에 맞춰 고른 곡이에요.'
        entry['contributors'] = [member['user_id'] for member in matched if member['user_id'] is not None]
        if include_taste_names:
            entry['taste_names'] = [member['nickname'] for member in matched]
    fallback = apply_reasons(entries, written)
    playlist = save_recommendation(
        owner=user, group_id=context['group_id'], title=f"{(text or ' · '.join(tags))[:80]} 플레이리스트", mood_text=text[:100],
        tag_ids=list(Tag.objects.filter(name__in=tags).values_list('pk', flat=True)),
        entries=[
            {'track_id': e['track'].pk, 'reason': e['reason'],
             'contributors': e['contributors'] if persist_contributors else []}
            for e in entries
        ])
    return playlist, tags, entries, fallback


def situation_playlist(members, data, user):
    """상황 문장이 있으면 AI가 직접 고른 곡(최대 20곡)으로 저장. 쓸 수 없으면 None."""
    text = data['mood_text'].strip()
    if not text:
        return None
    seeds = duo.load({pk for member in members for pk in member['track_ids']})
    plan, entries = situation.recommend(
        text, direction=data.get('direction', ''), tags=data['tags'], user=user, count=PLAYLIST_SIZE,
        tuning=tuning.instructions(data['similarity'] if seeds else 50, data['situation']), effort=tuning.effort(data['situation']),
        member_tracks=[[seeds[pk] for pk in member['track_ids']] for member in members])
    if len(entries) < situation.MIN_SONGS:
        return None
    for entry in entries:
        matched = [members[n] for n in entry.pop('members')]
        entry['contributors'] = [member['user_id'] for member in matched if member['user_id'] is not None]
        if len(members) > 1:
            entry['taste_names'] = [member['nickname'] for member in matched]
    tags = list(dict.fromkeys([*data['tags'], *plan['mood']]))[:3]
    playlist = save_recommendation(
        owner=user, group_id=None, title=plan['name'] or f'{text[:80]} 플레이리스트', mood_text=text[:100],
        tag_ids=list(Tag.objects.filter(name__in=tags).values_list('pk', flat=True)),
        entries=[{'track_id': e['track'].pk, 'reason': e['reason'], 'contributors': e['contributors']} for e in entries])
    playlist.understood = plan['need']  # 응답에만 쓰고 저장하지 않음
    return playlist, tags, entries, False


def solo_playlist(data, user):
    members = [{
        'user_id': user.pk,
        'nickname': user.nickname or user.username,
        'track_ids': [track.pk for track in data['track_ids']],
    }]
    return situation_playlist(members, data, user) or group_playlist(
        # 상황 추천에서 이미 AI를 기다렸으므로 다시 부르지 않고 규칙으로 바로 고름
        {'group_id': None, 'members': members}, data, user, allow_text_only=bool(data['mood_text']),
        use_ai=not data['mood_text'])


def shared_solo_playlist(data, user):
    people = data['people']
    if len(people) == 1:
        return solo_playlist({**data, 'track_ids': people[0]['track_ids']}, user)

    members = [
        {'user_id': user.pk if index == 0 else None,
         'nickname': '나' if index == 0 else person['name'] or f'친구 {index}',
         'track_ids': [track.pk for track in person['track_ids']]}
        for index, person in enumerate(people)
    ]
    playlist, tags, entries, fallback = situation_playlist(members, data, user) or group_playlist(
        {'group_id': None, 'members': members}, data, user,
        include_taste_names=True, allow_text_only=bool(data['mood_text']), use_ai=not data['mood_text'],
    )
    return playlist, tags, entries, fallback, []


def local_group_playlist(group_id, data, user):
    people = data['people']
    members = [
        {'user_id': user.pk if index == 1 else f'participant-{index}',
         'nickname': (user.nickname or user.username) if index == 1 else f'{index}번째 사람',
         'track_ids': [track.pk for track in person['track_ids']]}
        for index, person in enumerate(people, 1)
    ]
    mood = {
        'mood_text': ' / '.join(person['mood_text'] for person in people if person['mood_text']),
        'tags': list(dict.fromkeys(tag for person in people for tag in person['tags'])),
        'similarity': data['similarity'], 'situation': data['situation'],
    }
    playlist, tags, entries, fallback = group_playlist(
        {'group_id': group_id, 'members': members}, mood, user, persist_contributors=False,
    )
    scores = dict.fromkeys((member['user_id'] for member in members), 0.0)
    for entry in entries:
        for member_id in entry['contributors']:
            scores[member_id] += 1 / len(entry['contributors'])
    ratio = [
        {'user_id': member['user_id'], 'nickname': member['nickname'],
         'ratio': scores[member['user_id']] / len(entries)}
        for member in members
    ]
    return playlist, tags, entries, fallback, ratio
