from rest_framework.test import APITestCase

from apps.music.models import Artist, Track


class KoreanSearchTests(APITestCase):
    def setUp(self):
        for title, artist, popularity in [('LILAC', 'IU', 60), ('GANADARA', 'Jay Park, IU', 70), ('Other', 'Julius', 99),
                                          ('Spring Day', 'BTS', 80), ('Spring Day', 'Someone', 90), ('아이유에게', 'Fan', 10)]:
            Track.objects.create(title=title, artist=Artist.objects.get_or_create(name=artist)[0], popularity=popularity)

    def search(self, q):
        response = self.client.get('/api/v1/tracks/', {'q': q})
        self.assertEqual(response.status_code, 200)
        return [(t['title'], t['artist']) for t in response.data['results']]

    def test_korean_artist_name(self):
        expected = [('GANADARA', 'Jay Park, IU'), ('LILAC', 'IU'), ('아이유에게', 'Fan')]
        self.assertEqual(self.search('아이유'), expected)
        self.assertEqual(self.search(' 아이 유 ')[:2], expected[:2])

    def test_partial_name_and_korean_title(self):
        self.assertEqual(self.search('방탄소'), [('Spring Day', 'BTS')])
        self.assertEqual(self.search('봄날'), [('Spring Day', 'BTS')])

    def test_one_letter_and_unknown_do_not_match_aliases(self):
        self.assertEqual(self.search('방'), [])
        self.assertEqual(self.search('없는가수'), [])

    def test_english_search_is_unchanged(self):
        self.assertEqual(self.search('spring day'), [('Spring Day', 'Someone'), ('Spring Day', 'BTS')])
