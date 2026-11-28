from __future__ import annotations
from hotel_booking.notifications import Confirmation

class EmailNotificationSender:
    def __init__(self) -> None:
        self.sent = 0
    def send_confirmation(self, confirmation: Confirmation) -> None:
        self.sent += 1

class SmsNotificationSender:
    def __init__(self) -> None:
        self.sent = 0
    def send_confirmation(self, confirmation: Confirmation) -> None:
        self.sent += 1