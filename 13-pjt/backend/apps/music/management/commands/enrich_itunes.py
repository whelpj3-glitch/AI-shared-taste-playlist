import time

from django.core.management.base import BaseCommand, CommandError
from django.db.models import F, Q

from apps.music.integrations.client import IntegrationError
from apps.music.integrations.itunes import find_track
from apps.music.models import Track


class Command(BaseCommand):
    help = ('커버나 미리듣기가 없는 곡을 인기 높은 순서로 iTunes에서 찾아 빈 값만 채웁니다. '
            '이미 있는 값은 덮어쓰지 않습니다.')

    def add_arguments(self, parser):
        parser.add_argument('--limit', type=int, default=20, help='이번에 조회할 곡 수')
        parser.add_argument('--min-popularity', type=int, default=0, help='이 인기도 이상인 곡만 (예: 70)')
        parser.add_argument('--offset', type=int, default=0, help='앞에서 건너뛸 곡 수 (이어서 실행할 때 출력된 값)')
        parser.add_argument('--country', default='US', help='스토어 국가 코드. KR은 음악 검색 결과가 없음 (2026-12 확인)')
        parser.add_argument('--delay', type=float, default=3.2, help='호출 간격(초). 분당 약 20회 제한')

    def handle(self, *args, **options):
        if options['limit'] < 1 or options['delay'] < 0 or options['offset'] < 0:
            raise CommandError('limit은 1 이상, delay·offset은 0 이상이어야 합니다.')
        candidates = Track.objects.select_related('artist').filter(Q(cover_url='') | Q(preview_url='')).exclude(
            source=Track.Source.JAMENDO)
        if options['min_popularity']:
            candidates = candidates.filter(popularity__gte=options['min_popularity'])
        candidates = candidates.order_by(F('popularity').desc(nulls_last=True), 'pk')
        offset = options['offset']
        tracks = list(candidates[offset:offset + options['limit']])
        filled = still_empty = 0
        for index, track in enumerate(tracks):
            if index:
                time.sleep(options['delay'])
            try:
                found = find_track(track.title, track.artist.name, country=options['country'])
            except IntegrationError as error:
                raise CommandError(f'{error}. {filled}곡은 저장됨. --offset {offset + still_empty} 로 이어서 실행하세요.') from None
            changed = []
            for field, value in (found or {}).items():
                value = value[:Track._meta.get_field(field).max_length]
                if value and not getattr(track, field):
                    setattr(track, field, value)
                    changed.append(field)
            if changed:
                track.save(update_fields=changed)
                filled += 1
            # 다 채운 곡은 다음 조회 대상에서 빠지므로, 아직 빈 곡 수만큼만 건너뛰면 이어짐
            still_empty += not (track.cover_url and track.preview_url)
        remaining = candidates.count() - offset - still_empty
        self.stdout.write(self.style.SUCCESS(
            f'iTunes: {len(tracks)}곡 조회, {filled}곡 보강. 남은 곡 {max(remaining, 0):,}. 이어서: --offset {offset + still_empty}'))
