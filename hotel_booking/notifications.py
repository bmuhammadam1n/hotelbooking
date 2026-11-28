from typing import Protocol

class NotificationSender(Protocol):
    def send(self, guest_name: str, message: str) -> None: ...

class EmailSender:
    def send(self, guest_name: str, message: str) -> None:
        print(f"[EMAIL] To {guest_name}: {message}")

class SmsSender:
    def send(self, guest_name: str, message: str) -> None:
        print(f"[SMS] To {guest_name}: {message}")

class FakeNotificationSender:
    def __init__(self):
        self.send_called = False
        self.last_message = ""

    def send(self, guest_name: str, message: str) -> None:
        self.send_called = True
        self.last_message = message