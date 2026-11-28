from datetime import date
from typing import List, Optional
from .domain import Room, Booking
from .stores import BookingStore
from .notifications import NotificationSender

class BookingService:
    def __init__(self, store: BookingStore, notifier: NotificationSender):
        self.store = store
        self.notifier = notifier
        self.rooms: List[Room] = []
        self.next_booking_id = 100

    def add_room(self, room: Room):
        self.rooms.append(room)

    def search_free_rooms(self, start: date, end: date) -> List[Room]:
        free_rooms = []
        for room in self.rooms:
            overlaps = self.store.find_overlapping(room.room_id, start, end)
            if not overlaps:
                free_rooms.append(room)
        return free_rooms

    def book_room(self, room_id: str, guest_name: str, start: date, end: date) -> str:
        if not any(r.room_id == room_id for r in self.rooms):
            return "Error: Room not found"
        
        if self.store.find_overlapping(room_id, start, end):
            return "Unavailable"
        
        booking_id = f"R{self.next_booking_id}"
        self.next_booking_id += 1
        
        new_booking = Booking(booking_id, room_id, guest_name, start, end)
        self.store.save(new_booking)
        
        # R6: Send notification on successful booking
        self.notifier.send(guest_name, f"Booking {room_id} confirmed for {guest_name}")
        
        return booking_id

    def cancel_booking(self, booking_id: str) -> bool:
        booking = self.store.find_by_id(booking_id)
        if booking and booking.is_active():
            booking.status = "Cancelled"
            return True
        return False

    def view_booking(self, booking_id: str) -> Optional[Booking]:
        return self.store.find_by_id(booking_id)