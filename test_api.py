"""The API tests + 3 queue tests."""
import threading
import unittest
import datetime
from contextlib import contextmanager

import redis
from fastapi.testclient import TestClient

from hotel_booking.api import create_app
from hotel_booking.api_cache import AvailabilityCache
from hotel_booking.notifications import Confirmation
from hotel_booking.notifications.internal import QueuedNotificationSender
from hotel_booking.reservations.internal import InMemoryReservationStore
from hotel_booking.reservations import BookingService
from hotel_booking.rooms import Room

R7 = Room("R7", "Standard")
R8 = Room("R8", "Deluxe")
SEARCH = "/rooms/availability?checkIn=2026-11-12&checkOut=2026-11-14"
MAYA = {"guestName": "Maya", "guestEmail": "maya@example.com", "room": "R7", "checkIn": "2026-11-12", "checkOut": "2026-11-14"}
OMAR = {"guestName": "Omar", "guestEmail": "omar@example.com", "room": "R7", "checkIn": "2026-11-13", "checkOut": "2026-11-15"}

class TestIdGenerator:
    def __init__(self):
        self._next = 101
    def next_id(self) -> str:
        res = f"R{self._next}"
        self._next += 1
        return res

def new_client() -> TestClient:
    notifier = QueuedNotificationSender(maxsize=10, worker_delay=0.01)
    service = BookingService([R7, R8], InMemoryReservationStore(), notifier, TestIdGenerator())
    redis_client = redis.Redis(host="localhost", port=6379, db=15, decode_responses=True)
    cache = AvailabilityCache(redis_client)
    redis_client.flushdb()
    
    @contextmanager
    def unit_of_work():
        yield service
    return TestClient(create_app([R7, R8], unit_of_work, cache, notifier))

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
        client = new_client()
        initial_version = client.get("/stats").json()["cache_version"]
        client.post("/reservations", json=MAYA)
        final_version = client.get("/stats").json()["cache_version"]
        self.assertEqual(initial_version + 1, final_version)

    def test_cache_increases_version_after_cancellation(self):
        client = new_client()
        client.post("/reservations", json=MAYA)
        initial_version = client.get("/stats").json()["cache_version"]
        client.delete("/reservations/R101")
        final_version = client.get("/stats").json()["cache_version"]
        self.assertEqual(initial_version + 1, final_version)

    def test_concurrent_bookings_one_succeeds_one_fails(self):
        client = new_client()
        results = []
        def book(guest_name: str, guest_email: str):
            payload = {"guestName": guest_name, "guestEmail": guest_email, "room": "R7", "checkIn": "2026-11-12", "checkOut": "2026-11-14"}
            response = client.post("/reservations", json=payload)
            results.append(response.status_code)

        t1 = threading.Thread(target=book, args=("Maya", "maya@example.com"))
        t2 = threading.Thread(target=book, args=("Omar", "omar@example.com"))
        t1.start()
        t2.start()
        t1.join()
        t2.join()
        
        self.assertIn(201, results)
        self.assertIn(409, results)
        self.assertEqual(len(results), 2)

    def test_stats_endpoint_returns_queries_and_version(self):
        client = new_client()
        response = client.get("/stats")
        self.assertEqual(200, response.status_code)
        data = response.json()
        self.assertIn("queries", data)
        self.assertIn("cache_version", data)

    def test_stats_endpoint_includes_notification_counters(self):
        client = new_client()
        response = client.get("/stats")
        self.assertEqual(200, response.status_code)
        data = response.json()
        self.assertIn("notifications", data)
        self.assertIn("enqueued", data["notifications"])

    def test_successful_booking_increments_enqueued_counter(self):
        client = new_client()
        initial = client.get("/stats").json()["notifications"]["enqueued"]
        client.post("/reservations", json=MAYA)
        final = client.get("/stats").json()["notifications"]["enqueued"]
        self.assertEqual(initial + 1, final)

    def test_queued_sender_refuses_when_full_without_raising(self):
        sender = QueuedNotificationSender(maxsize=1, worker_delay=10.0)
        conf = Confirmation("R999", "test@test.com", "R7", datetime.date(2026, 11, 12), datetime.date(2026, 11, 14))
        
        sender.send_confirmation(conf)
        self.assertEqual(sender.counts.enqueued, 1)
        self.assertEqual(sender.counts.refused, 0)
        
        sender.send_confirmation(conf)
        self.assertEqual(sender.counts.enqueued, 1)
        self.assertEqual(sender.counts.refused, 1)
        
        sender.stop_and_drain()

if __name__ == "__main__":
    unittest.main()