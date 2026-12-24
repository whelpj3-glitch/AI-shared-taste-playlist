"""Track scoring and mood targets shared by playlist recommendations."""
import re

from apps.music.models import Track

FEATURES = ['energy', 'valence', 'tempo', 'danceability', 'acousticness', 'instrumentalness', 'speechiness', 'loudness']
WEIGHTS = {'energy': 1.5, 'valence': 1.5, 'tempo': 0.7, 'danceability': 1.0, 'acousticness': 1.0,
           'instrumentalness': 0.8, 'speechiness': 0.8, 'loudness': 0.5}
SAME_GENRE_BONUS = 0.06   # 수치만 같고 전혀 다른 음악이 뽑히는 것을 줄임
POPULARITY_BONUS = 0.05   # 비슷한 정도가 같을 때만 순위를 바꿀 만큼 작게

MAX_PER_ARTIST = 2        # 플레이리스트에서 한 가수의 최대 곡 수

# 느낌 → 목표 수치. 적지 않은 항목은 비교하지 않음. tempo는 0~1 (200 BPM = 1).
MOOD_TARGETS = {
    '차분': {'energy': .25, 'tempo': .42, 'acousticness': .7},
    '신남': {'energy': .85, 'valence': .8, 'danceability': .7},
    '잔잔': {'energy': .2, 'valence': .45, 'acousticness': .75},
    '감성': {'energy': .38, 'valence': .35, 'acousticness': .55},
    '우울': {'energy': .28, 'valence': .15},
    '설렘': {'energy': .6, 'valence': .8, 'danceability': .65},
    '파티': {'energy': .88, 'valence': .7, 'danceability': .8, 'tempo': .62},
    '운동': {'energy': .9, 'tempo': .66, 'danceability': .65},
    '집중': {'energy': .3, 'tempo': .45, 'speechiness': .04, 'instrumentalness': .7},
    '휴식': {'energy': .22, 'valence': .55, 'acousticness': .7},
    '드라이브': {'energy': .7, 'valence': .6, 'tempo': .58},
    '산책': {'energy': .5, 'valence': .7, 'danceability': .6},
    '새벽': {'energy': .28, 'valence': .25, 'acousticness': .55},
    '비오는날': {'energy': .33, 'valence': .3, 'acousticness': .6},
    '여행': {'energy': .7, 'valence': .75},
    '아침': {'energy': .5, 'valence': .65, 'acousticness': .4},
    '위로': {'energy': .3, 'valence': .38, 'acousticness': .65},
    '몽환': {'energy': .42, 'valence': .3, 'instrumentalness': .4, 'speechiness': .04},
}
# 문장에서 태그 찾기. GMS(F06)가 없거나 실패할 때 사용.
MOOD_KEYWORDS = {
    '차분': '차분|조용', '신남': '신나|신남|흥|즐거', '잔잔': '잔잔|부드러', '감성': '감성|감정', '우울': '우울|슬프|슬픈|눈물|이별',
    '설렘': '설레|설렘|두근|사랑', '파티': '파티|클럽|춤', '운동': '운동|헬스|러닝|달리', '집중': '집중|공부|작업|코딩',
    '휴식': '휴식|쉬|편안|힐링', '드라이브': '드라이브|운전', '산책': '산책|걷', '새벽': '새벽|밤', '비오는날': r'비\s*(?:가\s*)?(?:오|내리)|장마',
    '여행': '여행|휴가|바다', '아침': '아침|출근|등교', '위로': '위로|지친|지쳤|힘든|힘들', '몽환': '몽환|꿈',
}
# (낮을 때, 높을 때) 표현. None이면 이유로 쓰지 않음.
WORDS = {'energy': ('잔잔한', '힘 있는'), 'valence': ('쓸쓸한', '밝은'), 'tempo': ('느긋한', '빠른'),
         'danceability': (None, '리듬감 있는'), 'acousticness': (None, '어쿠스틱한'),
         'instrumentalness': (None, '연주 중심의'), 'speechiness': (None, '랩이 돋보이는')}


def scale(feature, value):
    """원래 단위를 0~1로."""
    if value is None:
        return None
    if feature == 'tempo':
        value = value / 200
    elif feature == 'loudness':
        value = 1 + value / 30
    return min(max(value, 0.0), 1.0)


def track_target(track):
    target = {f: scale(f, getattr(track, f)) for f in FEATURES}
    return {f: v for f, v in target.items() if v is not None}


def tags_from_text(text):
    return [tag for tag, pattern in MOOD_KEYWORDS.items() if re.search(pattern, text)]


def mood_target(tags):
    """여러 태그는 항목별 평균."""
    values = {}
    for tag in tags:
        for feature, value in MOOD_TARGETS[tag].items():
            values.setdefault(feature, []).append(value)
    return {feature: sum(v) / len(v) for feature, v in values.items()}


def lead_artist(name):
    return name.split(', ')[0].casefold()


def base_title(title):
    """'Song (feat. X)', 'Song - Live'를 'Song'으로."""
    return re.split(r'\s+-\s+|\s*[(\[]', title.casefold())[0].strip() or title.casefold()


def score_tracks(targets, bonus=POPULARITY_BONUS, genre_bonus=SAME_GENRE_BONUS):
    """[(수치, 장르 집합)] 각각과의 비슷함(0~1)을 후보 곡마다 계산: (id, 곡명, 가수, 인기 가산점, [비슷함])."""
    prepared = []
    for target, genres in targets:
        items = [(FEATURES.index(f), value, WEIGHTS[f]) for f, value in target.items()]
        prepared.append((items, sum(w for _, _, w in items), genres))
    rows = Track.objects.filter(energy__isnull=False, valence__isnull=False).order_by().values_list(
        'id', 'title', 'artist__name', 'genre', 'popularity', *FEATURES)
    for row in rows.iterator(chunk_size=5000):
        values = [scale(f, v) for f, v in zip(FEATURES, row[5:])]
        matches = []
        for items, total, genres in prepared:
            distance = 0.0
            for index, value, weight in items:
                # 값이 없는 항목은 중간 정도로 다른 것으로 봄
                difference = 0.3 if values[index] is None else values[index] - value
                distance += weight * difference * difference
            match = 1 - 2 * (distance / total) ** 0.5
            if row[3] in genres:
                match += genre_bonus
            matches.append(min(max(match, 0.0), 1.0))
        yield row[0], row[1], row[2], bonus * (row[4] or 0) / 100, matches


def load(track_ids):
    return Track.objects.select_related('artist').prefetch_related('tags').in_bulk(track_ids)


def shared_words(person, track):
    """추천 곡과 그 사람의 입력이 실제로 닮은 특징. 뚜렷한 것부터."""
    own, shared = track_target(track), []
    for feature, value in person['target'].items():
        low, high = WORDS.get(feature, (None, None))
        mine = own.get(feature)
        if mine is None or abs(mine - value) > 0.2:
            continue
        word = high if value >= .6 and mine >= .55 else low if value <= .4 and mine <= .45 else None
        if word:
            shared.append((abs(value - .5), word))
    return [word for _, word in sorted(shared, reverse=True)]
