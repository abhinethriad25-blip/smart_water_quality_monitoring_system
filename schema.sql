-- AquaSense MySQL schema.
-- The app creates all of this automatically on first start, so running this
-- file is optional. It is here for documentation and for manual setup:
--     mysql -u root -p < schema.sql

CREATE DATABASE IF NOT EXISTS aquasense CHARACTER SET utf8mb4;
USE aquasense;

CREATE TABLE IF NOT EXISTS Water_Readings (
    reading_id  INT AUTO_INCREMENT PRIMARY KEY,
    date_time   DATETIME     NOT NULL,
    ph          DECIMAL(4,2) NOT NULL,
    tds         DECIMAL(8,2) NOT NULL,   -- mg/L
    turbidity   DECIMAL(8,2) NOT NULL,   -- NTU
    temperature DECIMAL(5,2) NOT NULL,   -- degrees C
    INDEX idx_reading_time (date_time)
);

CREATE TABLE IF NOT EXISTS Consumption_Records (
    record_id INT AUTO_INCREMENT PRIMARY KEY,
    `date`    DATE          NOT NULL UNIQUE,   -- one record per day
    quantity  DECIMAL(10,2) NOT NULL           -- litres
);

CREATE TABLE IF NOT EXISTS Alerts (
    alert_id    INT AUTO_INCREMENT PRIMARY KEY,
    date_time   DATETIME     NOT NULL,
    alert_type  VARCHAR(30)  NOT NULL,         -- QUALITY or CONSUMPTION
    description VARCHAR(255) NOT NULL,
    status      VARCHAR(20)  NOT NULL DEFAULT 'ACTIVE',   -- ACTIVE or ACKNOWLEDGED
    INDEX idx_alert_time (date_time)
);
