from django.db import models
from django.utils import timezone


class Manifest(models.Model):
    """
    Kubernetes Manifest File Archive
    """

    created_at = models.DateTimeField(default=timezone.now)
    uuid = models.CharField(max_length=250, null=False, unique=False)
    yaml = models.TextField(null=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return "Manifest {} / {}".format(self.id, self.uuid)
