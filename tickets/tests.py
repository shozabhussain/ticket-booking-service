from datetime import timedelta

from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from tickets.models import Booking, Event


class TicketApiTests(APITestCase):
    def make_event(self, **overrides):
        values = {
            "name": "Cloud Native Day",
            "description": "A cloud engineering event.",
            "venue": "Heilbronn",
            "event_date": timezone.now() + timedelta(days=30),
            "capacity": 2,
        }
        values.update(overrides)
        return Event.objects.create(**values)

    def test_lists_only_upcoming_non_deleted_events(self):
        visible_event = self.make_event()
        self.make_event(
            name="Past event",
            event_date=timezone.now() - timedelta(days=1),
        )
        self.make_event(name="Deleted event", is_deleted=True)

        response = self.client.get("/api/events/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["id"], str(visible_event.id))
        self.assertNotIn("booked_tickets", response.data[0])
        self.assertNotIn("available_tickets", response.data[0])

    def test_owner_can_create_an_event(self):
        response = self.client.post(
            "/api/owner/events/",
            {
                "name": "Platform Engineering Meetup",
                "description": "An evening about reliable platforms.",
                "venue": "Heilbronn",
                "event_date": "2123-01-04T18:00:00Z",
                "capacity": 400,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertNotIn("booked_tickets", response.data)
        self.assertNotIn("available_tickets", response.data)
        self.assertEqual(Event.objects.count(), 1)

    def test_event_date_must_be_in_the_future(self):
        response = self.client.post(
            "/api/owner/events/",
            {
                "name": "Past event",
                "event_date": "2020-01-04T18:00:00Z",
                "capacity": 10,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("event_date", response.data)

    def test_user_can_book_and_list_a_ticket(self):
        event = self.make_event()

        booking_response = self.client.post(
            f"/api/events/{event.id}/bookings/",
            {"user_id": "user-123"},
            format="json",
        )
        list_response = self.client.get("/api/users/user-123/bookings/")

        self.assertEqual(booking_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(list_response.data), 1)
        self.assertEqual(list_response.data[0]["event"]["id"], str(event.id))
        self.assertEqual(event.bookings.count(), 1)
        self.assertEqual(Booking.objects.count(), 1)

    def test_duplicate_booking_is_rejected_without_creating_another_booking(self):
        event = self.make_event()
        url = f"/api/events/{event.id}/bookings/"
        self.client.post(url, {"user_id": "user-123"}, format="json")

        response = self.client.post(
            url,
            {"user_id": "user-123"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(response.data["error"]["code"], "ticket_already_booked")
        self.assertEqual(event.bookings.count(), 1)
        self.assertEqual(Booking.objects.count(), 1)

    def test_sold_out_event_is_rejected(self):
        event = self.make_event(capacity=1)
        booking_url = f"/api/events/{event.id}/bookings/"
        first_response = self.client.post(
            booking_url,
            {"user_id": "first-user"},
            format="json",
        )

        response = self.client.post(
            booking_url,
            {"user_id": "second-user"},
            format="json",
        )

        self.assertEqual(first_response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(response.data["error"]["code"], "event_sold_out")
        self.assertEqual(event.bookings.count(), 1)
        self.assertEqual(Booking.objects.count(), 1)

    def test_booking_is_closed_after_event_starts(self):
        event = self.make_event(event_date=timezone.now() - timedelta(minutes=1))

        response = self.client.post(
            f"/api/events/{event.id}/bookings/",
            {"user_id": "user-123"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(response.data["error"]["code"], "booking_closed")

    def test_owner_can_view_statistics(self):
        event = self.make_event(capacity=3)
        self.client.post(
            f"/api/events/{event.id}/bookings/",
            {"user_id": "user-123"},
            format="json",
        )

        response = self.client.get(f"/api/owner/events/{event.id}/statistics/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["booked_tickets"], 1)
        self.assertEqual(response.data["available_tickets"], 2)

    def test_owner_soft_delete_preserves_ticket_history(self):
        event = self.make_event()
        self.client.post(
            f"/api/events/{event.id}/bookings/",
            {"user_id": "user-123"},
            format="json",
        )

        delete_response = self.client.delete(f"/api/owner/events/{event.id}/")
        events_response = self.client.get("/api/events/")
        bookings_response = self.client.get("/api/users/user-123/bookings/")

        self.assertEqual(delete_response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(events_response.data, [])
        self.assertEqual(len(bookings_response.data), 1)
        self.assertTrue(bookings_response.data[0]["event"]["deleted"])
        self.assertEqual(Booking.objects.count(), 1)

    def test_deleted_event_cannot_be_booked(self):
        event = self.make_event(is_deleted=True)

        response = self.client.post(
            f"/api/events/{event.id}/bookings/",
            {"user_id": "user-123"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(response.data["error"]["code"], "event_not_found")
