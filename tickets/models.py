import uuid

from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q


class Event(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    venue = models.CharField(max_length=200, blank=True)
    event_date = models.DateTimeField(db_index=True)
    capacity = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    is_deleted = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["event_date", "name"]
        constraints = [
            models.CheckConstraint(
                condition=Q(capacity__gte=1),
                name="event_capacity_at_least_one",
            ),
        ]

    def __str__(self):
        return self.name


# TODO: Add cancellation state and timestamps when ticket cancellation is defined.
class Booking(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event = models.ForeignKey(
        Event,
        on_delete=models.PROTECT,
        related_name="bookings",
    )
    user_id = models.CharField(max_length=100, db_index=True)
    booked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-booked_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["event", "user_id"],
                name="one_ticket_per_user_per_event",
            ),
        ]

    def __str__(self):
        return f"{self.user_id} - {self.event.name}"

# Create your models here.
