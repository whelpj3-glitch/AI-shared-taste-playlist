from django.db import migrations

# 0003 시점의 확정 목록을 고정해 둡니다. 이후 moods.py가 바뀌어도 이 migration 결과는 바뀌지 않습니다.
MOOD_TAG_NAMES = [
    '차분', '신남', '잔잔', '감성', '우울', '설렘', '파티', '운동', '집중',
    '휴식', '드라이브', '산책', '새벽', '비오는날', '여행', '아침', '위로', '몽환',
]


def seed(apps, schema_editor):
    Tag = apps.get_model('music', 'Tag')
    for name in MOOD_TAG_NAMES:
        Tag.objects.get_or_create(name=name)


class Migration(migrations.Migration):
    dependencies = [('music', '0002_track_sources')]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
