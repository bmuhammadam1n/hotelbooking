import sys
import threading
from datetime import date
from hotel_booking.domain import Room
from hotel_booking.stores import InMemoryBookingStore
from hotel_booking.notifications import EmailSender, SmsSender
from hotel_booking.booking import BookingService

def run_demo():
    print("--- Running Hotel Booking Demo ---")
    store = InMemoryBookingStore()
    # Benefit: We can easily swap EmailSender for SmsSender without touching BookingService!
    notifier = EmailSender() 
    service = BookingService(store, notifier)
    
    service.add_room(Room("R7", "standard"))
    service.add_room(Room("R8", "deluxe"))

    print("1. Maya books R7 for 12-14 Nov:")
    res1 = service.book_room("R7", "Maya", date(2023, 11, 12), date(2023, 11, 14))
    print(f"   Result: {res1}")

    print("\n2. Omar tries to book R7 for 13-15 Nov (Clash):")
    res2 = service.book_room("R7", "Omar", date(2023, 11, 13), date(2023, 11, 15))
    print(f"   Result: {res2}")

    print("\n3. Free rooms for 12-14 Nov:")
    free = service.search_free_rooms(date(2023, 11, 12), date(2023, 11, 14))
    print(f"   Result: {[r.room_id for r in free]}")

    print("\n4. Maya cancels:")
    service.cancel_booking("R100")
    print(f"   Result: {service.view_booking('R100').status}")

def run_race():
    print("\n--- Running Race Condition Demo ---")
    store = InMemoryBookingStore()
    service = BookingService(store, EmailSender())
    service.add_room(Room("R7", "standard"))

    def book_maya():
        res = service.book_room("R7", "Maya", date(2023, 11, 12), date(2023, 11, 14))
        print(f"Maya got: {res}")

    def book_omar():
        res = service.book_room("R7", "Omar", date(2023, 11, 12), date(2023, 11, 14))
        print(f"Omar got: {res}")

    t1 = threading.Thread(target=book_maya)
    t2 = threading.Thread(target=book_omar)
    
    t1.start()
    t2.start()
    t1.join()
    t2.join()
    
    # Check if double booking occurred
    overlaps = store.find_overlapping("R7", date(2023, 11, 12), date(2023, 11, 14))
    if len(overlaps) > 1:
        print("Double booking!")
    else:
        print("Race condition avoided (or didn't trigger this time).")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--race":
        run_race()
    else:
        run_demo()