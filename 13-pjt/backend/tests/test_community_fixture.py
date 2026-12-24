import gzip
import json
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from rest_framework.test import APITestCase

from apps.community.models import Comment, Playlist
from apps.music.models import Artist, Tag, Track

APPS = Path(settings.BASE_DIR) / 'apps'


class CommunityFixtureTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        rows = json.loads((APPS / 'community/fixtures/community.json').read_text(encoding='utf-8'))
        cls.track_ids = {row['fields']['track'] for row in rows if row['model'] == 'community.playlisttrack'}
        cls.tag_ids = {pk for row in rows if row['model'] == 'community.playlist' for pk in row['fields']['mood_tags']}
        with gzip.open(APPS / 'music/fixtures/tracks.json.gz', 'rt', encoding='utf-8') as file:
            cls.music = {(row['model'], row['pk']): row['fields'] for row in json.load(file)}

    def test_loads_on_top_of_tracks_without_touching_existing_users(self):
        me = get_user_model().objects.create_user(username='me')
        artist = Artist.objects.create(name='A')
        for pk in self.track_ids:
            self.assertTrue(self.music['music.track', pk]['preview_url'])
            Track.objects.create(pk=pk, title=self.music['music.track', pk]['title'], artist=artist)
        for pk in self.tag_ids:  # migration이 만든 태그 번호가 곡 데이터와 같은지
            self.assertEqual(Tag.objects.get(pk=pk).name, self.music['music.tag', pk]['name'])
        for _ in range(2):  # 다시 넣어도 늘어나지 않음
            call_command('loaddata', 'community', verbosity=0)
        self.assertEqual((Playlist.objects.count(), Comment.objects.count(), get_user_model().objects.count()), (3, 4, 4))
        me.refresh_from_db()
        self.assertEqual(me.username, 'me')
        found = self.client.get('/api/v1/playlists/').data['results']
        self.assertEqual({p['title']: p['like_count'] for p in found},
                         {'당직실 졸음 퇴치반': 2, '비 오는 날 책상 앞': 1, '졌지만 다시 일어나기': 2})
        detail = self.client.get('/api/v1/playlists/9001/').data
        self.assertEqual((len(detail['tracks']), detail['comments'][0]['user']), (5, '샘플 사용자 2'))
        self.assertFalse(self.client.login(username='community_sample_1', password='!'))
