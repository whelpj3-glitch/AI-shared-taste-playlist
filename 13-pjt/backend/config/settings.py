import os
from pathlib import Path
from dotenv import load_dotenv
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / '.env')
DEBUG = os.getenv('DJANGO_DEBUG', 'true').lower() == 'true'
SECRET_KEY = os.getenv('DJANGO_SECRET_KEY', 'local-development-only')
if not DEBUG and SECRET_KEY.startswith('local-development-only'):
    raise ImproperlyConfigured('배포용 DJANGO_SECRET_KEY를 설정하세요.')
ALLOWED_HOSTS = os.getenv('DJANGO_ALLOWED_HOSTS', '127.0.0.1,localhost,testserver').split(',')
INSTALLED_APPS = [
    'django.contrib.auth', 'django.contrib.contenttypes', 'django.contrib.sessions',
    'rest_framework', 'rest_framework.authtoken',
    'apps.accounts', 'apps.music', 'apps.groups', 'apps.recommendations', 'apps.community',
    'dj_rest_auth', 'corsheaders', 'django.contrib.admin', 'django.contrib.messages', 'django.contrib.staticfiles',
]
MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
]
ROOT_URLCONF = 'config.urls'
WSGI_APPLICATION = 'config.wsgi.application'
DATABASES = {'default': {
    'ENGINE': 'django.db.backends.sqlite3',
    'NAME': os.getenv('DJANGO_DB_PATH') or BASE_DIR / 'db.sqlite3',
    # 여러 명이 동시에 저장하면 'database is locked'로 실패하므로, 저장 차례를 먼저 잡고 최대 20초 기다림
    'OPTIONS': {'transaction_mode': 'IMMEDIATE', 'timeout': 20},
}}
CACHES = {
    'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'},
    # 유튜브 검색은 하루 100회뿐이라, 서버를 다시 켜도 찾은 영상을 잊지 않게 파일에 둠
    'youtube': {
        'BACKEND': 'django.core.cache.backends.filebased.FileBasedCache',
        'LOCATION': BASE_DIR / '.cache' / 'youtube',
        'OPTIONS': {'MAX_ENTRIES': 5000},
    },
}
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'
LANGUAGE_CODE = 'ko-kr'
TIME_ZONE = 'Asia/Seoul'
USE_TZ = True
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': ['rest_framework.authentication.TokenAuthentication'],
    'DEFAULT_PERMISSION_CLASSES': ['rest_framework.permissions.IsAuthenticated'],
    'DEFAULT_RENDERER_CLASSES': ['rest_framework.renderers.JSONRenderer'],
    'DEFAULT_THROTTLE_CLASSES': ['rest_framework.throttling.AnonRateThrottle'],
    'DEFAULT_THROTTLE_RATES': {'anon': '60/minute'},
}

AUTH_USER_MODEL = 'accounts.User'
REST_AUTH = {'SESSION_LOGIN': False, 'USE_JWT': False, 'USER_DETAILS_SERIALIZER': 'apps.accounts.serializers.MeSerializer'}
CORS_ALLOWED_ORIGINS = os.getenv('CORS_ALLOWED_ORIGINS', 'http://127.0.0.1:5173,http://localhost:5173').split(',')
# 외부 API. 값은 backend/.env에만 넣고 코드에서는 django.conf.settings로 읽습니다. iTunes·Kaggle은 키가 없습니다.
JAMENDO_CLIENT_ID = os.getenv('JAMENDO_CLIENT_ID', '')
GENIUS_ACCESS_TOKEN = os.getenv('GENIUS_ACCESS_TOKEN', '').strip()
YOUTUBE_API_KEY = os.getenv('YOUTUBE_API_KEY', '')
GMS_API_KEY = os.getenv('GMS_API_KEY', '')
GMS_BASE_URL = os.getenv('GMS_BASE_URL', '')
GMS_MODEL = os.getenv('GMS_MODEL', '')
GOOGLE_CLIENT_ID = os.getenv('GOOGLE_CLIENT_ID', '').strip()  # 구글 로그인 (F01). 비밀키가 아님
STATIC_URL = 'static/'
TEMPLATES = [{'BACKEND': 'django.template.backends.django.DjangoTemplates', 'APP_DIRS': True, 'OPTIONS': {'context_processors': [
    'django.template.context_processors.request', 'django.contrib.auth.context_processors.auth', 'django.contrib.messages.context_processors.messages',
]}}]
