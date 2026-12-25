from django.db import models

from common.models import UUIDModel
from common.validators import validate_pincode, validate_state_code


class IndianState(models.Model):
    """Canonical Indian States & Union Territories keyed by 2-digit GST state code."""

    code = models.CharField(max_length=2, primary_key=True, validators=[validate_state_code])
    name = models.CharField(max_length=100, unique=True)
    is_union_territory = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.code})"


class District(UUIDModel, models.Model):
    state = models.ForeignKey(IndianState, on_delete=models.PROTECT, related_name="districts")
    name = models.CharField(max_length=120)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["state", "name"], name="unique_state_district"),
        ]

    def __str__(self) -> str:
        return f"{self.name}, {self.state.name}"


class Pincode(models.Model):
    code = models.CharField(max_length=6, primary_key=True, validators=[validate_pincode])
    district = models.ForeignKey(District, on_delete=models.PROTECT, related_name="pincodes")
    city = models.CharField(max_length=120, blank=True)
    latitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    longitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)

    def __str__(self) -> str:
        return self.code
