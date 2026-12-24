"""발표용 임시 공개 주소 전용 설정. share.py가 사용합니다. 개발할 때는 settings.py를 그대로 씁니다."""
import os

from django.core.management.utils import get_random_secret_key

os.environ['DJANGO_DEBUG'] = 'false'  # 오류가 나도 내부 코드를 보여 주지 않음
os.environ['DJANGO_SECRET_KEY'] = get_random_secret_key()
os.environ['DJANGO_ALLOWED_HOSTS'] = '127.0.0.1,localhost'

from .settings import *  # noqa: E402,F403

DATABASES['default']['NAME'] = BASE_DIR / 'share.sqlite3'  # noqa: F405  원본이 아닌 복사본
REST_FRAMEWORK = {
    **REST_FRAMEWORK,  # noqa: F405
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'config.share_throttle.SharedAIThrottle',
    ],
}
