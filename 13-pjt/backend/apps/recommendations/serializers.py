from rest_framework import serializers
from apps.groups.serializers import SeedSerializer
from apps.music.models import Tag, Track
from .situation import DIRECTIONS


class RecommendationInputSerializer(serializers.Serializer):
    mood_text = serializers.CharField(max_length=100, allow_blank=True, default='')
    tags = serializers.ListField(child=serializers.CharField(max_length=50), max_length=3, default=list)
    def validate(self, attrs):
        if not attrs['mood_text'].strip() and not attrs['tags']:
            raise serializers.ValidationError({'detail': '분위기 문장 또는 태그를 입력하세요.'})
        if set(attrs['tags']) - set(Tag.objects.filter(name__in=attrs['tags']).values_list('name', flat=True)):
            raise serializers.ValidationError({'tags': '등록되지 않은 태그입니다.'})
        return attrs


class TuningSerializer(serializers.Serializer):
    similarity = serializers.IntegerField(min_value=0, max_value=100, default=50)
    situation = serializers.IntegerField(min_value=0, max_value=100, default=50)


class GroupInputSerializer(TuningSerializer, RecommendationInputSerializer):
    pass


class OptionalSeedSerializer(SeedSerializer):
    track_ids = serializers.ListField(
        child=serializers.PrimaryKeyRelatedField(queryset=Track.objects.all()),
        max_length=5, default=list,
    )


class SoloInputSerializer(TuningSerializer, RecommendationInputSerializer, OptionalSeedSerializer):
    direction = serializers.ChoiceField(choices=list(DIRECTIONS), allow_blank=True, default='')

    def validate(self, attrs):
        attrs = super().validate(attrs)
        if not attrs['mood_text'] and len(attrs['track_ids']) < 3:
            raise serializers.ValidationError({'track_ids': '곡을 3개 이상 담거나 상황을 문장으로 입력하세요.'})
        return attrs


class SoloParticipantSerializer(OptionalSeedSerializer):
    name = serializers.CharField(max_length=30, allow_blank=True, default='')


class SharedSoloInputSerializer(TuningSerializer, RecommendationInputSerializer):
    people = SoloParticipantSerializer(many=True, min_length=1, max_length=6)
    direction = serializers.ChoiceField(choices=list(DIRECTIONS), allow_blank=True, default='')

    def validate(self, attrs):
        if 'track_ids' in self.initial_data:
            raise serializers.ValidationError({'track_ids': '사람별 곡은 people 배열에 입력하세요.'})
        attrs = super().validate(attrs)
        if not attrs['mood_text'] and any(len(person['track_ids']) < 3 for person in attrs['people']):
            raise serializers.ValidationError({'detail': '모두 곡을 3개 이상 담거나 상황을 문장으로 입력하세요.'})
        return attrs


class LocalParticipantSerializer(RecommendationInputSerializer, SeedSerializer):
    def validate(self, attrs):
        if attrs['mood_text'].strip() or attrs['tags']:
            return super().validate(attrs)
        return attrs


class LocalGroupInputSerializer(TuningSerializer):
    people = LocalParticipantSerializer(many=True, min_length=2, max_length=6)

    def validate_people(self, people):
        if not any(person['mood_text'].strip() or person['tags'] for person in people):
            raise serializers.ValidationError('분위기 문장이나 태그를 하나 이상 입력하세요.')
        return people
