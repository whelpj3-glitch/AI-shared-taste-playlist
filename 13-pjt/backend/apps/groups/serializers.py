from rest_framework import serializers
from apps.music.models import Track
class GroupCreateSerializer(serializers.Serializer):
    name = serializers.CharField(max_length=100)
class JoinSerializer(serializers.Serializer):
    invite_code = serializers.CharField(max_length=32)
class SeedSerializer(serializers.Serializer):
    track_ids = serializers.ListField(
        child=serializers.PrimaryKeyRelatedField(queryset=Track.objects.all()),
        min_length=3, max_length=5,
    )
    def validate_track_ids(self, tracks):
        if len({t.pk for t in tracks}) != len(tracks):
            raise serializers.ValidationError('중복 곡은 담을 수 없습니다.')
        return tracks
