"""구글 로그인 (F01). 화면이 받은 ID 토큰을 구글 공식 라이브러리로 검사하고 회원을 찾거나 만듭니다.

- 회원은 구글의 고유 번호(sub)로 구분합니다. 이메일은 바뀔 수 있어 쓰지 않고 저장하지도 않습니다.
- 아이디로 만든 기존 계정과 자동으로 합치지 않습니다. 같은 사람인지 확인할 방법이 없기 때문입니다.
"""
from functools import partial

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.utils.crypto import get_random_string
from google.auth.exceptions import GoogleAuthError, TransportError
from google.auth.transport.requests import Request
from google.oauth2 import id_token
from rest_framework.exceptions import APIException, ValidationError

from .models import User


class GoogleUnavailable(APIException):
    status_code = 503
    default_detail = '구글에 연결할 수 없습니다. 잠시 후 다시 시도하세요.'


def verified_claims(credential):
    """서명, 발급자, 만료 시간, 우리 사이트용 토큰인지까지 확인된 정보."""
    try:
        return id_token.verify_oauth2_token(
            credential, partial(Request(), timeout=8), settings.GOOGLE_CLIENT_ID, clock_skew_in_seconds=10)
    except TransportError:
        raise GoogleUnavailable() from None
    except (ValueError, GoogleAuthError):
        raise ValidationError({'detail': '구글 로그인을 확인하지 못했습니다. 다시 시도하세요.'}) from None


def sign_in(credential):
    """(User, 새로 만들었는지)"""
    claims = verified_claims(credential)
    user, created = User.objects.get_or_create(google_id=claims['sub'], defaults={
        'username': f'google_{get_random_string(12).lower()}',
        'nickname': (claims.get('name') or '')[:30],
        'password': make_password(None),  # 비밀번호로는 로그인할 수 없음
    })
    if not user.is_active:
        raise ValidationError({'detail': '사용할 수 없는 계정입니다.'})
    return user, created
