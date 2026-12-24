import gzip
import json
import math
import time
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db.models import Case, URLField, Value, When

from apps.community.models import Playlist
from apps.music.integrations.client import IntegrationError
from apps.music.integrations.itunes import find_track
from apps.music.models import Track


FIXTURE = Path(__file__).resolve().parents[2] / 'fixtures' / 'tracks.json.gz'


class Command(BaseCommand):
    help = '곡 데이터 파일의 앨범 커버와 미리듣기를 기존 곡에 동기화합니다.'

    def add_arguments(self, parser):
        parser.add_argument('--playlist', type=int, help='지정한 플레이리스트의 빈 커버는 iTunes에서 추가로 조회')
        parser.add_argument('--delay', type=float, default=3.2, help='iTunes 요청 사이 대기 시간(초)')

    def handle(self, *args, playlist, delay, **options):
        if not math.isfinite(delay) or delay < 0:
            raise CommandError('delay는 0 이상이어야 합니다.')
        if playlist is not None and not Playlist.objects.filter(pk=playlist).exists():
            raise CommandError('플레이리스트가 없습니다.')

        with gzip.open(FIXTURE, 'rt', encoding='utf-8') as fixture:
            records = json.load(fixture)
        for field, label in (('cover_url', '커버'), ('preview_url', '미리듣기')):
            self.stdout.write(f'곡 데이터 파일에서 {label} {self.copy(records, field):,}개를 채웠습니다.')
        if playlist is None:
            return

        tracks = list(Track.objects.filter(playlist=playlist, cover_url='').select_related('artist'))
        fetched = 0
        for index, track in enumerate(tracks):
            if index and delay:
                time.sleep(delay)
            try:
                metadata = find_track(track.title, track.artist.name.split(', ', 1)[0])
            except IntegrationError as error:
                raise CommandError(f'{error}. iTunes 커버 {fetched}개는 저장했습니다.') from None
            if metadata and metadata['cover_url']:
                fetched += Track.objects.filter(pk=track.pk, cover_url='').update(cover_url=metadata['cover_url'][:500])
        self.stdout.write(f'플레이리스트: iTunes 커버 {fetched}개를 채웠습니다.')

    def copy(self, records, field):
        """비어 있는 곡에만 채우고 채운 곡 수를 돌려줌."""
        urls = {
            row['fields']['external_id']: row['fields'][field]
            for row in records
            if row['model'] == 'music.track' and row['fields'].get('source') == Track.Source.KAGGLE
            and row['fields'].get('external_id') and row['fields'].get(field)
        }
        missing = Track.objects.filter(source=Track.Source.KAGGLE, **{field: ''})
        ids, copied = list(urls), 0
        for start in range(0, len(ids), 200):
            batch = ids[start:start + 200]
            copied += missing.filter(external_id__in=batch).update(**{field: Case(
                *(When(external_id=key, then=Value(urls[key])) for key in batch),
                output_field=URLField(),
            )})
        return copied
