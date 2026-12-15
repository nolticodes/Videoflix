from django.db import models

# Create your models here.

from django.db import models


class Video(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    video_file = models.FileField(upload_to="videos/")
    created_at = models.DateTimeField(auto_now_add=True)
    thumbnail = models.ImageField(upload_to="thumbnails/", blank=True)
    category = models.CharField(max_length=100, blank=True, default="")

    def __str__(self):
        return self.title