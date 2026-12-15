"""Provide authenticated views for the video catalog and HLS playback."""

from rest_framework.generics import ListAPIView
from rest_framework.permissions import IsAuthenticated

from auth_app.api.authentication import CookieJWTAuthentication

from django.conf import settings
from django.http import FileResponse
from rest_framework.exceptions import NotFound
from rest_framework.views import APIView

import re


from ..models import Video

from .serializers import VideoListSerializer


class VideoListView(ListAPIView):
    """List all videos for authenticated users, with the newest first."""

    authentication_classes = [CookieJWTAuthentication]
    permission_classes = [IsAuthenticated]
    throttle_classes = []
    pagination_class = None

    serializer_class = VideoListSerializer
    queryset = Video.objects.order_by("-created_at", "-pk")


class VideoManifestView(APIView):
    """Serve the HLS playlist for a video at a specific resolution."""

    authentication_classes = [CookieJWTAuthentication]
    permission_classes = [IsAuthenticated]
    throttle_classes = []

    supported_resolutions = {"480p", "720p", "1080p"}

    def get(self, request, movie_id, resolution):
        """Return the playlist or raise a 404 for an unavailable variant."""
        if resolution not in self.supported_resolutions:
            raise NotFound("Resolution not found.")

        if not Video.objects.filter(pk=movie_id).exists():
            raise NotFound("Video not found.")

        manifest_path = (
            settings.BASE_DIR / "hls" / str(movie_id) / resolution / "index.m3u8"
        )

        try:
            manifest_file = manifest_path.open("rb")
        except (FileNotFoundError, IsADirectoryError) as exc:
            raise NotFound("HLS manifest not found.") from exc

        return FileResponse(
            manifest_file,
            content_type="application/vnd.apple.mpegurl",
        )


class VideoSegmentView(APIView):
    """Serve individual HLS segments to authenticated users."""

    authentication_classes = [CookieJWTAuthentication]
    permission_classes = [IsAuthenticated]
    throttle_classes = []

    def get(self, request, movie_id, resolution, segment):
        """Validate the resolution and filename, then return the MPEG-TS segment."""
        if resolution not in VideoManifestView.supported_resolutions:
            raise NotFound("Resolution not found.")

        if re.fullmatch(r"[A-Za-z0-9_-]+\.ts", segment) is None:
            raise NotFound("HLS segment not found.")

        if not Video.objects.filter(pk=movie_id).exists():
            raise NotFound("Video not found.")

        segment_path = (
            settings.BASE_DIR / "hls" / str(movie_id) / resolution / segment
        )

        try:
            segment_file = segment_path.open("rb")
        except (FileNotFoundError, IsADirectoryError) as exc:
            raise NotFound("HLS segment not found.") from exc

        return FileResponse(segment_file, content_type="video/MP2T")