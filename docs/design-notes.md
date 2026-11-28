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