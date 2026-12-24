from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from rest_framework.authtoken.models import Token

from apps.music.integrations.client import IntegrationError
from apps.music.integrations.genius import find_track
from apps.music.models import Artist, Track


def hit(title, artist='Artist', url='https://genius.com/Artist-song-lyrics'):
    return {'type': 'song', 'result': {
        'title': title, 'primary_artist': {'name': artist}, 'url': url,
        'song_art_image_url': 'https://images.genius.com/cover.jpg',
    }}


@override_settings(GENIUS_ACCESS_TOKEN='test-token')
class GeniusTests(TestCase):
    @patch('apps.music.integrations.genius.get_json')
    def test_matches_title_and_artist_and_rejects_wrong_version_and_host(self, request):
        request.return_value = {'response': {'hits': [
            hit('Song', 'Other Artist'), hit('Song (Live)'),
            hit('Song', url='https://genius.com.example.net/song'),
            hit('Song'),
        ]}}
        match = find_track('Song', 'Artist')
        self.assertEqual(match['genius_url'], 'https://genius.com/Artist-song-lyrics')
        self.assertEqual(match['cover_url'], 'https://images.genius.com/cover.jpg')
        self.assertEqual(request.call_args.kwargs['authorization'], 'Bearer test-token')
        self.assertEqual(request.call_args.args[1], {'q': 'Artist Song', 'per_page': 20})

    @patch('apps.music.integrations.genius.get_json')
    def test_ignores_featured_artists_when_searching(self, request):
        request.return_value = {'response': {'hits': [hit('Best Part', 'Daniel Caesar')]}}
        for artist in ('Daniel Caesar feat. H.E.R.', 'Daniel Caesar (Feat. H.E.R.)', 'Daniel Caesar ft. H.E.R.'):
            self.assertIsNotNone(find_track('Best Part', artist), artist)
            self.assertEqual(request.call_args.args[1]['q'], 'Daniel Caesar Best Part')
        self.assertIsNone(find_track('Best Part', 'H.E.R. feat. Daniel Caesar'))
        request.return_value = {'response': {'hits': [hit('Severely', 'FT Island')]}}
        self.assertIsNotNone(find_track('Severely', 'FT Island'))

    @patch('apps.music.integrations.genius.get_json')
    def test_enriches_existing_track_and_exposes_link_without_overwriting_cover(self, request):
        artist = Artist.objects.create(name='Artist')
        track = Track.objects.create(title='Song', artist=artist, source=Track.Source.KAGGLE,
                                     cover_url='https://example.com/existing.jpg', energy=.5)
        request.return_value = {'response': {'hits': [hit('Song')]}}
        call_command('enrich_genius', '--query', 'Artist', stdout=StringIO())
        track.refresh_from_db()
        self.assertEqual(track.genius_url, 'https://genius.com/Artist-song-lyrics')
        self.assertEqual(track.cover_url, 'https://example.com/existing.jpg')
        self.assertEqual(track.energy, .5)
        result = self.client.get('/api/v1/tracks/', {'q': 'Song'}).json()['results'][0]
        self.assertEqual(result['genius_url'], track.genius_url)
        call_command('enrich_genius', '--query', 'Artist', stdout=StringIO())
        self.assertEqual(request.call_count, 1)

    @patch('apps.music.views.search_tracks')
    def test_genius_only_for_signed_in_searches_without_catalog_results(self, search):
        path = '/api/v1/tracks/'
        params = {'q': '에픽하이', 'include_genius': '1'}
        self.assertNotIn('genius_results', self.client.get(path, params).json())
        user = get_user_model().objects.create_user(username='music-user')
        token = Token.objects.create(user=user)
        auth = {'HTTP_AUTHORIZATION': f'Token {token.key}'}
        search.return_value = [{'title': 'Fly', 'artist': 'Epik High', 'genius_url': 'https://genius.com/Epik-high-fly-lyrics'}]
        data = self.client.get(path, params, **auth).json()
        self.assertEqual(data['results'], [])
        self.assertEqual(data['genius_results'], search.return_value)
        search.side_effect = IntegrationError('Genius 응답 오류 401')
        self.assertTrue(self.client.get(path, params, **auth).json()['genius_unavailable'])
        artist = Artist.objects.create(name='에픽하이')
        # 사용자가 추가한 곡은 세지 않아야 하나를 담은 뒤에도 나머지를 계속 찾을 수 있음
        for n in range(6):
            Track.objects.create(title=f'Added {n}', artist=artist, source=Track.Source.GENIUS, external_id=str(n),
                                 genius_url='https://genius.com/Epik-high-fly-lyrics' if n == 0 else '')
        search.side_effect = None
        self.assertEqual(self.client.get(path, params, **auth).json()['genius_results'], [])  # 이미 보이는 곡은 뺌
        for n in range(5):
            Track.objects.create(title=f'Local {n}', artist=artist)
        self.assertNotIn('genius_results', self.client.get(path, params, **auth).json())
        self.assertEqual(search.call_count, 3)

    @override_settings(GENIUS_ACCESS_TOKEN='')
    @patch('apps.music.integrations.genius.get_json')
    def test_missing_token_fails_without_request(self, request):
        with self.assertRaisesMessage(CommandError, 'GENIUS_ACCESS_TOKEN'):
            call_command('enrich_genius', stdout=StringIO())
        request.assert_not_called()
