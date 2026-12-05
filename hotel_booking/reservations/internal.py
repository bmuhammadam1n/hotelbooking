from __future__ import annotations
from datetime import date
from sqlalchemy import exists, func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column
from hotel_booking.reservations.domain import DateRange, Guest, Reservation
from hotel_booking.rooms import Room
from hotel_booking.reservations.booking import OverlapRejected

class InMemoryIdGenerator:
    def __init__(self) -> None:
        self._next = 101
    def next_id(self) -> str:
        res = f"R{self._next}"
        self._next += 1
        return res

class InMemoryReservationStore:
    def __init__(self) -> None:
        self._rows: list[Reservation] = []

    def has_overlap(self, room: Room, stay: DateRange) -> bool:
        return any(row.blocks(room, stay) for row in self._rows)

    def save(self, reservation: Reservation) -> None:
        if self.has_overlap(reservation.room, reservation.stay):
            raise OverlapRejected()
        self._rows.append(reservation)

    def find(self, reservation_id: str) -> Reservation | None:
        return next((row for row in self._rows if row.id == reservation_id), None)

    def count_confirmed(self, room: Room, stay: DateRange) -> int:
        return sum(1 for row in self._rows if row.blocks(room, stay))

class ReservationsTables(DeclarativeBase):
    pass

class ReservationRow(ReservationsTables):
    __tablename__ = "reservations"
    id: Mapped[str] = mapped_column(primary_key=True)
    guest_name: Mapped[str]
    guest_email: Mapped[str]
    room: Mapped[str]
    check_in: Mapped[date]
    check_out: Mapped[date]
    status: Mapped[str]

class PostgresIdGenerator:
    def __init__(self, session: Session) -> None:
        self._session = session

    def next_id(self) -> str:
        result = self._session.execute(text("SELECT nextval('reservation_id_seq')")).scalar()
        return f"R{result}"

class PostgresReservationStore:
    def __init__(self, session: Session, rooms: list[Room]) -> None:
        self._session = session
        self._rooms = {room.number: room for room in rooms}
        self._loaded: list[tuple[ReservationRow, Reservation]] = []

    def has_overlap(self, room: Room, stay: DateRange) -> bool:
        return self._session.scalar(select(exists().where(
            ReservationRow.room == room.number,
            ReservationRow.status == "Confirmed",
            ReservationRow.check_in < stay.check_out,
            stay.check_in < ReservationRow.check_out
        )))

    def save(self, reservation: Reservation) -> None:
        row = ReservationRow(
            id=reservation.id,
            guest_name=reservation.guest.name,
            guest_email=reservation.guest.email,
            room=reservation.room.number,
            check_in=reservation.stay.check_in,
            check_out=reservation.stay.check_out,
            status=reservation.status
        )
        self._session.add(row)
        try:
            self._session.flush()
        except IntegrityError as e:
            self._session.rollback()
            if "reservations_no_overlap" in str(e.orig):
                raise OverlapRejected()
            raise

    def find(self, reservation_id: str) -> Reservation | None:
        row = self._session.get(ReservationRow, reservation_id)
        if row is None:
            return None
        reservation = Reservation(
            row.id,
            Guest(row.guest_name, row.guest_email),
            self._rooms[row.room],
            DateRange(row.check_in, row.check_out)
        )
        if row.status == "Cancelled":
            reservation.cancel()
        self._loaded.append((row, reservation))
        return reservation

    def count_confirmed(self, room: Room, stay: DateRange) -> int:
        return self._session.scalar(select(func.count()).select_from(
            select(ReservationRow.id).where(
                ReservationRow.room == room.number,
                ReservationRow.status == "Confirmed",
                ReservationRow.check_in < stay.check_out,
                stay.check_in < ReservationRow.check_out
            ).subquery()
        ))

    def save_changes(self) -> None:
        for row, reservation in self._loaded:
            row.status = reservation.status
        self._session.commit()