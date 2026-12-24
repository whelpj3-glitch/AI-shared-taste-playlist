from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings

from apps.music.integrations.itunes import find_track
from apps.music.models import Artist, Track

ITUNES = 'apps.music.integrations.itunes.get_json'
JAMENDO = 'apps.music.integrations.jamendo.get_json'


def song(**extra):
    return {'trackName': 'Hello (feat. B)', 'artistName': 'Artist A', 'artworkUrl100': 'https://img/100x100bb.jpg',
            'previewUrl': 'https://audio/p.m4a', 'collectionName': 'Album', 'primaryGenreName': 'Pop', **extra}


class ItunesTests(TestCase):
    def setUp(self):
        self.track = Track.objects.create(title='Hello', artist=Artist.objects.create(name='Artist A'), genre='록')

    def run_command(self):
        call_command('enrich_itunes', delay=0, stdout=StringIO())
        self.track.refresh_from_db()

    def test_fills_only_empty_fields(self):
        with patch(ITUNES, return_value={'results': [song()]}):
            self.run_command()
        self.assertEqual(self.track.cover_url, 'https://img/600x600bb.jpg')
        self.assertEqual(self.track.preview_url, 'https://audio/p.m4a')
        self.assertEqual(self.track.genre, '록')

    def test_other_song_or_artist_is_not_linked(self):
        with patch(ITUNES, return_value={'results': [song(trackName='Goodbye'), song(artistName='Someone')]}):
            self.assertIsNone(find_track('Hello', 'Artist A'))
            self.run_command()
        self.assertEqual(self.track.preview_url, '')

    def test_versions_and_bilingual_titles(self):
        with patch(ITUNES, return_value={'results': [song(trackName='Hello (Live)')]}):
            self.assertIsNone(find_track('Hello', 'Artist A'))
        with patch(ITUNES, return_value={'results': [song(trackName='Through the Night', artistName='IU')]}):
            self.assertIsNotNone(find_track('밤편지 (Through the Night)', '아이유 (IU)'))


@override_settings(JAMENDO_CLIENT_ID='test-id')
class JamendoTests(TestCase):
    response = {'headers': {'status': 'success'}, 'results': [{
        'id': '77', 'name': 'Free Song', 'artist_name': 'Indie', 'album_name': 'LP', 'releasedate': '0000-00-00',
        'image': 'https://img/1.jpg', 'audio': 'https://audio/full.mp3', 'license_ccurl': 'https://license/by/',
        'musicinfo': {'tags': {'genres': ['rock']}}}]}

    def test_import_twice_keeps_one_track_and_api_exposes_source(self):
        for _ in range(2):
            with patch(JAMENDO, return_value=self.response):
                call_command('import_jamendo', stdout=StringIO())
        self.assertEqual(Track.objects.count(), 1)
        result = self.client.get('/api/v1/tracks/?q=Free').json()['results'][0]
        self.assertEqual((result['source'], result['audio_url'], result['license']),
                         ('jamendo', 'https://audio/full.mp3', 'https://license/by/'))
        self.assertEqual(self.client.get('/api/v1/genres/').json(), ['rock'])

    def test_api_error_and_missing_key_are_reported(self):
        failed = {'headers': {'status': 'failed', 'code': 5, 'error_message': 'bad client'}, 'results': []}
        with patch(JAMENDO, return_value=failed), self.assertRaisesMessage(CommandError, 'bad client'):
            call_command('import_jamendo')
        with override_settings(JAMENDO_CLIENT_ID=''), self.assertRaisesMessage(CommandError, 'JAMENDO_CLIENT_ID'):
            call_command('import_jamendo')
