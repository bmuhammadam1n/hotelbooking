from datetime import date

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
        return self.start_date < end and self.end_date > start