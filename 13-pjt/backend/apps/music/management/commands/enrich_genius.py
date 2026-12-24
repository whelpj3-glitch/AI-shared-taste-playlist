import math
import time

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.db.models import F, Q

from apps.music.integrations.client import IntegrationError
from apps.music.integrations.genius import find_track
from apps.music.models import Track


class Command(BaseCommand):
    help = '기존 곡을 Genius에서 찾아 곡 링크와 비어 있는 커버를 채웁니다.'

    def add_arguments(self, parser):
        parser.add_argument('--query', default='', help='곡명 또는 가수로 조회 대상을 좁힙니다.')
        parser.add_argument('--limit', type=int, default=20, help='이번에 조회할 곡 수')
        parser.add_argument('--offset', type=int, default=0, help='다음 실행 시 건너뛸 곡 수')
        parser.add_argument('--delay', type=float, default=1.0, help='요청 사이 대기 시간(초)')

    def handle(self, *args, query, limit, offset, delay, **options):
        if not settings.GENIUS_ACCESS_TOKEN:
            raise CommandError('backend/.env에 GENIUS_ACCESS_TOKEN을 설정하세요.')
        if limit < 1 or offset < 0 or not math.isfinite(delay) or delay < 0:
            raise CommandError('limit은 1 이상, offset과 delay는 0 이상이어야 합니다.')

        candidates = Track.objects.select_related('artist').filter(genius_url='')
        query = query.strip()
        if query:
            candidates = candidates.filter(Q(title__icontains=query) | Q(artist__name__icontains=query))
        else:
            candidates = candidates.exclude(source='')
        tracks = list(candidates.order_by(F('popularity').desc(nulls_last=True), 'pk')[offset:offset + limit])
        filled = 0
        next_offset = offset
        for index, track in enumerate(tracks):
            if index and delay:
                time.sleep(delay)
            try:
                found = find_track(track.title, track.artist.name)
            except IntegrationError as error:
                raise CommandError(f'{error}. {filled}곡 저장됨. 이어서 실행할 때 --offset {next_offset}를 사용하세요.') from None
            if not found:
                next_offset += 1
                continue

            # 기존 URL과 다른 보강 작업이 먼저 저장한 커버를 유지합니다.
            with transaction.atomic():
                updated = Track.objects.filter(pk=track.pk, genius_url='').update(genius_url=found['genius_url'])
                if updated and found['cover_url']:
                    Track.objects.filter(pk=track.pk, cover_url='').update(cover_url=found['cover_url'])
            filled += updated

        self.stdout.write(self.style.SUCCESS(
            f'Genius: {len(tracks)}곡 조회, {filled}곡 연결. 다음 실행: --offset {next_offset}'))
