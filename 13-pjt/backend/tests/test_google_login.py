from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import override_settings
from google.auth.exceptions import TransportError
from rest_framework.test import APITestCase

URL = '/api/v1/accounts/google/'
VERIFY = 'apps.accounts.google.id_token.verify_oauth2_token'


@override_settings(GOOGLE_CLIENT_ID='client-id')
class GoogleLoginTests(APITestCase):
    def login(self, **claims):
        with patch(VERIFY, return_value={'sub': '1', 'name': '구글 사용자', 'email': 'a@example.com', **claims}) as verify:
            response = self.client.post(URL, {'credential': 'token'})
        self.assertEqual((verify.call_args.args[0], verify.call_args.args[2]), ('token', 'client-id'))
        return response

    def test_first_login_creates_one_member_and_next_login_reuses_it(self):
        first = self.login()
        self.assertEqual((first.status_code, first.data['created']), (201, True))
        again = self.login(name='바뀐 이름', email='new@example.com')
        self.assertEqual((again.status_code, again.data), (200, {'key': first.data['key'], 'created': False}))
        user = get_user_model().objects.get()
        self.assertEqual((user.google_id, user.nickname, user.email), ('1', '구글 사용자', ''))
        self.assertFalse(user.has_usable_password())
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {first.data['key']}")
        me = self.client.get('/api/v1/accounts/me/')
        self.assertEqual((me.status_code, me.data['nickname'], 'google_id' in me.data), (200, '구글 사용자', False))

    def test_does_not_take_over_existing_account(self):
        old = get_user_model().objects.create_user('a@example.com', email='a@example.com', password='pw')
        self.login()
        old.refresh_from_db()
        self.assertEqual((old.google_id, get_user_model().objects.count()), (None, 2))

    def test_rejects_bad_token_blocked_member_and_outage(self):
        for error, code in ((ValueError('x'), 400), (TransportError('x'), 503)):
            with patch(VERIFY, side_effect=error):
                self.assertEqual(self.client.post(URL, {'credential': 'bad'}).status_code, code)
        self.assertEqual(self.client.post(URL, {}).status_code, 400)
        self.assertFalse(get_user_model().objects.exists())
        self.login()
        get_user_model().objects.update(is_active=False)
        self.assertEqual(self.login().status_code, 400)

    def test_is_off_without_client_id(self):
        self.assertEqual(self.client.get(URL).data, {'client_id': 'client-id'})
        with override_settings(GOOGLE_CLIENT_ID=''):
            self.assertEqual(self.client.get(URL).data, {'client_id': ''})
            self.assertEqual(self.client.post(URL, {'credential': 'token'}).status_code, 404)
