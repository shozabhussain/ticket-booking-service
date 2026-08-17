from django.contrib import admin

from tickets.models import Booking, Event


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "event_date",
        "capacity",
        "is_deleted",
    )
    list_filter = ("is_deleted", "event_date")
    search_fields = ("name", "venue")


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("user_id", "event", "booked_at")
    list_filter = ("booked_at",)
    search_fields = ("user_id", "event__name")

# Register your models here.
