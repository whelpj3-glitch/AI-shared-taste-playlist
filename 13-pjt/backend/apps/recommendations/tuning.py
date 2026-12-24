"""추천 조절값 (0~100). 화면은 situation을 1, similarity를 25 단위로 보냅니다. 50이면 조절하지 않습니다.

- similarity: 담은 곡과 얼마나 비슷하게. 0 새로운 발견, 100 아주 비슷하게.
- situation: 적은 상황을 곡에 얼마나 드러낼지. 0 분위기만 맞는 인기곡, 100 제목부터 상황과 이어지는 곡.

AI에는 단계별 문장으로(같은 단계는 캐시를 다시 씀), 규칙 추천에는 가중치로 반영합니다.
제목의 센스는 AI만 판단할 수 있어, 규칙 추천의 situation은 인기곡을 얼마나 우대할지만 바꿉니다.
"""
SIMILARITY = [
    'members의 곡과 장르도 가수도 다른, 새롭게 발견할 만한 곡만 고른다. members에 있는 가수의 곡은 넣지 않는다.',
    'members의 곡과 느낌만 조금 통하고 장르나 가수는 다른 곡을 주로 고른다.',
    '',
    'members의 곡과 장르와 분위기가 닮은 곡을 주로 고른다.',
    'members의 곡과 장르, 분위기, 시대가 아주 비슷한 곡만 고른다. 같은 가수나 매우 가까운 가수를 우선한다.',
]
SITUATION = [
    '제목이나 가사에 상황이 드러나는지는 따지지 않는다. 상황의 분위기와 어울리는, 널리 사랑받은 인기곡으로만 고른다. 분위기가 상황과 어긋나는 곡은 넣지 않는다.',
    '상황의 분위기와 어울리는 널리 알려진 인기곡을 대부분으로 하고, 제목이나 가사가 상황과 이어지는 곡은 조금만 넣는다.',
    '',
    '제목이나 가사가 상황 속 장소, 시간, 행동, 감정과 구체적으로 이어지는 곡을 대부분으로 고른다. 인기는 덜 중요하다.',
    '제목만 읽어도 이 상황이 떠오르거나 재치 있게 이어지는 곡을 우선해 고른다. 인기는 따지지 않는다. 제목의 단어만 같고 가사 내용이나 분위기가 상황과 어긋나는 곡은 넣지 않는다. why에는 제목이 상황과 어떻게 이어지는지 쓴다.',
]


def mix(low, high, amount):
    return low + (high - low) * amount


def instructions(similarity, situation):
    """AI에 보낼 문장들."""
    found = [SIMILARITY[round(similarity / 25)], SITUATION[round(situation / 25)]]
    return [text for text in found if text]


def effort(situation):
    """AI가 생각하는 정도. 기본 단계(50)까지는 빠르게, 제목까지 맞춰야 하는 75·100단계는 모델 기본값으로 충분히."""
    return 'low' if round(situation / 25) <= 2 else ''


def taste_weights(similarity, taste, genre_bonus):
    """(취향 비중, 같은 장르 가산점). 50이면 원래 값 그대로."""
    if similarity <= 50:
        return mix(.1, taste, similarity / 50), mix(0, genre_bonus, similarity / 50)
    return mix(taste, .95, similarity / 50 - 1), mix(genre_bonus, genre_bonus * 2, similarity / 50 - 1)


def popularity_bonus(situation, bonus):
    """인기곡 가산점. 0이면 두 배, 50이면 원래 값, 100이면 절반."""
    return bonus * (mix(2, 1, situation / 50) if situation <= 50 else mix(1, .5, situation / 50 - 1))
