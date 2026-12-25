from django.db import models

from common.models import TimestampedModel, UUIDModel


class Manufacturer(UUIDModel, TimestampedModel):
    name = models.CharField(max_length=255)
    normalized_name = models.CharField(max_length=255, db_index=True, unique=True)
    country = models.CharField(max_length=100, blank=True, default="India")
    address = models.TextField(blank=True)
    website = models.URLField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name
