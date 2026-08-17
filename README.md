# Ticket Booking Service

A small RESTful service for maintaining events and booking one ticket per user. It implements the required challenge scope with Django REST Framework and SQLite.

## Design summary

- Users can list upcoming events, book a ticket, and list their tickets.
- An owner can create and soft-delete events and view booking statistics.
- A database uniqueness constraint prevents the same user booking an event twice.
- Booking rows are the single source of truth for ticket counts. A transaction locks the event row, counts its bookings, and creates a ticket only when capacity remains.
- Deleted events disappear from the public list and reject new bookings, while existing ticket history remains readable.
- UUIDs are used for externally visible identifiers.

The API contract is also available in [`openapi.yaml`](openapi.yaml).

## Run locally

Requirements: Python 3.10 or newer.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

The service is available at `http://127.0.0.1:8000/api/`.

## Example requests

### Create an event (owner)

```bash
curl -X POST http://127.0.0.1:8000/api/owner/events/ \
  -H 'Content-Type: application/json' \
  -d '{
    "name": "Cloud Native Day",
    "description": "A day about reliable cloud platforms",
    "venue": "Heilbronn",
    "event_date": "2123-01-04T18:00:00Z",
    "capacity": 400
  }'
```

Copy the returned `id` into the requests below.

### List available events

```bash
curl http://127.0.0.1:8000/api/events/
```

### Book a ticket

```bash
curl -X POST http://127.0.0.1:8000/api/events/<event-id>/bookings/ \
  -H 'Content-Type: application/json' \
  -d '{"user_id": "user-123"}'
```

### List a user's tickets

```bash
curl http://127.0.0.1:8000/api/users/user-123/bookings/
```

### Get event statistics (owner)

```bash
curl http://127.0.0.1:8000/api/owner/events/<event-id>/statistics/
```

### Delete an event (owner)

```bash
curl -X DELETE http://127.0.0.1:8000/api/owner/events/<event-id>/
```

## API behavior

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET` | `/api/events/` | List upcoming, non-deleted events |
| `POST` | `/api/events/{event_id}/bookings/` | Book one ticket for the supplied `user_id` |
| `GET` | `/api/users/{user_id}/bookings/` | List a user's tickets |
| `POST` | `/api/owner/events/` | Create an event |
| `DELETE` | `/api/owner/events/{event_id}/` | Soft-delete an event |
| `GET` | `/api/owner/events/{event_id}/statistics/` | Read capacity, booked, and available counts |

Booking conflicts use HTTP `409` with a stable error code such as `event_sold_out`, `ticket_already_booked`, or `booking_closed`.

## Assumptions

- An event must have a positive capacity and a future date.
- "Available events" means future events that have not been deleted. Sold-out events remain visible, while a booking attempt returns `409 event_sold_out` and the owner statistics endpoint reports remaining capacity.
- Each user can book one ticket per event. Supporting quantities would require an explicit quantity model and product rules.
- As permitted by the challenge, callers supply user IDs and owner routes are not authenticated. Authentication and authorization are intentionally out of scope.
- Deleting an event is a soft delete so previously issued tickets are not silently destroyed.
- Dates are accepted and returned as ISO 8601 timestamps and stored in UTC.

## Tests

```bash
python manage.py test
```

The tests cover owner event operations, event validation, public event filtering, successful booking, duplicate protection, capacity exhaustion, closed booking, statistics, soft deletion, and ticket-history preservation.

## Project structure

```text
config/                 Django configuration and root URLs
tickets/models.py       Event and Booking persistence rules
tickets/services.py     Transactional booking use case
tickets/serializers.py  Input validation and response representations
tickets/views.py        HTTP endpoints
tickets/tests.py        API behavior tests
openapi.yaml            API contract
```

## Deliberate tradeoffs and future improvements

SQLite makes the exercise runnable without external infrastructure. It does not provide PostgreSQL-style row locks for `select_for_update()`. For production I would use PostgreSQL, where the event-row lock serializes concurrent booking attempts, and add concurrency tests against that database engine.

Given more time, I would add:

- Real authentication and role-based authorization for user and owner operations
- Ticket cancellation and an event cancellation lifecycle with notifications
- Pagination and filters for larger event and ticket collections
- Idempotency keys for safe network retries across different client request IDs
- Audit records for owner changes
- PostgreSQL, structured logging, metrics, tracing, rate limits, and deployment health checks
- A production WSGI/ASGI server and deployment-managed migration step instead of Django's development server
