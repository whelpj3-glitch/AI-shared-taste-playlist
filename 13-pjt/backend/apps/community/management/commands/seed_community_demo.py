from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.music.models import Tag, Track
from ...models import Comment, Playlist
from ...services import save_recommendation


class Command(BaseCommand):
    help = '로컬 커뮤니티 확인용 샘플 플레이리스트, 댓글, 좋아요를 추가합니다.'

    @transaction.atomic
    def handle(self, *args, **options):
        tracks = list(Track.objects.filter(album='Skeleton Demo', artist__name='Demo Artist')[:9])
        if len(tracks) < 9:
            raise CommandError('샘플 곡이 필요합니다. 새 로컬 DB에서 manage.py loaddata demo를 먼저 실행하세요.')

        owner, _ = get_user_model().objects.get_or_create(
            username='__community_demo__',
            defaults={'nickname': '커뮤니티 데모', 'is_active': False, 'password': make_password(None)},
        )
        if owner.is_active or owner.has_usable_password():
            raise CommandError('샘플 계정 이름이 이미 사용 중입니다.')

        samples = [
            ('[샘플] 퇴근길 드라이브', '드라이브', '가볍게 달리며 듣기 좋은 데모 곡입니다.'),
            ('[샘플] 조용한 오후', '차분', '차분한 오후를 떠올리며 고른 데모 곡입니다.'),
            ('[샘플] 늦은 밤 산책', '몽환', '밤 산책 분위기를 보여주는 데모 곡입니다.'),
        ]
        created = 0
        for index, (title, tag, reason) in enumerate(samples):
            if Playlist.objects.filter(owner=owner, title=title).exists():
                continue
            playlist = save_recommendation(
                owner=owner, group_id=None, title=title, mood_text='화면 확인용 샘플',
                tag_ids=list(Tag.objects.filter(name=tag).values_list('pk', flat=True)),
                entries=[{'track_id': track.pk, 'reason': reason} for track in tracks[index * 3:index * 3 + 3]],
            )
            playlist.is_public = True
            playlist.save(update_fields=['is_public'])
            Comment.objects.create(playlist=playlist, user=owner, content='댓글 표시를 확인하는 샘플입니다.')
            if index == 0:
                playlist.like_users.add(owner)
            created += 1

        self.stdout.write(self.style.SUCCESS(f'커뮤니티 샘플 플레이리스트 {created}개 추가'))
