from django.utils import timezone
from rest_framework import serializers

from tickets.models import Booking, Event


class EventSerializer(serializers.ModelSerializer):
    class Meta:
        model = Event
        fields = (
            "id",
            "name",
            "description",
            "venue",
            "event_date",
            "capacity",
        )
        read_only_fields = ("id",)

    def validate_event_date(self, value):
        if value <= timezone.now():
            raise serializers.ValidationError("The event date must be in the future.")
        return value


class BookingRequestSerializer(serializers.Serializer):
    user_id = serializers.CharField(max_length=100, trim_whitespace=True)


class UserIdSerializer(serializers.Serializer):
    user_id = serializers.CharField(max_length=100, trim_whitespace=True)


class BookingEventSerializer(serializers.ModelSerializer):
    deleted = serializers.BooleanField(source="is_deleted", read_only=True)

    class Meta:
        model = Event
        fields = ("id", "name", "venue", "event_date", "deleted")


class BookingSerializer(serializers.ModelSerializer):
    event = BookingEventSerializer(read_only=True)

    class Meta:
        model = Booking
        fields = ("id", "user_id", "booked_at", "event")
