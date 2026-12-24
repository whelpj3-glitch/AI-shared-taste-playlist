import io
import json
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework.test import APITestCase

from apps.community.models import Playlist
from apps.groups.models import Group, GroupMember, SeedTrack
from apps.music.models import Artist, Track
from apps.music.moods import MOOD_TAG_NAMES
from apps.recommendations import ai, duo, group

GMS = {'GMS_API_KEY': 'test-key', 'GMS_BASE_URL': 'https://gms.test/v1', 'GMS_MODEL': 'test-model'}


@override_settings(GMS_API_KEY='', GMS_BASE_URL='', GMS_MODEL='')
class GroupRecommendTests(APITestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user(username='alice')
        self.client.force_authenticate(self.owner)
        for n in range(30):
            for i in range(2):
                self.track(f'Song {n}-{i}', f'Artist {n}', .1 + .8 * n / 30)

    def track(self, title, artist, level, **extra):
        values = {
            'energy': level, 'valence': level, 'tempo': 200 * level,
            'danceability': level, 'acousticness': 1 - level, 'instrumentalness': 0,
            'speechiness': 0, 'loudness': -30 * (1 - level), 'popularity': 50, 'genre': 'pop',
        }
        return Track.objects.create(title=title, artist=Artist.objects.get_or_create(name=artist)[0], **{**values, **extra})

    def test_removed_duo_endpoints_return_404(self):
        for endpoint in ('duo/', 'duo/playlist/'):
            with self.subTest(endpoint=endpoint):
                self.assertEqual(self.client.post(f'/api/v1/recommendations/{endpoint}', {}, format='json').status_code, 404)

    def test_every_mood_tag_has_target_and_keyword(self):
        self.assertEqual(set(duo.MOOD_TARGETS), set(MOOD_TAG_NAMES))
        self.assertEqual(set(duo.MOOD_KEYWORDS), set(MOOD_TAG_NAMES))

    @override_settings(**GMS)
    def test_key_is_not_logged(self):
        with patch('apps.recommendations.ai.urlopen', side_effect=TimeoutError()), self.assertLogs('apps.recommendations.ai') as logs:
            ai.mood_tags(['밤'], user=None)
        self.assertNotIn('test-key', ' '.join(logs.output))

    def room(self, *levels):
        group = Group.objects.create(name='Room', owner=self.owner)
        self.users, self.seeds = [], []
        for n, level in enumerate(levels):
            user = self.owner if n == 0 else get_user_model().objects.create_user(username=f'user{n}', nickname=f'멤버{n}')
            tracks = [self.track(f'Seed {n}-{i}', f'Seed Artist {n}-{i}', level) for i in range(3)]
            member = GroupMember.objects.create(group=group, user=user)
            SeedTrack.objects.bulk_create([SeedTrack(member=member, track=t) for t in tracks])
            self.users.append(user)
            self.seeds += tracks
        return f'/api/v1/groups/{group.pk}/recommendations/'

    def ask_group(self, url, **body):
        return self.client.post(url, body, format='json')

    def test_saves_twenty_songs_reflecting_both_members(self):
        response = self.ask_group(self.room(.2, .8), mood_text='산책')
        self.assertEqual(response.status_code, 201)
        data = response.data
        ids = [t['track']['id'] for t in data['tracks']]
        self.assertEqual(len(set(ids)), 20)
        self.assertFalse({t.pk for t in self.seeds} & set(ids))
        artists = [t['track']['artist'] for t in data['tracks']]
        self.assertLessEqual(max(artists.count(a) for a in artists), 2)
        calm, loud = [[t['track']['energy'] for t in data['tracks'] if t['contributors'] == [u.pk]] for u in self.users]
        self.assertLess(sum(calm) / len(calm), sum(loud) / len(loud))
        self.assertTrue(data['fallback'])
        self.assertGreater(min(m['ratio'] for m in data['member_ratio']), .3)
        playlist = Playlist.objects.get(pk=data['playlist_id'])
        self.assertFalse(playlist.is_public)
        self.assertEqual(playlist.mood_text, '산책')
        self.assertEqual([e.contributors for e in playlist.entries.all()], [t['contributors'] for t in data['tracks']])
        detail = self.client.get(f'/api/v1/playlists/{playlist.pk}/').data
        self.assertEqual(detail['member_ratio'], data['member_ratio'])
        self.client.force_authenticate(self.users[1])
        self.assertEqual(self.client.get(f'/api/v1/playlists/{playlist.pk}/').status_code, 200)

    def test_six_members_each_get_at_least_three_songs(self):
        data = self.ask_group(self.room(.1, .25, .4, .55, .7, .9), tags=['산책']).data
        for user in self.users:
            self.assertGreaterEqual(sum(user.pk in t['contributors'] for t in data['tracks']), 3)
        self.assertEqual({m['user_id'] for m in data['member_ratio']}, {u.pk for u in self.users})
        self.assertAlmostEqual(sum(m['ratio'] for m in data['member_ratio']), 1)

    def test_solo_saves_private_playlist_without_group(self):
        seeds = [self.track(f'Solo seed {i}', f'Solo artist {i}', .5).pk for i in range(3)]
        response = self.ask_group('/api/v1/recommendations/solo/', track_ids=seeds, tags=['산책'])
        self.assertEqual(response.status_code, 201)
        data = response.data
        ids = {entry['track']['id'] for entry in data['tracks']}
        self.assertEqual(len(ids), 20)
        self.assertFalse(set(seeds) & ids)
        self.assertTrue(all(entry['contributors'] == [self.owner.pk] for entry in data['tracks']))
        playlist = Playlist.objects.get(pk=data['playlist_id'])
        self.assertIsNone(playlist.group_id)
        self.assertEqual(playlist.owner_id, self.owner.pk)
        self.assertFalse(playlist.is_public)
        self.assertFalse(Group.objects.exists())
        mine = self.client.get('/api/v1/playlists/mine/').data['results']
        self.assertIn(playlist.pk, [item['id'] for item in mine])

    def test_one_song_each_is_enough_but_none_is_not(self):
        url = self.room(.2, .8)
        for user in self.users:
            member = GroupMember.objects.get(user=user)
            member.seeds.exclude(pk=member.seeds.first().pk).delete()
        response = self.ask_group(url, tags=['산책'])
        self.assertEqual(response.status_code, 201)
        used = {pk for entry in response.data['tracks'] for pk in entry['contributors']}
        self.assertEqual(used, {user.pk for user in self.users})
        people = [{'track_ids': [self.seeds[0].pk], 'tags': ['산책']}, {'track_ids': [self.seeds[3].pk]}]
        self.assertEqual(self.ask_group(f'{url}local/', people=people).status_code, 201)
        people[1]['track_ids'] = []
        self.assertEqual(self.ask_group(f'{url}local/', people=people).status_code, 400)
        GroupMember.objects.get(user=self.users[1]).seeds.all().delete()
        self.assertEqual(self.ask_group(url, tags=['산책']).status_code, 400)

    def test_solo_requires_auth_distinct_seeds_and_mood(self):
        seeds = [self.track(f'Solo seed {i}', f'Solo artist {i}', .5).pk for i in range(3)]
        url = '/api/v1/recommendations/solo/'
        self.assertEqual(self.ask_group(url, track_ids=seeds[:2], tags=['산책']).status_code, 400)
        self.assertEqual(self.ask_group(url, track_ids=[seeds[0]] * 3, tags=['산책']).status_code, 400)
        self.assertEqual(self.ask_group(url, track_ids=seeds).status_code, 400)
        self.assertEqual(self.ask_group(self.room(.5), tags=['산책']).status_code, 400)
        self.client.force_authenticate(user=None)
        self.assertEqual(self.ask_group(url, track_ids=seeds, tags=['산책']).status_code, 401)
        self.assertFalse(Playlist.objects.exists())

    def test_local_group_uses_separate_participants_without_creating_members(self):
        room = self.room(.5)
        extra = [self.track(f'Guest seed {i}', f'Guest artist {i}', .8).pk for i in range(3)]
        people = [
            {'track_ids': [track.pk for track in self.seeds], 'tags': ['잔잔']},
            {'track_ids': extra, 'tags': ['신남']},
        ]
        url = room + 'local/'
        self.assertEqual(self.ask_group(url, people=people[:1]).status_code, 400)
        response = self.ask_group(url, people=people)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(len(response.data['tracks']), 20)
        self.assertEqual(response.data['mood_tags'], ['잔잔', '신남'])
        self.assertEqual(len(response.data['member_ratio']), 2)
        playlist = Playlist.objects.get(pk=response.data['playlist_id'])
        self.assertFalse(playlist.is_public)
        self.assertEqual(playlist.group.members.count(), 1)
        self.assertEqual(SeedTrack.objects.count(), 3)
        self.assertEqual(self.ask_group(room, tags=['잔잔']).status_code, 400)

    def test_shared_solo_accepts_one_two_and_six_people(self):
        seed_ids = [self.track(f'Shared seed {i}', f'Shared artist {i}', .35).pk for i in range(3)]
        people = [{'name': '나', 'track_ids': seed_ids}, {'name': '', 'track_ids': seed_ids}]
        people.extend({'name': f'동료 {n}', 'track_ids': seed_ids} for n in range(2, 6))
        user_count = get_user_model().objects.count()
        for size in (1, 2, 6):
            with self.subTest(size=size):
                response = self.ask_group('/api/v1/recommendations/solo/', people=people[:size], tags=['산책'])
                self.assertEqual(response.status_code, 201)
                entries = response.data['tracks']
                self.assertEqual(len({entry['track']['id'] for entry in entries}), 20)
                self.assertTrue(all(entry['reason'] for entry in entries))
                self.assertTrue(all(set(entry['contributors']) <= {self.owner.pk} for entry in entries))
                if size > 1:
                    expected = ['나', '친구 1', *[f'동료 {n}' for n in range(2, size)]]
                    for name in expected:
                        self.assertGreaterEqual(sum(name in entry['taste_names'] for entry in entries), 3)
                else:
                    self.assertNotIn('taste_names', entries[0])
                playlist = Playlist.objects.get(pk=response.data['playlist_id'])
                self.assertEqual(playlist.owner_id, self.owner.pk)
                self.assertIsNone(playlist.group_id)
                self.assertFalse(playlist.is_public)
                self.assertEqual(
                    [entry.contributors for entry in playlist.entries.all()],
                    [entry['contributors'] for entry in entries],
                )
        self.assertEqual(get_user_model().objects.count(), user_count)
        self.assertFalse(GroupMember.objects.exists())

    def test_solo_accepts_situation_without_seeds_or_tags(self):
        for text, tag in (
            ('야간 당직 서는 중인데 플레이리스트 좀 추천해줘', '집중'),
            ('맨유 아스날한테 3대2로 졌는데 노래 추천 좀', '위로'),
            ('정리할 사진이 한가득이라 노래 추천 좀', '감성'),
        ):
            with self.subTest(text=text):
                response = self.ask_group('/api/v1/recommendations/solo/', mood_text=text)
                self.assertEqual(response.status_code, 201)
                self.assertIn(tag, response.data['mood_tags'])
                self.assertIn(len(response.data['tracks']), range(5, 21))
                self.assertTrue(all(not item['contributors'] for item in response.data['tracks']))
                playlist = Playlist.objects.get(pk=response.data['playlist_id'])
                self.assertEqual(playlist.owner_id, self.owner.pk)
                self.assertEqual(playlist.mood_text, text)
                self.assertFalse(playlist.is_public)

    def test_solo_situation_allows_partial_seeds_and_empty_participant(self):
        seed = self.track('Partial seed', 'Partial seed artist', .4)
        people = [{'track_ids': [seed.pk]}, {'name': '친구'}]
        response = self.ask_group('/api/v1/recommendations/solo/', people=people, mood_text='야간 당직')
        self.assertEqual(response.status_code, 201)
        entries = response.data['tracks']
        self.assertEqual(len(entries), 20)
        self.assertNotIn(seed.pk, [entry['track']['id'] for entry in entries])
        self.assertTrue(any(entry['contributors'] == [self.owner.pk] for entry in entries))
        self.assertTrue(all('친구' not in entry['taste_names'] for entry in entries))
        self.assertEqual(self.ask_group('/api/v1/recommendations/solo/', mood_text='  ').status_code, 400)

    def test_shared_solo_rejects_bad_counts_duplicates_and_missing_mood(self):
        seeds = [self.track(f'Invalid seed {i}', f'Invalid artist {i}', .5).pk for i in range(6)]
        invited = {'track_ids': seeds[:3]}
        invalid_people = [
            [], [invited] * 7,
            [invited, {'track_ids': seeds[:2]}],
            [invited, {'track_ids': seeds}],
            [invited, {'track_ids': [seeds[0]] * 3}],
        ]
        url = '/api/v1/recommendations/solo/'
        for people in invalid_people:
            with self.subTest(people=people):
                self.assertEqual(self.ask_group(url, people=people, tags=['산책']).status_code, 400)
        self.assertEqual(self.ask_group(url, people=[invited, invited]).status_code, 400)
        self.assertFalse(Playlist.objects.exists())

    def test_mood_changes_result(self):
        url = self.room(.5, .5)
        level = lambda tag: sum(t['track']['energy'] for t in self.ask_group(url, tags=[tag]).data['tracks'])
        self.assertLess(level('잔잔'), level('신남'))

    @patch('apps.recommendations.group.MIN_SONGS', 20)  # 곡 수를 같게 맞춰 비교
    def test_similarity_changes_how_close_songs_are_to_seeds(self):
        url = self.room(.9, .9)
        def distance(**body):
            data = self.ask_group(url, tags=['잔잔'], **body).data
            return sum(abs(t['track']['energy'] - .9) for t in data['tracks'])
        self.assertLessEqual(distance(similarity=100), distance(similarity=50))
        self.assertLess(distance(similarity=50), distance(similarity=0))
        self.assertEqual(distance(similarity=50), distance())
        self.assertEqual(self.ask_group(url, tags=['잔잔'], similarity=101).status_code, 400)

    def test_recommends_only_fitting_songs_but_at_least_five(self):
        Track.objects.all().delete()
        for n in range(30):
            self.track(f'Far {n}', f'Far Artist {n}', .1)
        near = [self.track(f'Near {n}', f'Near Artist {n}', .8) for n in range(8)]
        target = {'energy': .8, 'valence': .8}
        def titles(people=1):
            return [e['track'].title for e in group.playlist([(target, set())] * people, target, [])]
        self.assertEqual(sorted(titles()), [f'Near {n}' for n in range(8)])
        self.assertEqual(sorted(titles(3)), [f'Near {n}' for n in range(8)])
        Track.objects.filter(pk__in=[t.pk for t in near[2:]]).delete()
        self.assertEqual((sorted(titles()[:2]), len(titles())), (['Near 0', 'Near 1'], 5))

    def test_unknown_mood_or_too_few_songs_saves_nothing(self):
        url = self.room(.2, .8)
        self.assertEqual(self.ask_group(url, mood_text='ㅁㄴㅇ').status_code, 400)
        self.assertEqual(self.ask_group(url, mood_text='ㅁㄴㅇ', tags=['신남']).status_code, 201)
        Playlist.objects.all().delete()
        with patch('apps.recommendations.duo.score_tracks', return_value=[]):
            self.assertEqual(self.ask_group(url, tags=['신남']).status_code, 400)
        self.assertFalse(Playlist.objects.exists())

    @override_settings(**GMS)
    def test_ai_request_has_no_member_identity(self):
        url, sent = self.room(.2, .8), []

        def reply(request, timeout):
            data = json.loads(json.loads(request.data)['input'])
            sent.append(request.data.decode())
            result = {'results': [['산책']]} if 'texts' in data else {
                'reasons': [{'track_id': t['track_id'], 'reason': 'AI 이유'} for t in data['tracks']]}
            return io.BytesIO(json.dumps({'output': [{'type': 'message', 'content': [{'text': json.dumps(result)}]}]}).encode())

        with patch('apps.recommendations.ai.urlopen', side_effect=reply):
            data = self.ask_group(url, mood_text='점심 먹고 한 바퀴').data
        self.assertFalse(data['fallback'])
        self.assertEqual({t['reason'] for t in data['tracks']}, {'AI 이유'})
        self.assertEqual(len(sent), 2)
        for body in sent:
            text = json.dumps(json.loads(json.loads(body)['input']), ensure_ascii=False)
            self.assertNotIn('멤버1', text)
            self.assertNotIn('alice', text)
            self.assertNotIn('user_id', text)
