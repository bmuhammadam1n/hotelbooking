-- Enable the extension needed for the exclusion constraint
CREATE EXTENSION IF NOT EXISTS btree_gist;

CREATE TABLE rooms (
    number text PRIMARY KEY,
    type   text NOT NULL
);

-- Sequence for reservation IDs
CREATE SEQUENCE reservation_id_seq START 101;

CREATE TABLE reservations (
    id          text PRIMARY KEY DEFAULT 'R' || nextval('reservation_id_seq'),
    guest_name  text NOT NULL,
    guest_email text NOT NULL,
    room        text NOT NULL,
    check_in    date NOT NULL,
    check_out   date NOT NULL,
    status      text NOT NULL CHECK (status IN ('Confirmed', 'Cancelled')),
    CHECK (check_out > check_in),
    -- The exclusion constraint prevents overlapping confirmed bookings for the same room
    CONSTRAINT reservations_no_overlap EXCLUDE USING gist (
        room WITH =,
        daterange(check_in, check_out, '[)') WITH &&
    ) WHERE (status = 'Confirmed')
);

INSERT INTO rooms (number, type) VALUES ('R7', 'Standard'), ('R8', 'Deluxe');