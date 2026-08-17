from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from tickets.models import Booking, Event
from tickets.serializers import (
    BookingRequestSerializer,
    BookingSerializer,
    EventSerializer,
    UserIdSerializer,
)
from tickets.services import BookingFailure, book_ticket


class EventListView(APIView):
    def get(self, request):
        # TODO: Add pagination and filters when the event collection grows.
        events = Event.objects.filter(
            is_deleted=False,
            event_date__gt=timezone.now(),
        )
        return Response(EventSerializer(events, many=True).data)


class OwnerEventCreateView(APIView):
    def post(self, request):
        serializer = EventSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        event = serializer.save()
        return Response(
            EventSerializer(event).data,
            status=status.HTTP_201_CREATED,
        )


class OwnerEventDeleteView(APIView):
    def delete(self, request, event_id):
        event = get_object_or_404(Event, pk=event_id)
        if not event.is_deleted:
            # TODO: Add audit records and notifications to event cancellation.
            event.is_deleted = True
            event.deleted_at = timezone.now()
            event.save(update_fields=["is_deleted", "deleted_at"])
        return Response(status=status.HTTP_204_NO_CONTENT)


class EventBookingView(APIView):
    def post(self, request, event_id):
        # TODO: Accept idempotency keys before supporting automatic client retries.
        serializer = BookingRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            booking = book_ticket(
                event_id=event_id,
                user_id=serializer.validated_data["user_id"],
            )
        except BookingFailure as error:
            return Response(
                {"error": {"code": error.code, "message": error.message}},
                status=error.status_code,
            )

        return Response(
            BookingSerializer(booking).data,
            status=status.HTTP_201_CREATED,
        )


class UserBookingListView(APIView):
    def get(self, request, user_id):
        user_serializer = UserIdSerializer(data={"user_id": user_id})
        user_serializer.is_valid(raise_exception=True)
        normalized_user_id = user_serializer.validated_data["user_id"]
        bookings = Booking.objects.filter(user_id=normalized_user_id).select_related(
            "event"
        )
        return Response(BookingSerializer(bookings, many=True).data)


class EventStatisticsView(APIView):
    def get(self, request, event_id):
        event = get_object_or_404(Event, pk=event_id)
        booked_tickets = event.bookings.count()
        return Response(
            {
                "event_id": event.id,
                "name": event.name,
                "capacity": event.capacity,
                "booked_tickets": booked_tickets,
                "available_tickets": event.capacity - booked_tickets,
                "deleted": event.is_deleted,
            }
        )
