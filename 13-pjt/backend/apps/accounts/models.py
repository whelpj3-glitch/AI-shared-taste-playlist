from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class DesignTheme(models.TextChoices):
        DUOTONE = 'duotone', '듀오톤'
        PASTEL = 'pastel', '파스텔 다이어리'
        POP = 'pop', '네오 팝'
        AURORA = 'aurora', '오로라 유리'
        MONO = 'mono', '모노 + 레드'
        EARTH = 'earth', '어스톤'
        NEON = 'neon', '다크 네온'
        WINTER = 'winter', '겨울밤'

    class DesignStyle(models.TextChoices):
        DEFAULT = 'default', '기본'
        CALM = 'calm', '차분하게'
        WIDE = 'wide', '펼쳐보기'

    class PlaylistView(models.TextChoices):
        CARDS = 'cards', '카드형'
        CDS = 'cds', 'CD 진열형'

    google_id = models.CharField(max_length=255, unique=True, null=True, blank=True, editable=False)  # 구글 로그인 회원만
    nickname = models.CharField(max_length=30, blank=True)
    favorite_genres = models.JSONField(default=list, blank=True)
    design_theme = models.CharField(max_length=7, choices=DesignTheme.choices, default=DesignTheme.DUOTONE)
    design_style = models.CharField(max_length=7, choices=DesignStyle.choices, default=DesignStyle.DEFAULT)
    playlist_view = models.CharField(max_length=5, choices=PlaylistView.choices, default=PlaylistView.CARDS)
