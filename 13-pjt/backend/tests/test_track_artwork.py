import gzip
import json
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase

from apps.community.models import Playlist, PlaylistTrack
from apps.music.models import Artist, Track


COMMAND = 'apps.music.management.commands.sync_track_artwork'
FIXTURE_COVER = 'https://example.com/fixture.jpg'


class TrackArtworkTests(TestCase):
    def test_fills_missing_preview_even_when_cover_exists(self):
        artist = Artist.objects.create(name='Example')
        values = {'artist': artist, 'source': 'kaggle', 'cover_url': 'https://example.com/own.jpg'}
        silent = Track.objects.create(title='Silent', external_id='silent', **values)
        ready = Track.objects.create(title='Ready', external_id='ready', preview_url='https://example.com/own.m4a', **values)
        rows = [{'model': 'music.track', 'fields': {
            'external_id': key, 'source': 'kaggle', 'cover_url': FIXTURE_COVER, 'preview_url': 'https://example.com/new.m4a',
        }} for key in ('silent', 'ready')]
        with TemporaryDirectory() as directory:
            fixture = Path(directory) / 'tracks.json.gz'
            with gzip.open(fixture, 'wt', encoding='utf-8') as output:
                json.dump(rows, output)
            with patch(f'{COMMAND}.FIXTURE', fixture):
                call_command('sync_track_artwork', stdout=StringIO())
        for track in (silent, ready):
            track.refresh_from_db()
            self.assertEqual(track.cover_url, 'https://example.com/own.jpg')
        self.assertEqual((silent.preview_url, ready.preview_url), ('https://example.com/new.m4a', 'https://example.com/own.m4a'))

    def test_fixture_matches_external_id_and_keeps_existing_cover_and_playlist(self):
        artist = Artist.objects.create(name='Example')
        track = Track.objects.create(title='Song', artist=artist, source='kaggle', external_id='same')
        existing = Track.objects.create(title='Existing', artist=artist, source='kaggle',
                                        external_id='already', cover_url='https://example.com/existing.jpg')
        other_source = Track.objects.create(title='Other', artist=artist, source='jamendo', external_id='same')
        owner = get_user_model().objects.create_user(username='listener')
        playlist = Playlist.objects.create(title='My list', owner=owner)
        PlaylistTrack.objects.create(playlist=playlist, track=track, order=1)
        rows = [
            {'model': 'music.track', 'pk': 9999, 'fields': {
                'external_id': key, 'source': 'kaggle', 'cover_url': FIXTURE_COVER,
            }}
            for key in ('same', 'already')
        ]
        with TemporaryDirectory() as directory:
            fixture = Path(directory) / 'tracks.json.gz'
            with gzip.open(fixture, 'wt', encoding='utf-8') as output:
                json.dump(rows, output)
            with patch(f'{COMMAND}.FIXTURE', fixture):
                call_command('sync_track_artwork', stdout=StringIO())
                call_command('sync_track_artwork', stdout=StringIO())

        track.refresh_from_db()
        existing.refresh_from_db()
        other_source.refresh_from_db()
        self.assertEqual(track.cover_url, FIXTURE_COVER)
        self.assertEqual(existing.cover_url, 'https://example.com/existing.jpg')
        self.assertEqual(other_source.cover_url, '')
        self.assertEqual(playlist.entries.get().track_id, track.pk)

    @patch(f'{COMMAND}.find_track', return_value={'cover_url': FIXTURE_COVER})
    def test_missing_playlist_cover_uses_itunes_only_for_requested_playlist(self, find_track):
        artist = Artist.objects.create(name='Artist, Guest')
        track = Track.objects.create(title='Song', artist=artist, audio_url='https://example.com/audio.mp3')
        unrelated = Track.objects.create(title='Other', artist=artist)
        owner = get_user_model().objects.create_user(username='listener')
        playlist = Playlist.objects.create(title='My list', owner=owner)
        PlaylistTrack.objects.create(playlist=playlist, track=track, order=1)
        call_command('sync_track_artwork', '--playlist', str(playlist.pk), '--delay', '0', stdout=StringIO())
        find_track.assert_called_once_with('Song', 'Artist')
        track.refresh_from_db()
        unrelated.refresh_from_db()
        self.assertEqual(track.cover_url, FIXTURE_COVER)
        self.assertEqual(track.audio_url, 'https://example.com/audio.mp3')
        self.assertEqual(unrelated.cover_url, '')
