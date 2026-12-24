import json
from io import BytesIO
from threading import Event
from time import monotonic
from unittest.mock import patch
from urllib.error import HTTPError

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, override_settings
from rest_framework.test import APITestCase

from apps.community.models import Playlist
from apps.music import catalog
from apps.music.integrations.client import IntegrationError
from apps.music.integrations.genius import find_track
from apps.music.models import Artist, Track
from apps.recommendations import ai, tuning
from apps.recommendations.ai import AIError
from apps.recommendations.models import AILog

URL = '/api/v1/recommendations/solo/'
TEXT = '날씨 흐린데 공부해야 하네'


@override_settings(GMS_API_KEY='k', GMS_BASE_URL='https://gms.test', GMS_MODEL='m', GENIUS_ACCESS_TOKEN='t')
class SituationTests(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='u', nickname='나')
        self.client.force_authenticate(self.user)
        self.tracks = [self.track(f'Song {n}', f'Artist {n}') for n in range(30)]
        self.ai = self.mock('apps.recommendations.ai.chat_json')
        self.genius = self.mock('apps.music.catalog.genius.find_track', return_value=None)
        self.itunes = self.mock('apps.music.catalog.itunes.find_track', return_value=None)

    def mock(self, target, **kwargs):
        patcher = patch(target, **kwargs)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def track(self, title, artist, **extra):
        values = {'energy': .5, 'valence': .5, 'tempo': 100, 'popularity': 50, 'preview_url': 'https://example.com/p.m4a', **extra}
        return Track.objects.create(title=title, artist=Artist.objects.get_or_create(name=artist)[0], **values)

    def answer(self, songs, rows=None):
        rows = rows or [{'title': t, 'artist': a, 'why': f'{t} 이유', 'for': [1]} for t, a in songs]
        self.ai.return_value = ({'need': '응원이 필요하시네요.', 'name': '흐림 뒤 합격', 'mood': ['집중', '없는태그'], 'songs': rows}, 9)

    def ours(self, count, start=0):
        return [(f'Song {n}', f'Artist {n}') for n in range(start, start + count)]

    def ask(self, **body):
        return self.client.post(URL, {'mood_text': TEXT, **body}, format='json')

    def test_shows_only_fitting_songs_without_filling_to_twenty(self):
        self.answer([*self.ours(7), ('Made Up', 'Nobody')])
        response = self.ask()
        self.assertEqual(response.status_code, 201)
        data = response.data
        self.assertEqual([t['track']['title'] for t in data['tracks']], [f'Song {n}' for n in range(7)])
        self.assertEqual((data['title'], data['understood'], data['mood_tags'], data['fallback']),
                         ('흐림 뒤 합격', '응원이 필요하시네요.', ['집중'], False))
        playlist = Playlist.objects.get(pk=data['playlist_id'])
        self.assertEqual((playlist.entries.count(), playlist.mood_text, playlist.is_public), (7, TEXT, False))
        self.assertEqual(data['tracks'][0]['contributors'], [])

    def test_stops_at_twenty_and_two_per_artist(self):
        for n in range(3):
            self.track(f'Same {n}', 'Same Artist')
        self.answer([*[(f'Same {n}', 'Same Artist') for n in range(3)], *self.ours(24)])
        titles = [t['track']['title'] for t in self.ask().data['tracks']]
        self.assertEqual(len(titles), 20)
        self.assertEqual(titles[:3], ['Same 0', 'Same 1', 'Song 0'])

    def test_falls_back_when_ai_fails_or_too_few_songs_exist(self):
        self.answer([*self.ours(4), ('Made Up', 'Nobody')])
        data = self.ask().data
        self.assertEqual(data['understood'], '')
        self.assertIn(len(data['tracks']), range(5, 21))
        self.ai.reset_mock()
        self.ai.side_effect = AIError('연결 실패')
        data = self.ask(direction='cheer').data
        self.assertEqual(data['understood'], '')
        self.assertIn(len(data['tracks']), range(5, 21))
        self.assertEqual(self.ai.call_count, 1)  # 실패한 뒤 AI를 또 기다리지 않음

    def test_adds_real_song_found_on_genius(self):
        self.answer([('챔피언 (Champion)', 'PSY (싸이)'), *self.ours(5)])
        self.genius.return_value = {'genius_id': 9, 'title': '챔피언 (Champion)', 'artist': 'PSY (싸이)',
                                    'genius_url': 'https://genius.com/9', 'cover_url': ''}
        self.itunes.return_value = {'preview_url': 'https://example.com/new.m4a', 'cover_url': '', 'album': 'x', 'genre': 'Pop'}
        first = self.ask().data['tracks'][0]['track']
        self.assertEqual((first['title'], first['genre'], first['source'], first['preview_url']),
                         ('챔피언 (Champion)', 'k-pop', 'genius', 'https://example.com/new.m4a'))
        self.assertIsNone(first['energy'])
        self.genius.side_effect = IntegrationError('Genius 응답 오류 500')
        self.assertEqual(len(self.ask(direction='funny').data['tracks']), 6)  # 이미 추가된 곡은 다시 찾지 않음

    def test_fills_missing_preview_of_recommended_song(self):
        quiet = self.track('Quiet', 'Quiet Artist', preview_url='')
        self.answer([('Quiet', 'Quiet Artist'), *self.ours(5)])
        self.itunes.return_value = {'preview_url': 'https://example.com/q.m4a', 'cover_url': 'https://example.com/q.jpg'}
        self.assertEqual(self.ask().data['tracks'][0]['track']['preview_url'], 'https://example.com/q.m4a')
        quiet.refresh_from_db()
        self.assertEqual(quiet.cover_url, 'https://example.com/q.jpg')

    def test_people_tastes_are_reflected_without_sending_names(self):
        rows = [{'title': t, 'artist': a, 'why': '이유', 'for': [n % 2 + 1]} for n, (t, a) in enumerate(self.ours(8, start=6))]
        self.answer([], rows)
        people = [{'track_ids': [self.tracks[0].pk]}, {'name': '비밀이름', 'track_ids': [self.tracks[1].pk]}]
        data = self.client.post(URL, {'mood_text': TEXT, 'people': people, 'direction': 'lively'}, format='json').data
        self.assertEqual([t['taste_names'] for t in data['tracks'][:2]], [['나'], ['비밀이름']])
        self.assertEqual([t['contributors'] for t in data['tracks'][:2]], [[self.user.pk], []])
        sent = self.ai.call_args.args[1]
        self.assertNotIn('비밀이름', str(sent))
        self.assertEqual(sent['members'], [['Song 0 - Artist 0'], ['Song 1 - Artist 1']])
        self.assertIn('신나', sent['direction'])

    def test_picked_song_is_not_recommended_again(self):
        self.answer(self.ours(8))
        data = self.ask(track_ids=[self.tracks[0].pk]).data
        self.assertNotIn('Song 0', [t['track']['title'] for t in data['tracks']])
        self.assertTrue(all(t['contributors'] == [self.user.pk] for t in data['tracks']))

    def test_tuning_is_sent_to_ai_only_when_it_means_something(self):
        self.answer(self.ours(8))
        def sent(**body):
            self.assertEqual(self.ask(**body).status_code, 201)
            return self.ai.call_args.args[1]['tuning']
        self.assertEqual(sent(), [])
        self.assertEqual(sent(similarity=100, situation=0), [tuning.SITUATION[0]])  # 담은 곡이 없으면 유사도는 뜻이 없음
        self.assertEqual(sent(similarity=100, situation=100, track_ids=[self.tracks[0].pk]),
                         [tuning.SIMILARITY[4], tuning.SITUATION[4]])

    def test_thinks_longer_only_when_titles_must_match(self):
        self.answer(self.ours(8))
        for situation, effort in ((0, 'low'), (50, 'low'), (62, 'low'), (63, ''), (100, '')):
            with self.subTest(situation=situation):
                AILog.objects.all().delete()
                self.ask(situation=situation)
                self.assertEqual(self.ai.call_args.kwargs['effort'], effort)

    def test_slow_lookup_is_skipped(self):
        self.answer([*self.ours(6), ('Slow', 'Nobody')])
        release = Event()
        self.addCleanup(release.set)
        self.genius.side_effect = lambda *args: release.wait(10) and None
        with patch.object(catalog, 'LOOKUP_SECONDS', .05):
            started = monotonic()
            self.assertEqual(len(self.ask().data['tracks']), 6)
        self.assertLess(monotonic() - started, 5)

    def test_rejects_tuning_out_of_range(self):
        for body in ({'situation': 101}, {'similarity': -1}, {'situation': 'rain'}):
            with self.subTest(body=body):
                self.assertEqual(self.ask(**body).status_code, 400)

    def test_situation_changes_popularity_without_ai(self):
        self.ai.side_effect = AIError('x')
        for n in range(30):  # 분위기에는 조금 덜 맞지만 인기 있는 곡
            self.track(f'Hit {n}', f'Hit Artist {n}', energy=.4, valence=.28, popularity=100)
            self.track(f'Fit {n}', f'Fit Artist {n}', energy=.28, valence=.15, popularity=0)
        def popularity(**body):
            tracks = Track.objects.filter(pk__in=[t['track']['id'] for t in self.ask(mood_text='우울하다', **body).data['tracks']])
            return sum(t.popularity for t in tracks) / len(tracks)
        self.assertGreater(popularity(situation=0), popularity(situation=100))
        self.assertEqual(popularity(situation=50), popularity())

    def test_rejects_unknown_direction_and_tag_only_keeps_old_way(self):
        self.assertEqual(self.ask(direction='loud').status_code, 400)
        self.ai.side_effect = AIError('x')
        response = self.client.post(URL, {'track_ids': [t.pk for t in self.tracks[:3]], 'tags': ['산책']}, format='json')
        self.assertEqual((response.status_code, response.data['understood']), (201, ''))
        self.assertIn(len(response.data['tracks']), range(5, 21))

    def test_song_without_numbers_is_analyzed_when_used_as_seed(self):
        track = self.track('New', 'New Artist', energy=None, valence=None, tempo=None, source='genius', external_id='1')
        self.ai.return_value = ({'features': {'energy': .9, 'valence': .8, 'tempo': 120, 'danceability': .7, 'acousticness': .1,
                                              'instrumentalness': 0, 'speechiness': .1, 'loudness': -5}, 'tags': []}, 1)
        catalog.fill_features([track], user=self.user)
        track.refresh_from_db()
        self.assertEqual(track.energy, .9)
        self.assertIn('신남', [tag.name for tag in track.tags.all()])


@override_settings(GENIUS_ACCESS_TOKEN='t')
class FindTrackTests(APITestCase):
    @patch('apps.music.integrations.genius.get_json')
    def test_searches_short_name_first(self, request):
        def reply(url, params, **kwargs):
            hit = {'type': 'song', 'result': {'id': 1, 'title': 'LOSER', 'primary_artist': {'name': 'BIGBANG'}, 'url': 'https://genius.com/1'}}
            return {'response': {'hits': [hit] if params['q'] == 'BIGBANG LOSER' else []}}
        request.side_effect = reply
        self.assertEqual(find_track('LOSER', 'BIGBANG (빅뱅)')['genius_id'], 1)
        self.assertEqual(request.call_count, 1)


@override_settings(GMS_API_KEY='k', GMS_BASE_URL='https://gms.test', GMS_MODEL='m')
class EffortTests(SimpleTestCase):
    def test_retries_without_effort_when_model_rejects_it(self):
        sent = []

        def reply(request, timeout):
            sent.append(json.loads(request.data).get('reasoning'))
            if sent[-1]:
                raise HTTPError(request.full_url, 400, 'bad', None, None)
            return BytesIO(json.dumps({'output': [{'type': 'message', 'content': [{'text': '{"a": 1}'}]}]}).encode())
        with patch('apps.recommendations.ai.urlopen', side_effect=reply):
            self.assertEqual(ai.chat_json('s', {}, timeout=1, effort='low'), ({'a': 1}, 0))
        self.assertEqual(sent, [{'effort': 'low'}, None])
