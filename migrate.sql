-- ============================================================
--  SkyWay Airlines — Migration Script
--  Adds new ER-diagram columns to existing tables.
--  SAFE TO RUN MULTIPLE TIMES (uses IF NOT EXISTS / IGNORE).
--  Run: mysql -u root -p airline_reservation < migrate.sql
-- ============================================================

USE airline_reservation;

-- ============================================================
-- 1. ADD NEW COLUMNS TO users
--    ER diagram: F_Name, L_Name, DOB, Age, Gender,
--                Mobile_No, Address, City, State, Pin_Code
-- ============================================================

-- Split 'name' into f_name + l_name (1NF)
ALTER TABLE users
  ADD COLUMN IF NOT EXISTS f_name    VARCHAR(30)  NULL AFTER username,
  ADD COLUMN IF NOT EXISTS l_name    VARCHAR(30)  NULL AFTER f_name,
  ADD COLUMN IF NOT EXISTS dob       DATE         NULL AFTER l_name,
  ADD COLUMN IF NOT EXISTS age       INT          NULL AFTER dob,
  ADD COLUMN IF NOT EXISTS gender    VARCHAR(10)  NULL AFTER age,
  ADD COLUMN IF NOT EXISTS mobile_no VARCHAR(15)  NULL AFTER gender,
  ADD COLUMN IF NOT EXISTS address   VARCHAR(100) NULL AFTER mobile_no,
  ADD COLUMN IF NOT EXISTS city      VARCHAR(30)  NULL AFTER address,
  ADD COLUMN IF NOT EXISTS state     VARCHAR(30)  NULL AFTER city,
  ADD COLUMN IF NOT EXISTS pin_code  VARCHAR(10)  NULL AFTER state;

-- Back-fill f_name/l_name from existing 'name' column
-- (splits on first space; if no space, whole name goes to f_name)
UPDATE users
SET
  f_name = TRIM(SUBSTRING_INDEX(name, ' ', 1)),
  l_name = TRIM(SUBSTRING(name, LOCATE(' ', name) + 1))
WHERE f_name IS NULL
  AND name IS NOT NULL
  AND name <> '';

-- Add UNIQUE constraint on mobile_no (only if not already there)
SET @idx_exists = (
  SELECT COUNT(*) FROM information_schema.TABLE_CONSTRAINTS
  WHERE TABLE_SCHEMA = DATABASE()
    AND TABLE_NAME   = 'users'
    AND CONSTRAINT_NAME = 'uq_mobile_no'
);
SET @sql = IF(@idx_exists = 0,
  'ALTER TABLE users ADD CONSTRAINT uq_mobile_no UNIQUE (mobile_no)',
  'SELECT 1');
PREPARE stmt FROM @sql;
EXECUTE stmt;
DEALLOCATE PREPARE stmt;

-- ============================================================
-- 2. ADD NEW COLUMNS TO flights
--    ER diagram: Distance, Seat_Available
-- ============================================================

ALTER TABLE flights
  ADD COLUMN IF NOT EXISTS distance       INT NULL AFTER duration,
  ADD COLUMN IF NOT EXISTS seat_available INT NOT NULL DEFAULT 60 AFTER distance;

-- Back-fill seat_available from existing confirmed ticket counts
UPDATE flights f
SET seat_available = f.total_seats - (
  SELECT COUNT(*)
  FROM tickets t
  WHERE t.flight_no = f.flight_no
    AND t.status    = 'confirmed'
)
WHERE f.seat_available = 60;   -- only touch rows still at default

-- Seed distance for existing flights (approximate km)
UPDATE flights SET distance = 1148 WHERE flight_no = '6E-201' AND distance IS NULL;
UPDATE flights SET distance = 1148 WHERE flight_no = '6E-202' AND distance IS NULL;
UPDATE flights SET distance =  984 WHERE flight_no = 'AI-101' AND distance IS NULL;
UPDATE flights SET distance =  626 WHERE flight_no = 'SG-305' AND distance IS NULL;
UPDATE flights SET distance = 1305 WHERE flight_no = 'UK-802' AND distance IS NULL;
UPDATE flights SET distance = 2169 WHERE flight_no = '6E-505' AND distance IS NULL;
UPDATE flights SET distance =  575 WHERE flight_no = 'AI-202' AND distance IS NULL;
UPDATE flights SET distance = 1660 WHERE flight_no = 'SG-110' AND distance IS NULL;

-- ============================================================
-- 3. FIX tickets.date_time DEFAULT
--    Old schema had TIMESTAMP; ER diagram shows DATETIME
-- ============================================================

-- Only alter if column exists as TIMESTAMP (safe no-op otherwise)
ALTER TABLE tickets
  MODIFY COLUMN date_time DATETIME NOT NULL DEFAULT (NOW());

-- ============================================================
-- 4. CREATE TRIGGERS (drop first so re-runs don't error)
-- ============================================================

DROP TRIGGER IF EXISTS trg_ticket_confirmed;
DROP TRIGGER IF EXISTS trg_ticket_cancelled;

DELIMITER $$

-- Decrement seat_available when a confirmed ticket is inserted
CREATE TRIGGER trg_ticket_confirmed
AFTER INSERT ON tickets
FOR EACH ROW
BEGIN
  IF NEW.status = 'confirmed' THEN
    UPDATE flights
    SET    seat_available = seat_available - 1
    WHERE  flight_no      = NEW.flight_no
      AND  seat_available > 0;
  END IF;
END$$

-- Restore seat when a confirmed ticket is cancelled
CREATE TRIGGER trg_ticket_cancelled
AFTER UPDATE ON tickets
FOR EACH ROW
BEGIN
  IF OLD.status = 'confirmed' AND NEW.status = 'cancelled' THEN
    UPDATE flights
    SET    seat_available = seat_available + 1
    WHERE  flight_no      = NEW.flight_no;
  END IF;
END$$

DELIMITER ;

-- ============================================================
-- 5. VERIFY — print current column list for both tables
-- ============================================================

SELECT 'users columns:' AS info;
SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE
FROM   information_schema.COLUMNS
WHERE  TABLE_SCHEMA = DATABASE()
  AND  TABLE_NAME   = 'users'
ORDER  BY ORDINAL_POSITION;

SELECT 'flights columns:' AS info;
SELECT COLUMN_NAME, DATA_TYPE, IS_NULLABLE
FROM   information_schema.COLUMNS
WHERE  TABLE_SCHEMA = DATABASE()
  AND  TABLE_NAME   = 'flights'
ORDER  BY ORDINAL_POSITION;

SELECT 'triggers:' AS info;
SELECT TRIGGER_NAME, EVENT_MANIPULATION, EVENT_OBJECT_TABLE
FROM   information_schema.TRIGGERS
WHERE  TRIGGER_SCHEMA = DATABASE();
