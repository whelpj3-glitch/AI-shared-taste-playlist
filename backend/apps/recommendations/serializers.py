from rest_framework import serializers
from apps.music.models import Tag
class RecommendationInputSerializer(serializers.Serializer):
    mood_text = serializers.CharField(max_length=100, allow_blank=True, default='')
    tags = serializers.ListField(child=serializers.CharField(max_length=50), max_length=3, default=list)
    def validate(self, attrs):
        if not attrs['mood_text'].strip() and not attrs['tags']:
            raise serializers.ValidationError({'detail': '분위기 문장 또는 태그를 입력하세요.'})
        if set(attrs['tags']) - set(Tag.objects.filter(name__in=attrs['tags']).values_list('name', flat=True)):
            raise serializers.ValidationError({'tags': '등록되지 않은 태그입니다.'})
        return attrs
