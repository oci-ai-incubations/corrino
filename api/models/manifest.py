# Copyright (c) 2026, Oracle and/or its affiliates.
# Licensed under the Universal Permissive License v 1.0 as shown at https://oss.oracle.com/licenses/upl.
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
        return f"Manifest {self.id} / {self.uuid}"
