"""Handle video creation and deletion signals."""

from .models import Video
from django.dispatch import receiver
from django.db.models.signals import post_save, post_delete
import os
import django_rq
from django.db import transaction

from .tasks import generate_hls_variants

@receiver(post_save, sender=Video)
def video_post_save(sender, instance, created, using, **kwargs):
    """Queue HLS generation for a new upload after the database commit."""
    if created and instance.video_file:
        video_id = instance.pk
        transaction.on_commit(
            lambda: django_rq.get_queue("default").enqueue(
                generate_hls_variants, video_id
            ),
            using=using,
        )


@receiver(post_delete, sender=Video)
def auto_delete_file_on_delete(sender, instance, **kwargs):
    """Remove the original video file from disk if it exists."""
    if instance.video_file:
        if os.path.isfile(instance.video_file.path):
            os.remove(instance.video_file.path)