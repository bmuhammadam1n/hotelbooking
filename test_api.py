"""The six API tests: HTTP in, HTTP out, with the reservations in a list and Redis cache."""
import unittest
from contextlib import contextmanager

import redis
from fastapi.testclient import TestClient

from hotel_booking.api import create_app
from hotel_booking.api_cache import AvailabilityCache
from hotel_booking.notifications.internal import EmailNotificationSender
from hotel_booking.reservations import BookingService
from hotel_booking.reservations.internal import InMemoryReservationStore
from hotel_booking.rooms import Room

R7 = Room("R7", "Standard")
R8 = Room("R8", "Deluxe")
SEARCH = "/rooms/availability?checkIn=2026-11-12&checkOut=2026-11-14"
MAYA = {"guestName": "Maya", "guestEmail": "maya@example.com", "room": "R7", "checkIn": "2026-11-12", "checkOut": "2026-11-14"}
OMAR = {"guestName": "Omar", "guestEmail": "omar@example.com", "room": "R7", "checkIn": "2026-11-13", "checkOut": "2026-11-15"}


def new_client() -> TestClient:
    """The web app with the in-memory store and a real Redis cache."""
    service = BookingService([R7, R8], InMemoryReservationStore(), EmailNotificationSender())
    redis_client = redis.Redis(host="localhost", port=6379, db=15, decode_responses=True)  # db=15 for tests
    cache = AvailabilityCache(redis_client)
    redis_client.flushdb()  # Clear cache before each test
    
    @contextmanager
    def unit_of_work():
        yield service
    return TestClient(create_app([R7, R8], unit_of_work, cache))


class ApiTests(unittest.TestCase):
    def test_search_answers_200_with_the_free_rooms(self):
        response = new_client().get(SEARCH)
        self.assertEqual(200, response.status_code)
        self.assertEqual('{"checkIn":"2026-11-12","checkOut":"2026-11-14","rooms":[{"number":"R7","type":"Standard"},{"number":"R8","type":"Deluxe"}],"next":null}', response.text)

    def test_booking_answers_201_then_409_for_a_shared_night(self):
        client = new_client()
        first = client.post("/reservations", json=MAYA)
        self.assertEqual(201, first.status_code)
        self.assertEqual('{"id":"R101","status":"Confirmed","notificationFailed":false}', first.text)
        second = client.post("/reservations", json=OMAR)
        self.assertEqual(409, second.status_code)
        self.assertEqual("Unavailable", second.json()["title"])

    def test_wrong_dates_answer_400_with_problem_details(self):
        response = new_client().post("/reservations", json={**OMAR, "room": "R8", "checkIn": "2026-11-15", "checkOut": "2026-11-15"})
        self.assertEqual(400, response.status_code)
        self.assertEqual("application/problem+json", response.headers["content-type"])
        self.assertEqual('{"title":"InvalidDates","status":400,"detail":"checkOut must be after checkIn."}', response.text)

    def test_cancel_answers_204_then_404(self):
        client = new_client()
        client.post("/reservations", json=MAYA)
        self.assertEqual(204, client.delete("/reservations/R101").status_code)
        second = client.delete("/reservations/R101")
        self.assertEqual(404, second.status_code)
        self.assertEqual("NotFound", second.json()["title"])

    def test_cache_increases_version_after_booking(self):
        """After a booking, the cache version increases, forcing a fresh search."""
        client = new_client()
        initial_stats = client.get("/stats").json()
        initial_version = initial_stats["cache_version"]
        
        client.post("/reservations", json=MAYA)
        
        final_stats = client.get("/stats").json()
        final_version = final_stats["cache_version"]
        self.assertEqual(initial_version + 1, final_version)

    def test_cache_increases_version_after_cancellation(self):
        """After a cancellation, the cache version increases."""
        client = new_client()
        client.post("/reservations", json=MAYA)
        
        initial_stats = client.get("/stats").json()
        initial_version = initial_stats["cache_version"]
        
        client.delete("/reservations/R101")
        
        final_stats = client.get("/stats").json()
        final_version = final_stats["cache_version"]
        self.assertEqual(initial_version + 1, final_version)


if __name__ == "__main__":
    unittest.main()