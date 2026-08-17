from uuid import UUID

from django.db import IntegrityError, transaction
from django.utils import timezone

from tickets.models import Booking, Event


class BookingFailure(Exception):
    def __init__(self, code, message, status_code):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code


def book_ticket(*, event_id: UUID, user_id: str) -> Booking:
    """Create one ticket without allowing duplicates or capacity overselling.

    The event row is locked while its bookings are counted and the new booking
    is inserted. This serializes booking attempts for the same event on
    databases that support row-level locks, such as PostgreSQL.
    """

    try:
        with transaction.atomic():
            # TODO: Add concurrent booking tests against PostgreSQL.
            event = Event.objects.select_for_update().filter(pk=event_id).first()
            if event is None or event.is_deleted:
                raise BookingFailure(
                    "event_not_found",
                    "The event does not exist.",
                    404,
                )
            if event.event_date <= timezone.now():
                raise BookingFailure(
                    "booking_closed",
                    "The event has already started.",
                    409,
                )
            if event.bookings.filter(user_id=user_id).exists():
                raise BookingFailure(
                    "ticket_already_booked",
                    "This user already has a ticket for the event.",
                    409,
                )
            if event.bookings.count() >= event.capacity:
                raise BookingFailure(
                    "event_sold_out",
                    "No tickets are available for this event.",
                    409,
                )

            booking = Booking.objects.create(event=event, user_id=user_id)
    except IntegrityError as error:
        raise BookingFailure(
            "ticket_already_booked",
            "This user already has a ticket for the event.",
            409,
        ) from error

    return booking
