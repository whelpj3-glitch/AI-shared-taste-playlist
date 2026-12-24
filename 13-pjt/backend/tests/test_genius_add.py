from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.authtoken.models import Token

from apps.music.integrations.client import IntegrationError
from apps.music.integrations.genius import search_tracks
from apps.music.models import Artist, Track
from apps.recommendations.ai import AIError

URL = '/api/v1/tracks/genius/'
SONG = {'response': {'song': {
    'id': 7, 'title': '밤편지\u200b (Through the\xa0Night)', 'primary_artist': {'name': 'IU (아이유)'}, 'album': {'name': 'Palette'},
    'release_date': '2017-03-24', 'url': 'https://genius.com/Iu-through-the-night-lyrics',
    'song_art_image_url': 'https://images.genius.com/cover.jpg',
}}}
ITUNES = {'cover_url': 'https://example.com/600.jpg', 'preview_url': 'https://example.com/p.m4a', 'album': 'x', 'genre': 'K-Pop'}
FEATURES = {'energy': .3, 'valence': .4, 'tempo': 80, 'danceability': .4, 'acousticness': .8,
            'instrumentalness': 0, 'speechiness': .04, 'loudness': -9}


@override_settings(GENIUS_ACCESS_TOKEN='t', GMS_API_KEY='k', GMS_BASE_URL='https://gms.test', GMS_MODEL='m')
class GeniusAddTests(TestCase):
    def setUp(self):
        cache.clear()
        token = Token.objects.create(user=get_user_model().objects.create_user(username='u'))
        self.auth = {'HTTP_AUTHORIZATION': f'Token {token.key}'}
        self.genius = self.mock('apps.music.integrations.genius.get_json', return_value=SONG)
        self.itunes = self.mock('apps.music.catalog.itunes.find_track', return_value=ITUNES)
        self.ai = self.mock('apps.recommendations.ai.chat_json',
                            return_value=({'features': FEATURES, 'tags': ['새벽', '없는태그']}, 10))

    def mock(self, target, **kwargs):
        patcher = patch(target, **kwargs)
        self.addCleanup(patcher.stop)
        return patcher.start()

    def add(self, genius_id=7, **extra):
        return self.client.post(URL, {'genius_id': genius_id}, content_type='application/json', **{**self.auth, **extra})

    def test_adds_song_usable_for_recommendation_once(self):
        response = self.add()
        self.assertEqual(response.status_code, 201)
        data = response.json()
        self.assertEqual((data['title'], data['artist'], data['genre'], data['source']),
                         ('밤편지 (Through the Night)', 'IU (아이유)', 'k-pop', 'genius'))
        self.assertEqual((data['energy'], data['preview_url'], data['cover_url']),
                         (.3, 'https://example.com/p.m4a', 'https://example.com/600.jpg'))
        self.assertIn('새벽', data['tags'])   # AI가 고른 태그
        self.assertIn('차분', data['tags'])   # 수치 규칙 태그
        again = self.add()
        self.assertEqual((again.status_code, again.json()['id']), (200, data['id']))
        self.assertEqual(self.ai.call_count, 1)

    def test_korean_song_is_kpop_whatever_itunes_says(self):
        self.itunes.return_value = {**ITUNES, 'genre': 'Hip-Hop/Rap'}
        cases = [('Fly', 'Epik High', 'ko', 'k-pop'), ('Eyes, Nose, Lips', 'EPIK HIGH (에픽하이)', 'en', 'k-pop'),
                 ('Lose Yourself', 'Eminem', 'en', 'hip-hop')]
        for number, (title, artist, language, genre) in enumerate(cases, 1):
            self.genius.return_value = {'response': {'song': {
                **SONG['response']['song'], 'title': title, 'primary_artist': {'name': artist}, 'language': language,
                'url': f'https://genius.com/{number}'}}}
            self.assertEqual(self.add(number).json()['genre'], genre, title)

    def test_uses_existing_track_and_artist(self):
        iu = Artist.objects.create(name='IU')
        wrong = Track.objects.create(title='Through the Night (Live)', artist=iu, energy=.1, valence=.1)
        created = self.add().json()
        self.assertNotEqual(created['id'], wrong.pk)
        self.assertEqual(created['artist'], 'IU')
        Track.objects.filter(pk=created['id']).delete()
        same = Track.objects.create(title='Through the Night', artist=iu, energy=.5, valence=.5)
        response = self.add()
        self.assertEqual((response.status_code, response.json()['id']), (200, same.pk))
        same.refresh_from_db()
        self.assertEqual((same.energy, same.genius_url), (.5, 'https://genius.com/Iu-through-the-night-lyrics'))

    def test_adds_without_preview_when_itunes_fails(self):
        self.itunes.side_effect = IntegrationError('iTunes 응답 오류 403')
        data = self.add().json()
        self.assertEqual((data['preview_url'], data['cover_url']), ('', 'https://images.genius.com/cover.jpg'))

    def test_does_not_save_when_analysis_or_genius_fails(self):
        for value in ({'features': {**FEATURES, 'energy': 3}}, {'features': {'energy': .5}}, {}):
            self.ai.return_value = (value, 1)
            self.assertEqual(self.add().status_code, 503)
        self.ai.side_effect = AIError('응답 오류 500')
        self.assertEqual(self.add().status_code, 503)
        self.genius.side_effect = IntegrationError('Genius 응답 오류 404')
        self.assertEqual(self.add().status_code, 503)
        self.assertFalse(Track.objects.exists())

    def test_requires_login_and_valid_id(self):
        self.assertEqual(self.client.post(URL, {'genius_id': 7}).status_code, 401)
        for value in ('../x', 0, None):
            self.assertEqual(self.add(value).status_code, 400)
        self.genius.assert_not_called()

    def test_search_hides_translation_pages(self):
        def hit(n, title, artist):
            return {'type': 'song', 'result': {'id': n, 'title': title, 'primary_artist': {'name': artist},
                                               'url': f'https://genius.com/{n}'}}
        self.genius.return_value = {'response': {'hits': [
            hit(1, 'IU - 밤편지 (Romanized)', 'Genius Romanizations'),
            hit(2, 'RAYE - WHERE IS MY HUSBAND! (polskie tłumaczenie)', 'Polskie tłumaczenia Genius'),
            hit(3, '밤편지 (Through the Night)', 'IU (아이유)'), hit(4, 'Genius', 'LSD')]}}
        self.assertEqual([song['genius_id'] for song in search_tracks('밤편지')], [3, 4])
