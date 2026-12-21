from django.conf import settings
from django.db import models
class AILog(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    kind = models.CharField(max_length=30)
    input_hash = models.CharField(max_length=64, db_index=True)
    request = models.TextField()
    response = models.JSONField(default=dict)
    tokens = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
