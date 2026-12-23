"""Define background jobs for converting uploaded videos to HLS."""

import subprocess

from django.conf import settings

from .models import Video


def generate_hls_variants(video_id):
    """Transcode the uploaded video into 480p, 720p, and 1080p HLS variants.

    Write a video-on-demand playlist and its MPEG-TS segments to a separate
    directory for each resolution. Raise an error if FFmpeg exits unsuccessfully.
    """
    video = Video.objects.get(pk=video_id)

    for height in (480, 720, 1080):
        output_dir = settings.BASE_DIR / "hls" / str(video.pk) / f"{height}p"
        output_dir.mkdir(parents=True, exist_ok=True)

        subprocess.run(
            [
                "ffmpeg", "-nostdin", "-y",
                "-i", video.video_file.path,
                "-vf", f"scale=-2:{height}",
                "-c:v", "libx264", "-pix_fmt", "yuv420p",
                "-c:a", "aac",
                "-f", "hls", "-hls_time", "4", "-hls_playlist_type", "vod",
                "-hls_flags", "temp_file",
                "-hls_segment_filename", str(output_dir / "segment_%03d.ts"),
                str(output_dir / "index.m3u8"),
            ],
            check=True,
        )