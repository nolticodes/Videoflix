"""Define serializers for the video catalog API."""

from rest_framework import serializers

from ..models import Video


class VideoListSerializer(serializers.ModelSerializer):
    """Serialize video metadata, including the thumbnail URL."""

    thumbnail_url = serializers.ImageField(
        source="thumbnail",
        read_only=True,
        use_url=True,
    )

    class Meta:
        """Specify the video model and the fields exposed by the catalog API."""

        model = Video
        fields = (
            "id",
            "created_at",
            "title",
            "description",
            "thumbnail_url",
            "category",
        )