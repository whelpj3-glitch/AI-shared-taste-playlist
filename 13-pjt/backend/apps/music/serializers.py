from rest_framework import serializers
from .models import Track, Tag
class TrackSerializer(serializers.ModelSerializer):
    artist = serializers.CharField(source='artist.name', read_only=True)
    tags = serializers.SlugRelatedField(many=True, read_only=True, slug_field='name')
    class Meta:
        model = Track
        fields = ['id','title','artist','album','genre','cover_url','preview_url','youtube_id','tags','energy','valence','tempo']
class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag
        fields = ['id','name']
