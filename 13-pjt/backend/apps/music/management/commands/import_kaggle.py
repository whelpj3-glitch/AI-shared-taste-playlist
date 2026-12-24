from collections import Counter

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.music.integrations import kaggle
from apps.music.models import Artist, Tag, Track
from apps.music.moods import MOOD_TAGS, match_tags

UPDATE_FIELDS = ['title', 'artist', 'album', 'genre', 'popularity', *kaggle.NUMBER_FIELDS]


class Command(BaseCommand):
    help = 'Kaggle Spotify 곡 데이터(.xlsx/.csv)를 정제해 DB에 저장하고 분위기 태그를 붙입니다. 다시 실행하면 갱신합니다.'

    def add_arguments(self, parser):
        parser.add_argument('path', help='원본 파일 경로 (저장소 밖에 두세요)')
        parser.add_argument('--min-popularity', type=int, default=kaggle.DEFAULT_MIN_POPULARITY)
        parser.add_argument('--exclude-genres', default=','.join(kaggle.DEFAULT_EXCLUDE_GENRES), help='쉼표로 구분')
        parser.add_argument('--limit', type=int, default=0, help='인기순 상위 N곡만 (확인용, 0이면 전부)')
        parser.add_argument('--dry-run', action='store_true', help='저장하지 않고 곡 수만 확인')

    def handle(self, *args, path, **options):
        if not 0 <= options['min_popularity'] <= 100 or options['limit'] < 0:
            raise CommandError('min-popularity는 0~100, limit은 0 이상이어야 합니다.')
        excluded = [g.strip() for g in options['exclude_genres'].split(',') if g.strip()]
        try:
            tracks, stats = kaggle.build_tracks(kaggle.read_rows(path), min_popularity=options['min_popularity'],
                                                exclude_genres=excluded)
        except (OSError, KeyError, ValueError) as error:
            raise CommandError(f'원본 파일을 읽지 못했습니다: {error}') from None
        if options['limit']:
            tracks = tracks[:options['limit']]
        for name, count in stats.items():
            self.stdout.write(f'{name}: {count:,}')
        if options['dry_run'] or not tracks:
            return

        with transaction.atomic():
            Artist.objects.bulk_create([Artist(name=name) for name in {t['artist'] for t in tracks}],
                                       ignore_conflicts=True, batch_size=500)
            artists = dict(Artist.objects.values_list('name', 'id'))
            before = Track.objects.filter(source=Track.Source.KAGGLE).count()
            Track.objects.bulk_create(
                [Track(source=Track.Source.KAGGLE, artist_id=artists[t['artist']],
                       **{k: v for k, v in t.items() if k != 'artist'}) for t in tracks],
                update_conflicts=True, unique_fields=['source', 'external_id'], update_fields=UPDATE_FIELDS,
                batch_size=500)
            ids = dict(Track.objects.filter(source=Track.Source.KAGGLE).values_list('external_id', 'id'))
            tag_ids = dict(Tag.objects.values_list('name', 'id'))
            links, counts = [], Counter()
            for t in tracks:
                for name in match_tags(t['energy'], t['valence'], t['tempo']):
                    if name in tag_ids:
                        links.append(Track.tags.through(track_id=ids[t['external_id']], tag_id=tag_ids[name]))
                        counts[name] += 1
            # 수치 규칙 태그만 다시 계산. GMS·수동으로 붙인 태그(규칙 없음)는 그대로 둠.
            rule_tag_ids = [tag_ids[name] for name, rule in MOOD_TAGS if rule and name in tag_ids]
            Track.tags.through.objects.filter(track__source=Track.Source.KAGGLE, tag_id__in=rule_tag_ids).delete()
            Track.tags.through.objects.bulk_create(links, ignore_conflicts=True, batch_size=500)

        created = Track.objects.filter(source=Track.Source.KAGGLE).count() - before
        tagged = len({link.track_id for link in links})
        self.stdout.write(self.style.SUCCESS(
            f'저장: 추가 {created:,}곡, 갱신 {len(tracks) - created:,}곡, 가수 {len({t["artist"] for t in tracks}):,}명'))
        self.stdout.write(f'분위기 태그가 1개 이상인 곡: {tagged:,} ({tagged / len(tracks):.0%})')
        self.stdout.write('태그별 곡 수: ' + ', '.join(f'{n} {c:,}' for n, c in counts.most_common()))
