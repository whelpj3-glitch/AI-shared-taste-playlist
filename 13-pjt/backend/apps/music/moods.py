"""분위기 태그 확정 목록 (18개). 정진혁 소유.

- 곡 태그 부여(fixture), 추천 입력 검증, 화면 선택지(GET /api/v1/tags/)가 모두 이 목록을 기준으로 합니다.
- rule이 있는 태그는 energy·valence(0~1), tempo(BPM) 수치로 자동 부여합니다.
- rule이 None인 태그는 수치만으로 판단하기 어려워 GMS 분류 또는 수동 지정으로 붙입니다.
- 목록을 바꾸면 새 migration으로 Tag를 추가하고, 이미 공유된 migration은 고치지 않습니다.
"""

MOOD_TAGS = [
    # (이름, 수치 규칙 또는 None)
    ('차분', {'energy': (0.0, 0.4), 'tempo': (0, 100)}),
    ('신남', {'energy': (0.7, 1.0), 'valence': (0.6, 1.0)}),
    ('잔잔', {'energy': (0.0, 0.35), 'valence': (0.3, 0.7)}),
    ('감성', {'energy': (0.2, 0.55), 'valence': (0.2, 0.55)}),
    ('우울', {'energy': (0.0, 0.45), 'valence': (0.0, 0.3)}),
    ('설렘', {'energy': (0.45, 0.75), 'valence': (0.65, 1.0)}),
    ('파티', {'energy': (0.8, 1.0), 'tempo': (115, 999)}),
    ('운동', {'energy': (0.75, 1.0), 'tempo': (120, 999)}),
    ('집중', {'energy': (0.15, 0.5), 'valence': (0.3, 0.7), 'tempo': (60, 115)}),
    ('휴식', {'energy': (0.0, 0.4), 'valence': (0.4, 1.0)}),
    ('드라이브', {'energy': (0.55, 0.85), 'tempo': (95, 140)}),
    ('산책', {'energy': (0.35, 0.65), 'valence': (0.5, 1.0)}),
    ('새벽', None),
    ('비오는날', None),
    ('여행', None),
    ('아침', None),
    ('위로', None),
    ('몽환', None),
]

MOOD_TAG_NAMES = [name for name, _ in MOOD_TAGS]


def match_tags(energy=None, valence=None, tempo=None):
    """수치 규칙에 맞는 태그 이름 목록. 값이 None인 항목이 규칙에 있으면 그 태그는 건너뜁니다."""
    values = {'energy': energy, 'valence': valence, 'tempo': tempo}
    matched = []
    for name, rule in MOOD_TAGS:
        if not rule:
            continue
        if all(values[k] is not None and lo <= values[k] <= hi for k, (lo, hi) in rule.items()):
            matched.append(name)
    return matched
