import io
import json
from unittest.mock import patch
from urllib.error import HTTPError

from django.core.cache import caches
from django.test import override_settings
from rest_framework.test import APITestCase

from apps.music.integrations.client import IntegrationError
from apps.music.integrations.youtube import YouTubeQuotaExceeded, YouTubeRateLimited, find_video_ids
from apps.music.models import Artist, Track


@override_settings(YOUTUBE_API_KEY='test-key', CACHES={
    name: {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache', 'LOCATION': f'test-{name}'}
    for name in ('default', 'youtube')
})
class YouTubePreviewTests(APITestCase):
    def setUp(self):
        for name in ('default', 'youtube'):
            caches[name].clear()
            self.addCleanup(caches[name].clear)
        artist = Artist.objects.create(name='Imagine Dragons')
        self.track = Track.objects.create(title='Whatever It Takes', artist=artist)
        self.url = f'/api/v1/tracks/{self.track.pk}/preview/'

    @patch('apps.music.views.find_video_ids', return_value=['abcdefghijk', 'abcdefghij2'])
    def test_resolves_and_caches_video(self, lookup):
        for _ in range(2):
            self.assertEqual(self.client.get(self.url).data, {
                'youtube_id': 'abcdefghijk', 'youtube_alternates': ['abcdefghij2'], 'youtube_status': 'available',
            })
        lookup.assert_called_once_with('Whatever It Takes', 'Imagine Dragons')

    @patch('apps.music.views.find_video_ids', side_effect=[['abcdefghijk'], ['abcdefghij2', 'abcdefghij3']])
    def test_expanded_lookup_excludes_previous_page_and_has_its_own_cache(self, lookup):
        self.assertEqual(self.client.get(self.url).data['youtube_id'], 'abcdefghijk')
        for _ in range(2):
            response = self.client.get(self.url, {'more': '1'})
            self.assertEqual(response.data['youtube_id'], 'abcdefghij2')
            self.assertEqual(response.data['youtube_alternates'], ['abcdefghij3'])
        self.assertEqual(lookup.call_count, 2)
        self.assertEqual(lookup.call_args.kwargs['exclude'].difference({''}), {'abcdefghijk'})
        self.assertTrue(lookup.call_args.kwargs['expanded'])

    @patch('apps.music.views.find_video_ids', return_value=[])
    def test_caches_no_match(self, lookup):
        for _ in range(2):
            self.assertEqual(self.client.get(self.url).data['youtube_status'], 'not_found')
        lookup.assert_called_once()

    @patch('apps.music.views.find_video_ids', side_effect=YouTubeQuotaExceeded)
    def test_quota_exhaustion_only_calls_provider_once(self, lookup):
        another = Track.objects.create(title='Believer', artist=self.track.artist)
        for url in (self.url, f'/api/v1/tracks/{another.pk}/preview/'):
            self.assertEqual(self.client.get(url).data['youtube_status'], 'quota_exceeded')
        lookup.assert_called_once()

    @patch('apps.music.views.find_video_ids', side_effect=IntegrationError)
    def test_general_error_is_not_treated_as_missing_video(self, lookup):
        self.assertEqual(self.client.get(self.url).status_code, 503)

    @patch('apps.music.views.find_video_ids', side_effect=YouTubeRateLimited('30'))
    def test_rate_limit_allows_preview_fallback_and_pauses_provider_calls(self, lookup):
        another = Track.objects.create(title='Believer', artist=self.track.artist)
        fallback = {'youtube_id': '', 'youtube_status': 'rate_limited'}
        for url in (self.url, f'/api/v1/tracks/{another.pk}/preview/'):
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.data, fallback)
        lookup.assert_called_once()

    @patch('apps.music.integrations.youtube.video_details')
    @patch('apps.music.integrations.youtube.search')
    def test_matches_song_and_artist_and_skips_covers(self, search, details):
        search.return_value = [
            {'id': {'videoId': 'abcdefghij1'}, 'snippet': {'title': 'Whatever It Takes (cover)', 'channelTitle': 'Imagine Dragons Fan'}},
            {'id': {'videoId': 'abcdefghij2'}, 'snippet': {'title': 'Whatever It Takes', 'channelTitle': 'Unrelated Band'}},
            {'id': {'videoId': 'abcdefghij3'}, 'snippet': {'title': 'Whatever It Takes', 'channelTitle': 'Imagine Dragons - Topic'}},
            {'id': {'videoId': 'abcdefghij4'}, 'snippet': {'title': 'Imagine Dragons - Whatever It Takes (Official Music Video)', 'channelTitle': 'ImagineDragonsVEVO'}},
        ]
        details.return_value = {f'abcdefghij{i}': {'status': {'embeddable': True}} for i in (3, 4)}
        self.assertEqual(find_video_ids('Whatever It Takes', 'Imagine Dragons'), ['abcdefghij4', 'abcdefghij3'])
        self.assertEqual(find_video_ids('Whatever It Takes', 'Imagine Dragons', expanded=True, exclude={'abcdefghij4'}), ['abcdefghij3'])
        search.assert_called_with('Whatever It Takes Imagine Dragons', max_results=40)

    @patch('apps.music.integrations.youtube.video_details')
    @patch('apps.music.integrations.youtube.search')
    def test_official_video_then_artist_audio_then_live_by_views(self, search, details):
        videos = [
            ('abcdefghij1', 'Imagine Dragons - Whatever It Takes (Live in Seoul)', 'Concert channel', 200),
            ('abcdefghij2', 'Imagine Dragons - Whatever It Takes (Live at the Arena)', 'Imagine Dragons', 900),
            ('abcdefghij3', 'Whatever It Takes', 'Imagine Dragons - Topic', 300),
            ('abcdefghij4', 'Whatever It Takes (Official Music Video)', 'Imagine DragonsVEVO', 100),
            ('abcdefghij5', 'Imagine Dragons - Whatever It Takes (Lyrics)', 'Lyrics channel', 10000),
            ('abcdefghij6', 'Whatever It Takes (Official Music Video)', 'Imagine Dragons', 1000),
        ]
        search.return_value = [
            {'id': {'videoId': video_id}, 'snippet': {'title': title, 'channelTitle': channel}}
            for video_id, title, channel, _ in videos
        ]
        details.return_value = {
            video_id: {'status': {'embeddable': video_id != 'abcdefghij6'}, 'statistics': {'viewCount': str(views)}}
            for video_id, _, _, views in videos
        }
        self.assertEqual(find_video_ids('Whatever It Takes', 'Imagine Dragons', expanded=True), [
            'abcdefghij4', 'abcdefghij3', 'abcdefghij2', 'abcdefghij1', 'abcdefghij5',
        ])

    @patch('apps.music.integrations.youtube.video_details')
    @patch('apps.music.integrations.youtube.search')
    def test_targeted_search_finds_distributor_mv_with_reversed_bilingual_title(self, search, details):
        search.side_effect = [[
            {'id': {'videoId': 'abcdefghij1'}, 'snippet': {
                'title': '[I\'m LIVE] 볼빨간 사춘기 - 여행', 'channelTitle': 'I\'m LIVE',
            }},
            {'id': {'videoId': 'abcdefghij2'}, 'snippet': {
                'title': 'Travel', 'channelTitle': 'BOL4 - Topic',
            }},
        ], [
            {'id': {'videoId': 'abcdefghij3'}, 'snippet': {
                'title': '[MV] BOL4(볼빨간사춘기) _ Travel(여행)', 'channelTitle': '1theK (원더케이)',
                'channelId': 'UCweOkPb1wVVH0Q0Tlj4a5Pw',
            }},
            {'id': {'videoId': 'abcdefghij4'}, 'snippet': {
                'title': '[MV] BOL4(볼빨간사춘기) _ Travel(여행)', 'channelTitle': '1theK (원더케이)',
                'channelId': 'an-unrelated-channel',
            }},
        ]]
        details.return_value = {
            f'abcdefghij{i}': {'status': {'embeddable': True}, 'statistics': {'viewCount': '1000'}}
            for i in range(1, 5)
        }
        self.assertEqual(find_video_ids('여행 (Travel)', 'BOL4'), ['abcdefghij3', 'abcdefghij2', 'abcdefghij1'])
        search.assert_called_with('볼빨간사춘기 여행 official music video', max_results=10, timeout=3)
    @patch('apps.music.integrations.youtube.urlopen')
    def test_quota_error_reason_is_distinguished_from_other_403s(self, urlopen):
        for reason, exception in [('quotaExceeded', YouTubeQuotaExceeded), ('forbidden', IntegrationError)]:
            data = io.BytesIO(('{"error":{"errors":[{"reason":"' + reason + '"}]}}').encode())
            urlopen.side_effect = HTTPError('https://example.test/', 403, 'Forbidden', {}, data)
            with self.assertRaises(exception) as caught:
                find_video_ids(self.track.title, self.track.artist.name)
            self.assertIs(type(caught.exception), exception)
            self.assertNotIn('test-key', str(caught.exception))

    @patch('apps.music.integrations.youtube.urlopen')
    def test_daily_search_limit_is_quota_but_short_rate_limit_is_not(self, urlopen):
        for limit, exception in [('defaultSearchListPerDayPerProject', YouTubeQuotaExceeded),
                                 ('defaultPerMinutePerProject', YouTubeRateLimited)]:
            data = io.BytesIO(json.dumps({'error': {
                'errors': [{'reason': 'rateLimitExceeded'}], 'details': [{'metadata': {'quota_limit': limit}}],
            }}).encode())
            urlopen.side_effect = HTTPError('https://example.test/', 429, 'Too Many Requests', {}, data)
            with self.assertRaises(IntegrationError) as caught:
                find_video_ids(self.track.title, self.track.artist.name)
            self.assertIs(type(caught.exception), exception)

    @patch('apps.music.integrations.youtube.urlopen')
    def test_http_429_honors_retry_after(self, urlopen):
        body = io.BytesIO(b'{"error":{"errors":[{"reason":"rateLimitExceeded"}]}}')
        urlopen.side_effect = HTTPError('https://example.test/', 429, 'Too Many Requests', {'Retry-After': '30'}, body)
        with self.assertRaises(YouTubeRateLimited) as caught:
            find_video_ids(self.track.title, self.track.artist.name)
        self.assertEqual(caught.exception.retry_after, 30)
