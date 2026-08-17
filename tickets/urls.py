from django.urls import path

from tickets.views import (
    EventBookingView,
    EventListView,
    EventStatisticsView,
    OwnerEventCreateView,
    OwnerEventDeleteView,
    UserBookingListView,
)

urlpatterns = [
    path("events/", EventListView.as_view(), name="event-list"),
    path(
        "events/<uuid:event_id>/bookings/",
        EventBookingView.as_view(),
        name="event-booking-create",
    ),
    path(
        "users/<str:user_id>/bookings/",
        UserBookingListView.as_view(),
        name="user-booking-list",
    ),
    # TODO: Protect all owner routes with authentication and role-based access.
    path(
        "owner/events/",
        OwnerEventCreateView.as_view(),
        name="owner-event-create",
    ),
    path(
        "owner/events/<uuid:event_id>/",
        OwnerEventDeleteView.as_view(),
        name="owner-event-delete",
    ),
    path(
        "owner/events/<uuid:event_id>/statistics/",
        EventStatisticsView.as_view(),
        name="owner-event-statistics",
    ),
]
