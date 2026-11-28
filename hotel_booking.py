from datetime import date
from typing import List, Optional

class Room:
    def __init__(self, room_id: str, room_type: str):
        self.room_id = room_id
        self.room_type = room_type

class Booking:
    def __init__(self, booking_id: str, room_id: str, guest_name: str, start_date: date, end_date: date):
        self.booking_id = booking_id
        self.room_id = room_id
        self.guest_name = guest_name
        self.start_date = start_date
        self.end_date = end_date
        self.status = "Confirmed"

    def is_active(self) -> bool:
        return self.status == "Confirmed"

    def overlaps(self, start: date, end: date) -> bool:
        # Overlap occurs if one starts before the other ends, and ends after the other starts
        return self.start_date < end and self.end_date > start

class HotelBookingSystem:
    def __init__(self):
        self.rooms: List[Room] = []
        self.bookings: List[Booking] = []
        self.next_booking_id = 100

    def add_room(self, room: Room):
        self.rooms.append(room)

    def search_free_rooms(self, start: date, end: date) -> List[Room]:
        free_rooms = []
        for room in self.rooms:
            is_booked = any(
                b.room_id == room.room_id and b.is_active() and b.overlaps(start, end)
                for b in self.bookings
            )
            if not is_booked:
                free_rooms.append(room)
        return free_rooms

    def book_room(self, room_id: str, guest_name: str, start: date, end: date) -> str:
        # Check if room exists
        if not any(r.room_id == room_id for r in self.rooms):
            return "Error: Room not found"
        
        # Check for clashes
        for b in self.bookings:
            if b.room_id == room_id and b.is_active() and b.overlaps(start, end):
                return "Unavailable"
        
        # Create booking
        booking_id = f"R{self.next_booking_id}"
        self.next_booking_id += 1
        new_booking = Booking(booking_id, room_id, guest_name, start, end)
        self.bookings.append(new_booking)
        return booking_id

    def cancel_booking(self, booking_id: str) -> bool:
        for b in self.bookings:
            if b.booking_id == booking_id and b.is_active():
                b.status = "Cancelled"
                return True
        return False

    def view_booking(self, booking_id: str) -> Optional[Booking]:
        for b in self.bookings:
            if b.booking_id == booking_id:
                return b
        return None

# --- Test / Demo Execution ---
if __name__ == "__main__":
    system = HotelBookingSystem()
    system.add_room(Room("R7", "standard"))
    system.add_room(Room("R8", "deluxe"))

    # Maya books R7 for 12-14 Nov
    res1 = system.book_room("R7", "Maya", date(2023, 11, 12), date(2023, 11, 14))
    print(f"Maya's booking: {res1}")  # Expected: R100

    # Omar tries to book R7 for 13-15 Nov (Clash)
    res2 = system.book_room("R7", "Omar", date(2023, 11, 13), date(2023, 11, 15))
    print(f"Omar's booking: {res2}")  # Expected: Unavailable

    # Search free rooms for 12-14 Nov
    free = system.search_free_rooms(date(2023, 11, 12), date(2023, 11, 14))
    print(f"Free rooms 12-14 Nov: {[r.room_id for r in free]}")  # Expected: ['R8']

    # Maya cancels
    system.cancel_booking("R100")
    print(f"Maya's booking status: {system.view_booking('R100').status}")  # Expected: Cancelled