# Design Notes
# P03 Design Notes
## Step 1: Why design before writing code?
- Prevents structural mistakes and costly refactoring later.
- Clarifies requirements and edge cases (like date overlaps) before logic is hardcoded.
- Ensures all team members share the same mental model of the system.
- Helps identify potential flaws (like race conditions) early in the process.


# P04 Design Notes
## Step 1: What is Refactoring?
Refactoring is the process of restructuring existing computer code **without changing its external behavior**. 
- **Goal:** Improve non-functional attributes (readability, testability, extensibility).
- **Rule:** Never add new features or change business logic during a refactoring step. Lock the behavior with tests first.


## Step 3: What our P03 code breaks
- **Single Responsibility Principle (SRP):** `BookingService` handled booking logic *and* knew how to send emails.
- **Open/Closed Principle (OCP):** Adding SMS notifications required modifying the `BookingService` code directly.
- **Dependency Inversion Principle (DIP):** `BookingService` depended on concrete classes (`list`, `EmailSender`) instead of abstractions (interfaces).


# P06 design notes

## Before
- Tests: 8 passing
- Demo: 9 lines
- Race: Double booking!

## Modules
- Rooms: Room, RoomCatalog (public) / InMemoryRoomCatalog (internal)
- Reservations: BookingService, Reservation, DateRange, Guest, BookingResult, ReservationStore (public) / InMemoryReservationStore (internal)
- Payments: PaymentStatus, PaymentService (public) / SimulatedPaymentService (internal)
- Notifications: Confirmation, NotificationSender (public) / Email + Sms senders (internal)
- main.py is the only app file that names internal code.

## Architecture rules
1. Reservations uses only the public contracts of other modules.
2. Rooms does not depend on any other module.
3. Payments and Notifications do not depend on Reservations.

## Broken on purpose
- Added `from hotel_booking.notifications.internal import EmailNotificationSender` to reservations/booking.py.
- Rule 1 failed; the message named hotel_booking.reservations.booking -> hotel_booking.notifications.internal.
- Line removed; all 3 contracts kept again.

## After
- Tests: 8 passing (same as Before)
- Demo: same 9 lines (same as Before)
- Race: still double-books (same as Before, fixed in P09)