import unittest
from datetime import date
from hotel_booking.domain import Room, Booking
from hotel_booking.stores import InMemoryBookingStore
from hotel_booking.notifications import FakeNotificationSender
from hotel_booking.booking import BookingService

class TestBookingService(unittest.TestCase):
    def setUp(self):
        self.store = InMemoryBookingStore()
        self.notifier = FakeNotificationSender()
        self.service = BookingService(self.store, self.notifier)
        self.service.add_room(Room("R7", "standard"))
        self.service.add_room(Room("R8", "deluxe"))

    def test_1_search_free_rooms(self):
        free = self.service.search_free_rooms(date(2023, 11, 12), date(2023, 11, 14))
        self.assertEqual(len(free), 2)

    def test_2_book_room_success(self):
        booking_id = self.service.book_room("R7", "Maya", date(2023, 11, 12), date(2023, 11, 14))
        self.assertTrue(booking_id.startswith("R"))
        self.assertEqual(self.notifier.last_message, "Booking R7 confirmed for Maya")

    def test_3_book_room_clash(self):
        self.service.book_room("R7", "Maya", date(2023, 11, 12), date(2023, 11, 14))
        result = self.service.book_room("R7", "Omar", date(2023, 11, 13), date(2023, 11, 15))
        self.assertEqual(result, "Unavailable")

    def test_4_cancel_booking_success(self):
        bid = self.service.book_room("R7", "Maya", date(2023, 11, 12), date(2023, 11, 14))
        success = self.service.cancel_booking(bid)
        self.assertTrue(success)
        self.assertEqual(self.service.view_booking(bid).status, "Cancelled")

    def test_5_cancel_booking_not_found(self):
        success = self.service.cancel_booking("R999")
        self.assertFalse(success)

    def test_6_view_booking(self):
        bid = self.service.book_room("R8", "Omar", date(2023, 11, 20), date(2023, 11, 22))
        booking = self.service.view_booking(bid)
        self.assertEqual(booking.guest_name, "Omar")
        self.assertEqual(booking.room_id, "R8")

    def test_7_notification_sent_on_book(self):
        # Proves R6: System sends notification on successful booking
        self.service.book_room("R7", "Ali", date(2023, 12, 1), date(2023, 12, 3))
        self.assertTrue(self.notifier.send_called)

    def test_8_no_notification_on_clash(self):
        self.service.book_room("R7", "Maya", date(2023, 11, 12), date(2023, 11, 14))
        self.notifier.send_called = False # reset
        self.service.book_room("R7", "Omar", date(2023, 11, 13), date(2023, 11, 15))
        self.assertFalse(self.notifier.send_called)

if __name__ == "__main__":
    unittest.main()