"""GMS 연결 (F06 느낌 해석, F08 추천 이유). 정진혁 소유.

- GMS 안내 예시대로 OpenAI Responses 형식(`{GMS_BASE_URL}/responses`)을 씁니다. 형식이 바뀌면 chat_json만 고치면 됩니다.
- 키가 없거나 호출·응답이 잘못되면 None을 돌려주고, 부르는 쪽이 규칙 기반 결과를 씁니다.
- 상황 추천(situation)만 AI가 곡을 고르고, 실제로 있는 곡인지는 situation.py에서 확인합니다.
- 같은 입력은 AILog의 응답을 다시 써서 크레딧을 아낍니다. 입력 문장은 개인정보일 수 있어 로그에 남기지 않습니다.
"""
import hashlib
import json
import logging
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from django.conf import settings

from apps.music.moods import MOOD_TAG_NAMES, MOOD_TAGS
from .models import AILog
from .prompts import FEATURE_SYSTEM, GROUP_REASON_SYSTEM, MOOD_SYSTEM, PROMPT_VERSION, SITUATION_SYSTEM

logger = logging.getLogger(__name__)
MAX_REASON = 120
FEATURE_RANGES = {
    'energy': (0, 1), 'valence': (0, 1), 'tempo': (40, 230), 'danceability': (0, 1), 'acousticness': (0, 1),
    'instrumentalness': (0, 1), 'speechiness': (0, 1), 'loudness': (-60, 0),
}


class AIError(Exception):
    """메시지에 키·주소·입력 문장을 넣지 않습니다."""


def enabled():
    return bool(settings.GMS_API_KEY and settings.GMS_BASE_URL and settings.GMS_MODEL)


def chat_json(system, data, *, timeout, effort=''):
    """(JSON 응답, 토큰 수). 응답에 설명이나 코드 블록이 섞여도 첫 { 부터 마지막 } 까지 읽음.

    effort는 AI가 답하기 전에 생각하는 정도. 비우면 모델 기본값.
    """
    url = settings.GMS_BASE_URL.rstrip('/')
    if not url.endswith('/responses'):
        url += '/responses'
    body = {'model': settings.GMS_MODEL, 'instructions': system, 'input': json.dumps(data, ensure_ascii=False)}
    if effort:
        body['reasoning'] = {'effort': effort}
    try:
        request = Request(url, data=json.dumps(body).encode(), headers={
            'Authorization': f'Bearer {settings.GMS_API_KEY}', 'Content-Type': 'application/json',
            'User-Agent': 'python-client'})
        with urlopen(request, timeout=timeout) as response:
            payload = json.load(response)
        text = ''.join(part.get('text', '') for item in payload['output'] if item.get('type') == 'message'
                       for part in item['content'])
        result = json.loads(text[text.index('{'):text.rindex('}') + 1])
        return result, int((payload.get('usage') or {}).get('total_tokens') or 0)
    except HTTPError as error:
        if effort and error.code == 400:  # 생각하는 정도를 고를 수 없는 모델이면 빼고 다시 요청
            return chat_json(system, data, timeout=timeout)
        raise AIError(f'응답 오류 {error.code}') from None
    except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError) as error:
        raise AIError(f'연결 또는 응답 해석 실패: {type(error).__name__}') from None


def ask(kind, system, data, clean, *, user, timeout, effort=''):
    """clean(응답)이 검증된 값을 돌려줄 때만 저장. 쓸 수 없으면 None."""
    if not enabled():
        return None
    key = json.dumps([PROMPT_VERSION, settings.GMS_MODEL, system, data], ensure_ascii=False, sort_keys=True)
    digest = hashlib.sha256(key.encode()).hexdigest()
    saved = AILog.objects.filter(kind=kind, input_hash=digest).order_by('-pk').first()
    if saved:
        return saved.response['result']
    try:
        raw, tokens = chat_json(system, data, timeout=timeout, effort=effort)
    except AIError as error:
        logger.warning('GMS %s 실패: %s', kind, error)
        return None
    result = clean(raw)
    if not result:
        logger.warning('GMS %s 실패: 형식에 맞지 않는 응답', kind)
        return None
    AILog.objects.create(user=user, kind=kind, input_hash=digest, request=f'{settings.GMS_MODEL} / {PROMPT_VERSION}',
                         response={'result': result}, tokens=tokens)
    return result


def mood_tags(texts, *, user):
    """문장마다 허용 태그 최대 3개. 쓸 수 없으면 None."""
    def clean(raw):
        rows = raw.get('results')
        if not isinstance(rows, list) or len(rows) != len(texts) or not all(isinstance(row, list) for row in rows):
            return None
        return [[tag for tag in MOOD_TAG_NAMES if tag in row][:3] for row in rows]
    return ask('mood', MOOD_SYSTEM, {'allowed_tags': MOOD_TAG_NAMES, 'texts': texts}, clean, user=user, timeout=8)


def estimate_features(title, artist, *, genre, year, user):
    """수치가 없는 새 곡의 분위기 수치와 태그. {'features': {...}, 'tags': [...]} 또는 None."""
    allowed = [name for name, rule in MOOD_TAGS if rule is None]  # 나머지 태그는 수치 규칙으로 붙임

    def clean(raw):
        values, tags = raw.get('features'), raw.get('tags')
        if not isinstance(values, dict):
            return None
        for name, (low, high) in FEATURE_RANGES.items():
            value = values.get(name)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high:
                return None
        tags = tags if isinstance(tags, list) else []
        return {'features': {name: float(values[name]) for name in FEATURE_RANGES},
                'tags': [tag for tag in allowed if tag in tags][:2]}
    return ask('features', FEATURE_SYSTEM, {'title': title, 'artist': artist, 'genre': genre, 'year': year,
                                            'allowed_tags': allowed}, clean, user=user, timeout=20)


def situation_songs(text, *, direction, tags, member_tracks, user, tuning=(), effort=''):
    """상황을 이해해 고른 곡 목록(아직 있는 곡인지 확인 전). {'need', 'name', 'mood', 'songs'} 또는 None."""
    def line(value, limit):
        value = ' '.join(value.split()) if isinstance(value, str) else ''
        return value if len(value) <= limit else ''

    def clean(raw):
        songs = []
        for row in raw['songs'] if isinstance(raw.get('songs'), list) else []:
            if not isinstance(row, dict):
                continue
            title, artist = line(row.get('title'), 200), line(row.get('artist'), 200)
            fits = row.get('for') if isinstance(row.get('for'), list) else []
            if title and artist:
                songs.append({'title': title, 'artist': artist, 'why': line(row.get('why'), MAX_REASON),
                              'for': [n for n in range(1, len(member_tracks) + 1) if n in fits]})
        need, moods = line(raw.get('need'), MAX_REASON), raw.get('mood')
        if not songs or not need:
            return None
        return {'need': need, 'name': line(raw.get('name'), 80), 'songs': songs[:30],
                'mood': [tag for tag in MOOD_TAG_NAMES if isinstance(moods, list) and tag in moods][:3]}
    return ask('situation', SITUATION_SYSTEM, {
        'situation': text, 'direction': direction, 'tuning': list(tuning), 'tags': tags, 'allowed_tags': MOOD_TAG_NAMES,
        'members': [[f'{t.title} - {t.artist.name}' for t in tracks] for tracks in member_tracks],
    }, clean, user=user, timeout=75, effort=effort)


def song(track):
    return {'title': track.title, 'artist': track.artist.name, 'genre': track.genre}


def pick(item):
    track = item['track']
    return {'track_id': track.pk, **song(track), 'tags': sorted(t.name for t in track.tags.all())}


def group_reasons(member_tracks, mood, items, *, user):
    """멤버의 이름·회원 번호는 보내지 않고 담은 곡만 보냄. items: [{'track', 'members': [순번]}]"""
    return reasons(GROUP_REASON_SYSTEM, {
        'mood': mood, 'members': [[song(t) for t in tracks] for tracks in member_tracks],
        'tracks': [{**pick(i), 'closer_to': [n + 1 for n in i['members']]} for i in items],
    }, items, user=user)


def reasons(system, data, items, *, user):
    """{track_id: 이유}. AI가 빠뜨린 곡은 들어 있지 않음."""
    ids = {item['track'].pk for item in items}

    def clean(raw):
        rows, found = raw.get('reasons'), {}
        for row in rows if isinstance(rows, list) else []:
            if not isinstance(row, dict) or not isinstance(row.get('reason'), str) or not isinstance(row.get('track_id'), int):
                continue
            text = ' '.join(row['reason'].split())
            if row['track_id'] in ids and 0 < len(text) <= MAX_REASON:
                found[str(row['track_id'])] = text  # JSON 저장 뒤에도 같은 모양이 되도록 문자열 키
        return found

    result = ask('reason', system, data, clean, user=user, timeout=30)
    return {int(k): v for k, v in (result or {}).items()}
