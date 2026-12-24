import csv
import tempfile
import zipfile
from io import StringIO
from pathlib import Path
from unittest.mock import patch
from xml.sax.saxutils import escape

from django.core.management import call_command
from django.test import TestCase

from apps.music.integrations.itunes import find_track
from apps.music.integrations.kaggle import build_tracks, read_rows
from apps.music.models import Artist, Tag, Track

HEADER = ['', 'track_id', 'artists', 'album_name', 'track_name', 'popularity', 'energy', 'valence', 'tempo',
          'danceability', 'acousticness', 'instrumentalness', 'speechiness', 'loudness', 'track_genre']
CALM = {'energy': '0.2', 'valence': '0.5', 'tempo': '80'}  # 차분·잔잔·휴식 규칙에 맞음


def row(track_id, title, popularity=50, genre='pop', artists='Artist A', **extra):
    base = {'track_id': track_id, 'artists': artists, 'album_name': 'Album', 'track_name': title,
            'popularity': str(popularity), 'energy': '0.9', 'valence': '0.9', 'tempo': '128', 'danceability': '0.7',
            'acousticness': '0.1', 'instrumentalness': '0', 'speechiness': '0.05', 'loudness': '-5.2',
            'track_genre': genre}
    return {**base, **extra}


def write_xlsx(path, rows):
    """테스트용 최소 엑셀. 문자열은 shared string과 inline string을 섞어 둘 다 읽히는지 확인."""
    shared, sheet_rows = [], []
    for r, values in enumerate([HEADER] + [[str(i)] + [v.get(h, '') for h in HEADER[1:]] for i, v in enumerate(rows)], 1):
        cells = []
        for c, value in enumerate(values):
            ref = f'{chr(65 + c) if c < 26 else "A" + chr(65 + c - 26)}{r}'
            if r % 2:
                shared.append(value)
                cells.append(f'<c r="{ref}" t="s"><v>{len(shared) - 1}</v></c>')
            else:
                cells.append(f'<c r="{ref}" t="inlineStr"><is><t>{escape(value)}</t></is></c>')
        sheet_rows.append(f'<row r="{r}">{"".join(cells)}</row>')
    ns = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
    with zipfile.ZipFile(path, 'w') as book:
        book.writestr('xl/sharedStrings.xml', f'<sst xmlns="{ns}">' + ''.join(
            f'<si><t>{escape(s)}</t></si>' for s in shared) + '</sst>')
        book.writestr('xl/worksheets/sheet1.xml', f'<worksheet xmlns="{ns}"><sheetData>{"".join(sheet_rows)}</sheetData></worksheet>')


class BuildTracksTests(TestCase):
    def test_filters_and_dedupes(self):
        tracks, stats = build_tracks([
            row('a', 'Hello', 80, genre='dance-pop'), row('a', 'Hello', 80, genre='k-pop'),  # 설문 장르 줄 우선
            row('b', 'Low', 19), row('c', 'Joke', 90, genre='comedy'),
            row('d', 'Hello (Karaoke Version)', 70), row('e', 'Song - Remastered 2011', 60),
            row('f', 'Song', 40), row('g', 'Song - Live', 30), row('h', 'Duet', 50, artists='Main;Guest', tempo='0'),
        ])
        by_id = {t['external_id']: t for t in tracks}
        self.assertEqual(set(by_id), {'a', 'e', 'g', 'h'})
        self.assertEqual(by_id['a']['genre'], 'k-pop')
        self.assertEqual((by_id['h']['artist'], by_id['h']['tempo']), ('Main, Guest', None))
        self.assertEqual(by_id['a']['loudness'], -5.2)
        self.assertEqual(stats['곡 ID 중복 제거'], 8)
        self.assertEqual(stats['버전 중복 제거 (최종)'], 4)
        self.assertEqual([t['external_id'] for t in tracks][0], 'a')  # 인기순

    def test_fixes_mislabeled_kpop(self):
        tracks, _ = build_tracks([
            row('a', 'One', genre='k-pop', artists='Yuvan Shankar Raja;Hariharan'), row('b', 'Two', genre='k-pop', artists='BTS'),
            row('c', 'Three', genre='k-pop', artists='Jack Harlow'), row('d', 'Four', genre='pop', artists='Jack Harlow'),
        ])
        self.assertEqual({t['external_id']: t['genre'] for t in tracks}, {'a': 'indian', 'b': 'k-pop', 'c': 'hip-hop', 'd': 'pop'})

    def test_reads_xlsx_and_csv(self):
        rows = [row('x1', 'Café & Co', 55), row('x2', '밤편지', 66)]
        with tempfile.TemporaryDirectory() as folder:
            xlsx, path_csv = Path(folder, 'data.xlsx'), Path(folder, 'data.csv')
            write_xlsx(xlsx, rows)
            with path_csv.open('w', encoding='utf-8', newline='') as file:
                writer = csv.DictWriter(file, fieldnames=HEADER[1:])
                writer.writeheader(); writer.writerows(rows)
            for path in (xlsx, path_csv):
                read = list(read_rows(path))
                self.assertEqual([(r['track_id'], r['track_name'], r['popularity']) for r in read],
                                 [('x1', 'Café & Co', '55'), ('x2', '밤편지', '66')])


class ImportCommandTests(TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.path = Path(self.folder.name, 'data.xlsx')
        write_xlsx(self.path, [row('s1', 'Calm Song', 40, genre='piano', **CALM), row('s2', 'Hit', 90, genre='k-pop'),
                               row('s3', 'Other', 60, genre='turkish', artists='Artist A;B')])

    def tearDown(self):
        self.folder.cleanup()

    def run_import(self):
        call_command('import_kaggle', str(self.path), stdout=StringIO())

    def test_import_twice_is_stable_and_keeps_manual_tags(self):
        self.run_import()
        calm = Track.objects.get(external_id='s1')
        self.assertEqual(calm.source, 'kaggle')
        self.assertTrue({'차분', '잔잔', '휴식'} <= set(calm.tags.values_list('name', flat=True)))
        calm.tags.add(Tag.objects.get(name='새벽'))  # GMS·수동 태그
        self.run_import()
        self.assertEqual(Track.objects.count(), 3)
        self.assertEqual(sorted(Artist.objects.values_list('name', flat=True)), ['Artist A', 'Artist A, B'])
        self.assertIn('새벽', Track.objects.get(external_id='s1').tags.values_list('name', flat=True))

    def test_search_orders_by_popularity_and_survey_lists_known_genres(self):
        self.run_import()
        titles = [t['title'] for t in self.client.get('/api/v1/tracks/?q=Artist').json()['results']]
        self.assertEqual(titles, ['Hit', 'Other', 'Calm Song'])  # 모두 앞부분이 같으니 인기순
        titles = [t['title'] for t in self.client.get('/api/v1/tracks/?q=Artist A').json()['results']]
        self.assertEqual(titles, ['Hit', 'Calm Song', 'Other'])  # 가수가 정확히 같은 곡 먼저
        self.assertEqual(self.client.get('/api/v1/tracks/?q=B').json()['results'][0]['artist'], 'Artist A, B')
        self.assertEqual(self.client.get('/api/v1/genres/').json(), ['k-pop', 'piano'])

    def test_dry_run_saves_nothing(self):
        out = StringIO()
        call_command('import_kaggle', str(self.path), '--dry-run', stdout=out)
        self.assertIn('버전 중복 제거 (최종): 3', out.getvalue())
        self.assertFalse(Track.objects.exists())


class ItunesPopularTests(TestCase):
    def test_enriches_popular_first_and_reports_offset(self):
        artist = Artist.objects.create(name='Artist A')
        for title, popularity in [('Low', 50), ('Top', 95), ('Mid', 75)]:
            Track.objects.create(title=title, artist=artist, popularity=popularity)
        asked = []

        def fake(title, artist_name, country):
            asked.append(title)
            return None if title == 'Top' else {'cover_url': 'https://c', 'preview_url': 'https://p', 'album': '', 'genre': ''}
        out = StringIO()
        with patch('apps.music.management.commands.enrich_itunes.find_track', side_effect=fake):
            call_command('enrich_itunes', '--min-popularity', '70', '--delay', '0', stdout=out)
        self.assertEqual(asked, ['Top', 'Mid'])
        self.assertIn('--offset 1', out.getvalue())  # 못 찾은 Top 1곡만 건너뛰면 됨

    def test_artist_credits_may_differ_but_lead_must_match(self):
        result = {'trackName': 'Left and Right', 'artistName': 'Charlie Puth & Jung Kook', 'artworkUrl100': '', 'previewUrl': 'p',
                  'collectionName': '', 'primaryGenreName': ''}
        with patch('apps.music.integrations.itunes.get_json', return_value={'results': [result]}):
            self.assertIsNotNone(find_track('Left and Right (Feat. Jung Kook of BTS)', 'Charlie Puth, Jung Kook, BTS'))
            self.assertIsNone(find_track('Left and Right', 'Charlie'))
            self.assertIsNone(find_track('Left and Right', 'Other, Jung Kook'))

    def test_spotify_style_suffix_matches_same_recording_only(self):
        result = {'trackName': 'Yesterday', 'artistName': 'The Beatles', 'artworkUrl100': '', 'previewUrl': 'p',
                  'collectionName': '', 'primaryGenreName': ''}
        with patch('apps.music.integrations.itunes.get_json', return_value={'results': [result]}):
            self.assertIsNotNone(find_track('Yesterday - Remastered 2009', 'The Beatles'))
            self.assertIsNone(find_track('Yesterday - Live', 'The Beatles'))
