"""그룹 멤버 2~6명의 씨드곡 + 함께할 분위기 → 어울리는 곡만 최대 20곡. 정진혁 소유. 비슷함 계산은 duo.score_tracks를 같이 씁니다.

멤버가 돌아가며 한 곡씩 고르는 방식입니다. 어울리는 곡이 없는 차례는 건너뜁니다.
"""
from collections import Counter, deque

from . import duo, tuning

# 무난한 곡만 뽑혀 취향이 뚜렷한 멤버가 묻히지 않도록 실제 곡으로 비교해 정한 값
TASTE_WEIGHT = 0.65  # 나머지는 분위기. 유사도 조절값에 따라 tuning에서 바뀜
OWN_SHARE = 0.8  # 취향 점수에서 이번 차례 멤버의 비중. 나머지는 다른 멤버들의 평균
GENRE_BONUS, POPULARITY_BONUS = 0.12, 0.2
# 비슷함이 이보다 낮으면 개수가 모자라도 넣지 않음. 유사도 0이면 취향 기준을, 100이면 분위기 기준을 쓰지 않음
MIN_MOOD, MIN_TASTE = 0.4, 0.6
MIN_SONGS = 5  # 취향과 분위기가 정반대여도 가장 가까운 곡은 이만큼 추천


def taste(tracks):
    """담은 곡들의 평균 수치와 장르. 수치가 있는 곡이 없으면 수치는 빈 값."""
    values = {}
    for track in tracks:
        for feature, value in duo.track_target(track).items():
            values.setdefault(feature, []).append(value)
    return {f: sum(v) / len(v) for f, v in values.items()}, {t.genre for t in tracks if t.genre}


def playlist(tastes, mood, seeds, *, count=20, similarity=50, situation=50):
    """tastes: 멤버별 taste(). mood: 목표 수치. [{'track', 'members': [멤버 순번], 'reason'}] 최대 count곡.

    members는 이번 차례 멤버 + 그 곡이 차례 멤버만큼 잘 맞는 다른 멤버.
    """
    size = len(tastes)
    taste_weight, genre_bonus = tuning.taste_weights(similarity, TASTE_WEIGHT, GENRE_BONUS)
    min_taste = MIN_TASTE * min(1, similarity / 50)
    min_mood = MIN_MOOD * min(1, (100 - similarity) / 50)

    def score(row, turn):
        *matches, mood_match = row[4]
        others = (sum(matches) - matches[turn]) / (size - 1) if size > 1 else matches[turn]
        return (1 - taste_weight) * mood_match + taste_weight * (OWN_SHARE * matches[turn] + (1 - OWN_SHARE) * others) + row[3]

    def fits(matches, turn):
        return matches[-1] >= min_mood and matches[turn] >= min_taste

    rows = list(duo.score_tracks([*tastes, (mood, set())], tuning.popularity_bonus(situation, POPULARITY_BONUS), genre_bonus))
    ranked = [iter(sorted(rows, key=lambda r: (not fits(r[4], turn), -score(r, turn), r[0]))) for turn in range(size)]
    artists, titles, chosen = Counter(), {duo.base_title(t.title) for t in seeds}, []
    turns = deque(range(size))
    while turns and len(chosen) < count:
        turn = turns.popleft()
        for track_id, title, artist, _, matches in ranked[turn]:
            if len(chosen) >= MIN_SONGS and not fits(matches, turn):
                break
            lead, base = duo.lead_artist(artist), duo.base_title(title)
            if artists[lead] < duo.MAX_PER_ARTIST and base not in titles:
                artists[lead] += 1
                titles.add(base)
                chosen.append((track_id, [i for i in range(size) if i == turn or matches[i] >= matches[turn]]))
                turns.append(turn)  # 고를 곡이 남은 멤버만 다음 차례를 가짐
                break
    tracks = duo.load([track_id for track_id, _ in chosen])
    return [{'track': tracks[track_id], 'members': members, 'reason': reason(mood, tracks[track_id], solo=size == 1)}
            for track_id, members in chosen]


def reason(mood, track, *, solo=False):
    """GMS(F08)가 없거나 실패할 때 쓰는 이유."""
    words = duo.shared_words({'target': mood}, track)
    taste_label = '내 취향' if solo else '멤버 취향'
    if words:
        return f'원하는 분위기의 {words[0]} 느낌에 {taste_label}을 더한 곡이에요.'
    return f'원하는 분위기와 {taste_label}을 함께 고려한 곡이에요.'
