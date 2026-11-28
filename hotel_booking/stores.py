from typing import List, Optional, Protocol
from datetime import date
from .domain import Booking

class BookingStore(Protocol):
    def save(self, booking: Booking) -> None: ...
    def find_by_id(self, booking_id: str) -> Optional[Booking]: ...
    def find_overlapping(self, room_id: str, start: date, end: date) -> List[Booking]: ...

class InMemoryBookingStore:
    def __init__(self):
        self._bookings: List[Booking] = []

    def save(self, booking: Booking) -> None:
        self._bookings.append(booking)

    def find_by_id(self, booking_id: str) -> Optional[Booking]:
        for b in self._bookings:
            if b.booking_id == booking_id:
                return b
        return None

    def find_overlapping(self, room_id: str, start: date, end: date) -> List[Booking]:
        return [
            b for b in self._bookings 
            if b.room_id == room_id and b.is_active() and b.overlaps(start, end)
        ]