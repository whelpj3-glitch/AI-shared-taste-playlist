from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.music.integrations.client import IntegrationError
from apps.music.integrations.jamendo import MAX_LIMIT, fetch_tracks
from apps.music.models import Artist, Track


class Command(BaseCommand):
    help = 'Jamendo 곡을 DB에 저장합니다. 같은 곡은 새로 만들지 않고 갱신합니다.'

    def add_arguments(self, parser):
        parser.add_argument('--tags', default='', help='예: "chill" 또는 "rock+happy"')
        parser.add_argument('--search', default='', help='곡·아티스트 검색어')
        parser.add_argument('--limit', type=int, default=50, help=f'1~{MAX_LIMIT}')
        parser.add_argument('--offset', type=int, default=0)

    def handle(self, *args, **options):
        if not 1 <= options['limit'] <= MAX_LIMIT or options['offset'] < 0:
            raise CommandError(f'limit은 1~{MAX_LIMIT}, offset은 0 이상이어야 합니다.')
        try:
            items = fetch_tracks(**{k: options[k] for k in ('tags', 'search', 'limit', 'offset')})
        except IntegrationError as error:
            raise CommandError(str(error)) from None
        created = 0
        with transaction.atomic():
            for item in items:
                artist, _ = Artist.objects.get_or_create(name=item.pop('artist')[:200])
                external_id = item.pop('external_id')
                item.update(artist=artist, title=item['title'][:200], album=item['album'][:200], genre=item['genre'][:50])
                _, is_new = Track.objects.update_or_create(source=Track.Source.JAMENDO, external_id=external_id, defaults=item)
                created += is_new
        self.stdout.write(self.style.SUCCESS(f'Jamendo: 추가 {created}곡, 갱신 {len(items) - created}곡'))
