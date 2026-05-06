-- ============================================================
--  SkyWay Airlines — Database Schema (MySQL 8.0+)
--  Aligned with ER Diagram (Images 1 & 2)
--  Run: mysql -u root -p < schema.sql
-- ============================================================

CREATE DATABASE IF NOT EXISTS airline_reservation
  CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE airline_reservation;

-- ── AIRLINE ────────────────────────────────────────────────────
-- Strong entity. PK: airline_name (per ER diagram)
-- We keep airline_id as surrogate PK for JOINs but add airline_name UNIQUE
CREATE TABLE IF NOT EXISTS airlines (
  airline_id   INT          AUTO_INCREMENT PRIMARY KEY,
  airline_name VARCHAR(100) NOT NULL UNIQUE,
  airline_code VARCHAR(10)  NOT NULL UNIQUE,
  contact_no   VARCHAR(15),
  created_at   TIMESTAMP    DEFAULT CURRENT_TIMESTAMP
);

-- ── CLASS ──────────────────────────────────────────────────────
-- Strong entity with Specialisation (Business, Economy, First).
-- PK: class_type (per ER diagram — CLASS is independent of flight)
-- We keep class_id surrogate PK; class_type + flight_no combo is unique.
CREATE TABLE IF NOT EXISTS classes (
  class_id    INT          AUTO_INCREMENT PRIMARY KEY,
  class_type  ENUM('Economy','Business','First') NOT NULL,
  fare        DECIMAL(10,2) NOT NULL,
  total_seats INT           NOT NULL DEFAULT 20,
  flight_no   VARCHAR(20)   NOT NULL,
  FOREIGN KEY (flight_no) REFERENCES flights(flight_no) ON DELETE CASCADE,
  UNIQUE KEY uq_class_flight (class_type, flight_no)
);

-- ── USER ───────────────────────────────────────────────────────
-- Strong entity. PK: username (per ER diagram)
-- All composite attributes broken into atomic columns (1NF)
CREATE TABLE IF NOT EXISTS users (
  user_id    INT           AUTO_INCREMENT PRIMARY KEY,
  username   VARCHAR(30)   NOT NULL UNIQUE,   -- PK per ER diagram
  f_name     VARCHAR(30)   NOT NULL,          -- composite Name → F_Name
  l_name     VARCHAR(30)   NOT NULL,          -- composite Name → L_Name
  dob        DATE,                            -- DOB
  age        INT,                             -- Age (can be computed from DOB)
  gender     VARCHAR(10),                     -- Gender
  mobile_no  VARCHAR(15)   UNIQUE,            -- Mobile_No (UNIQUE per ER)
  address    VARCHAR(100),                    -- Address (atomic)
  city       VARCHAR(30),                     -- Address → City  (3NF split)
  state      VARCHAR(30),                     -- Address → State (3NF split)
  pin_code   VARCHAR(10),                     -- Address → Pin_Code (3NF split)
  -- extra fields kept for app login / admin
  email      VARCHAR(100)  NOT NULL UNIQUE,
  password   VARCHAR(255)  NOT NULL,
  role       ENUM('user','admin') DEFAULT 'user',
  created_at TIMESTAMP     DEFAULT CURRENT_TIMESTAMP
);

-- ── FLIGHT ─────────────────────────────────────────────────────
-- Strong entity. PK: flight_no
-- FK: airline_name → AIRLINE, class_type → CLASS (per ER)
CREATE TABLE IF NOT EXISTS flights (
  flight_no        VARCHAR(10)  PRIMARY KEY,
  flight_name      VARCHAR(100) NOT NULL,
  source           VARCHAR(50)  NOT NULL,
  source_code      VARCHAR(5)   NOT NULL,
  destination      VARCHAR(50)  NOT NULL,
  destination_code VARCHAR(5)   NOT NULL,
  dep_time         DATETIME     NOT NULL,
  arr_time         DATETIME     NOT NULL,
  duration         VARCHAR(20),              -- computed/stored for display
  distance         INT,                      -- Distance (from ER diagram)
  seat_available   INT          NOT NULL DEFAULT 60,   -- Seat_Available (from ER)
  total_seats      INT          NOT NULL DEFAULT 60,   -- kept for capacity ref
  airline_id       INT          NOT NULL,
  status           ENUM('scheduled','delayed','cancelled','completed') DEFAULT 'scheduled',
  created_at       TIMESTAMP    DEFAULT CURRENT_TIMESTAMP,
  updated_at       TIMESTAMP    DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (airline_id) REFERENCES airlines(airline_id) ON DELETE CASCADE
);

-- ── TICKET ─────────────────────────────────────────────────────
-- Associative entity for Book & Cancel relationships.
-- PK: pnr_no  FK: flight_no, username, class_type (per ER diagram)
CREATE TABLE IF NOT EXISTS tickets (
  pnr_no           VARCHAR(15)  PRIMARY KEY,
  user_id          INT          NOT NULL,      -- maps to username FK
  flight_no        VARCHAR(10)  NOT NULL,
  class_id         INT          NOT NULL,      -- resolves class_type FK
  seat_no          VARCHAR(10)  NOT NULL,
  passenger_name   VARCHAR(100) NOT NULL,
  passenger_age    INT,
  passenger_gender ENUM('Male','Female','Other'),
  travel_date      DATE         NOT NULL,
  date_time        DATETIME     NOT NULL DEFAULT (NOW()),  -- Date_Time from ER
  status           ENUM('confirmed','cancelled','pending') DEFAULT 'confirmed',
  FOREIGN KEY (user_id)   REFERENCES users(user_id)     ON DELETE CASCADE,
  FOREIGN KEY (flight_no) REFERENCES flights(flight_no)  ON DELETE CASCADE,
  FOREIGN KEY (class_id)  REFERENCES classes(class_id)   ON DELETE CASCADE
);

-- ── PAYMENT ────────────────────────────────────────────────────
-- Weak entity dependent on TICKET. PK: transaction_id
-- FK: pnr_no → TICKET (per ER diagram)
CREATE TABLE IF NOT EXISTS payments (
  transaction_id VARCHAR(20)  PRIMARY KEY,
  pnr_no         VARCHAR(15)  NOT NULL,
  payment_mode   VARCHAR(20)  NOT NULL,
  amount         DECIMAL(10,2) NOT NULL,
  status         ENUM('success','failed','pending','refunded') DEFAULT 'pending',
  payment_date   TIMESTAMP    DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (pnr_no) REFERENCES tickets(pnr_no) ON DELETE CASCADE
);

-- ── REVIEWS ────────────────────────────────────────────────────
-- Extension table (not in ER but part of the app)
CREATE TABLE IF NOT EXISTS reviews (
  review_id      INT AUTO_INCREMENT PRIMARY KEY,
  passenger_name VARCHAR(100) NOT NULL,
  flight_no      VARCHAR(10),
  rating         TINYINT NOT NULL CHECK (rating BETWEEN 1 AND 5),
  comment        TEXT,
  review_date    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (flight_no) REFERENCES flights(flight_no) ON DELETE SET NULL
);

-- ============================================================
--  TRIGGERS
--  seat_available auto-decrements on confirmed booking,
--  auto-increments on cancellation (keeps seat count accurate)
-- ============================================================

DROP TRIGGER IF EXISTS trg_ticket_confirmed;
DROP TRIGGER IF EXISTS trg_ticket_cancelled;

DELIMITER $$

CREATE TRIGGER trg_ticket_confirmed
AFTER INSERT ON tickets
FOR EACH ROW
BEGIN
  IF NEW.status = 'confirmed' THEN
    UPDATE flights
    SET    seat_available = seat_available - 1
    WHERE  flight_no = NEW.flight_no
      AND  seat_available > 0;
  END IF;
END$$

CREATE TRIGGER trg_ticket_cancelled
AFTER UPDATE ON tickets
FOR EACH ROW
BEGIN
  IF OLD.status = 'confirmed' AND NEW.status = 'cancelled' THEN
    UPDATE flights
    SET    seat_available = seat_available + 1
    WHERE  flight_no = NEW.flight_no;
  END IF;
END$$

DELIMITER ;

-- ============================================================
--  Seed Data
-- ============================================================

INSERT IGNORE INTO airlines (airline_name, airline_code, contact_no) VALUES
  ('IndiGo',    '6E', '1800-180-3838'),
  ('Air India', 'AI', '1860-233-1407'),
  ('SpiceJet',  'SG', '1800-180-3333'),
  ('Vistara',   'UK', '1860-258-3838'),
  ('GoFirst',   'G8', '1800-2100-999');

-- Admin user (password = Admin@123)
INSERT IGNORE INTO users
  (username, f_name, l_name, dob, age, gender, mobile_no,
   address, city, state, pin_code, email, password, role)
VALUES
  ('admin', 'System', 'Administrator', '1990-01-01', 34, 'Male', '9999999999',
   '1 Airport Road', 'Mumbai', 'Maharashtra', '400001',
   'admin@skyway.com',
   '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/LewdBPj4J/HoGoAqy',
   'admin');

-- Flights
INSERT IGNORE INTO flights
  (flight_no, flight_name, source, source_code, destination, destination_code,
   dep_time, arr_time, duration, distance, seat_available, total_seats, airline_id, status)
VALUES
  ('6E-201','IndiGo Express','Mumbai','BOM','Delhi','DEL',
   DATE_ADD(NOW(),INTERVAL 1 DAY), DATE_ADD(DATE_ADD(NOW(),INTERVAL 1 DAY),INTERVAL 2 HOUR),
   '2h 00m', 1148, 60, 60, 1, 'scheduled'),

  ('6E-202','IndiGo Express','Delhi','DEL','Mumbai','BOM',
   DATE_ADD(NOW(),INTERVAL 1 DAY), DATE_ADD(DATE_ADD(NOW(),INTERVAL 1 DAY),INTERVAL 2 HOUR),
   '2h 00m', 1148, 60, 60, 1, 'scheduled'),

  ('AI-101','Air India Maharaja','Mumbai','BOM','Bangalore','BLR',
   DATE_ADD(NOW(),INTERVAL 2 DAY), DATE_ADD(DATE_ADD(NOW(),INTERVAL 2 DAY),INTERVAL 90 MINUTE),
   '1h 30m', 984, 60, 60, 2, 'scheduled'),

  ('SG-305','SpiceJet Arrow','Hyderabad','HYD','Chennai','MAA',
   DATE_ADD(NOW(),INTERVAL 3 DAY), DATE_ADD(DATE_ADD(NOW(),INTERVAL 3 DAY),INTERVAL 75 MINUTE),
   '1h 15m', 626, 60, 60, 3, 'scheduled'),

  ('UK-802','Vistara Pearl','Delhi','DEL','Kolkata','CCU',
   DATE_ADD(NOW(),INTERVAL 4 DAY), DATE_ADD(DATE_ADD(NOW(),INTERVAL 4 DAY),INTERVAL 150 MINUTE),
   '2h 30m', 1305, 60, 60, 4, 'scheduled'),

  ('6E-505','IndiGo Star','Chennai','MAA','Delhi','DEL',
   DATE_SUB(NOW(),INTERVAL 2 DAY), DATE_ADD(DATE_SUB(NOW(),INTERVAL 2 DAY),INTERVAL 170 MINUTE),
   '2h 50m', 2169, 60, 60, 1, 'completed'),

  ('AI-202','Air India Express','Bangalore','BLR','Hyderabad','HYD',
   DATE_ADD(NOW(),INTERVAL 5 DAY), DATE_ADD(DATE_ADD(NOW(),INTERVAL 5 DAY),INTERVAL 60 MINUTE),
   '1h 00m', 575, 60, 60, 2, 'scheduled'),

  ('SG-110','SpiceJet Bolt','Kolkata','CCU','Mumbai','BOM',
   DATE_ADD(NOW(),INTERVAL 6 DAY), DATE_ADD(DATE_ADD(NOW(),INTERVAL 6 DAY),INTERVAL 180 MINUTE),
   '3h 00m', 1660, 60, 60, 3, 'scheduled');

-- Classes
INSERT IGNORE INTO classes (class_type, fare, total_seats, flight_no) VALUES
  ('Economy',3500,40,'6E-201'),('Business',8500,15,'6E-201'),('First',15000,5,'6E-201'),
  ('Economy',3500,40,'6E-202'),('Business',8500,15,'6E-202'),('First',15000,5,'6E-202'),
  ('Economy',4200,40,'AI-101'),('Business',9800,15,'AI-101'),('First',18000,5,'AI-101'),
  ('Economy',2800,40,'SG-305'),('Business',7500,15,'SG-305'),
  ('Economy',5200,40,'UK-802'),('Business',11000,15,'UK-802'),('First',20000,5,'UK-802'),
  ('Economy',4100,40,'6E-505'),('Business',9200,15,'6E-505'),
  ('Economy',3800,40,'AI-202'),('Business',8800,15,'AI-202'),
  ('Economy',4600,40,'SG-110'),('Business',10500,15,'SG-110'),('First',19000,5,'SG-110');
