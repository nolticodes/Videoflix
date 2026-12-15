from rest_framework import serializers

from ..models import Video


class VideoListSerializer(serializers.ModelSerializer):
    """Serialize video metadata for the catalog."""

    thumbnail_url = serializers.ImageField(
        source="thumbnail",
        read_only=True,
        use_url=True,
    )

    class Meta:
        model = Video
        fields = (
            "id",
            "created_at",
            "title",
            "description",
            "thumbnail_url",
            "category",
        )