"""Database layer.

Database            abstract interface the rest of the app depends on
SQLDatabase         all the shared SQL (written once)
MySQLDatabase       the real backend required by the project
SQLiteDatabase      zero-setup backend for demos and automated tests

Only the connection and the table definitions differ between MySQL and
SQLite; every query lives in SQLDatabase.
"""

from abc import ABC, abstractmethod
from datetime import date, datetime, time
from typing import List, Optional

from . import config
from .models import Alert, ConsumptionRecord, DatabaseError, WaterReading


# ------------------------------------------------------------------ helpers
def _as_datetime(value) -> datetime:
    return value if isinstance(value, datetime) else datetime.fromisoformat(str(value))


def _as_date(value) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value)[:10])


def _day_start(d: date) -> datetime:
    return datetime.combine(d, time.min)


def _day_end(d: date) -> datetime:
    return datetime.combine(d, time(23, 59, 59))


# ---------------------------------------------------------------- interface
class Database(ABC):
    @abstractmethod
    def connect(self): ...
    @abstractmethod
    def close(self): ...

    # Water_Readings
    @abstractmethod
    def add_reading(self, reading: WaterReading) -> int: ...
    @abstractmethod
    def get_readings(self, start: Optional[date] = None,
                     end: Optional[date] = None) -> List[WaterReading]: ...
    @abstractmethod
    def latest_reading(self) -> Optional[WaterReading]: ...
    @abstractmethod
    def delete_reading(self, reading_id: int) -> bool: ...

    # Consumption_Records
    @abstractmethod
    def add_consumption(self, record: ConsumptionRecord) -> int: ...
    @abstractmethod
    def get_consumption(self, start: Optional[date] = None,
                        end: Optional[date] = None) -> List[ConsumptionRecord]: ...
    @abstractmethod
    def get_consumption_on(self, day: date) -> Optional[ConsumptionRecord]: ...
    @abstractmethod
    def delete_consumption(self, record_id: int) -> bool: ...

    # Alerts
    @abstractmethod
    def add_alert(self, alert: Alert) -> int: ...
    @abstractmethod
    def get_alerts(self, start: Optional[date] = None, end: Optional[date] = None,
                   status: Optional[str] = None) -> List[Alert]: ...
    @abstractmethod
    def set_alert_status(self, alert_id: int, status: str) -> bool: ...
    @abstractmethod
    def count_alerts(self, status: Optional[str] = None) -> int: ...


# --------------------------------------------------------------- SQL layer
class SQLDatabase(Database):
    """Shared implementation. Queries are written with '?' placeholders and
    converted to the driver's style in _run()."""

    PLACEHOLDER = "?"

    def __init__(self):
        self._conn = None

    # subclasses supply these two
    @abstractmethod
    def _connect(self): ...
    @abstractmethod
    def _ddl(self) -> List[str]: ...

    def _adapt(self, value):
        return value

    # ---- connection
    def connect(self):
        self._conn = self._connect()
        for statement in self._ddl():
            self._run(statement)

    def close(self):
        if self._conn is not None:
            try:
                self._conn.close()
            except Exception:
                pass
            self._conn = None

    def _run(self, sql: str, params=(), fetch: bool = False):
        if self._conn is None:
            raise DatabaseError("Database is not connected.")
        sql = sql.replace("?", self.PLACEHOLDER)
        cursor = self._conn.cursor()
        try:
            cursor.execute(sql, tuple(self._adapt(p) for p in params))
            if fetch:
                columns = [c[0] for c in cursor.description]
                return [dict(zip(columns, row)) for row in cursor.fetchall()]
            self._conn.commit()
            return cursor.lastrowid if cursor.lastrowid else cursor.rowcount
        except Exception as exc:
            try:
                self._conn.rollback()
            except Exception:
                pass
            raise DatabaseError(f"Database error: {exc}") from exc
        finally:
            cursor.close()

    def _delete(self, table: str, id_column: str, row_id: int) -> bool:
        before = self._run(f"SELECT COUNT(*) AS n FROM {table} WHERE {id_column} = ?",
                           (row_id,), fetch=True)[0]["n"]
        if not before:
            return False
        self._run(f"DELETE FROM {table} WHERE {id_column} = ?", (row_id,))
        return True

    # ---- Water_Readings
    @staticmethod
    def _reading(row) -> WaterReading:
        return WaterReading(float(row["ph"]), float(row["tds"]), float(row["turbidity"]),
                            float(row["temperature"]), _as_datetime(row["date_time"]),
                            int(row["reading_id"]))

    def add_reading(self, reading: WaterReading) -> int:
        return self._run(
            "INSERT INTO Water_Readings (date_time, ph, tds, turbidity, temperature) "
            "VALUES (?, ?, ?, ?, ?)",
            (reading.date_time.replace(microsecond=0), reading.ph, reading.tds,
             reading.turbidity, reading.temperature))

    def get_readings(self, start=None, end=None) -> List[WaterReading]:
        sql, params = "SELECT * FROM Water_Readings", []
        clauses = []
        if start:
            clauses.append("date_time >= ?")
            params.append(_day_start(start))
        if end:
            clauses.append("date_time <= ?")
            params.append(_day_end(end))
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY date_time ASC, reading_id ASC"
        return [self._reading(r) for r in self._run(sql, params, fetch=True)]

    def latest_reading(self) -> Optional[WaterReading]:
        rows = self._run("SELECT * FROM Water_Readings "
                         "ORDER BY date_time DESC, reading_id DESC LIMIT 1", fetch=True)
        return self._reading(rows[0]) if rows else None

    def delete_reading(self, reading_id: int) -> bool:
        return self._delete("Water_Readings", "reading_id", reading_id)

    # ---- Consumption_Records
    @staticmethod
    def _consumption(row) -> ConsumptionRecord:
        return ConsumptionRecord(_as_date(row["date"]), float(row["quantity"]),
                                 int(row["record_id"]))

    def add_consumption(self, record: ConsumptionRecord) -> int:
        return self._run("INSERT INTO Consumption_Records (date, quantity) VALUES (?, ?)",
                         (record.date, record.quantity))

    def get_consumption(self, start=None, end=None) -> List[ConsumptionRecord]:
        sql, params, clauses = "SELECT * FROM Consumption_Records", [], []
        if start:
            clauses.append("date >= ?")
            params.append(start)
        if end:
            clauses.append("date <= ?")
            params.append(end)
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY date ASC"
        return [self._consumption(r) for r in self._run(sql, params, fetch=True)]

    def get_consumption_on(self, day: date) -> Optional[ConsumptionRecord]:
        rows = self._run("SELECT * FROM Consumption_Records WHERE date = ?",
                         (day,), fetch=True)
        return self._consumption(rows[0]) if rows else None

    def delete_consumption(self, record_id: int) -> bool:
        return self._delete("Consumption_Records", "record_id", record_id)

    # ---- Alerts
    @staticmethod
    def _alert(row) -> Alert:
        return Alert(_as_datetime(row["date_time"]), row["alert_type"],
                     row["description"], row["status"], int(row["alert_id"]))

    def add_alert(self, alert: Alert) -> int:
        return self._run(
            "INSERT INTO Alerts (date_time, alert_type, description, status) "
            "VALUES (?, ?, ?, ?)",
            (alert.date_time.replace(microsecond=0), alert.alert_type,
             alert.description[:255], alert.status))

    def get_alerts(self, start=None, end=None, status=None) -> List[Alert]:
        sql, params, clauses = "SELECT * FROM Alerts", [], []
        if start:
            clauses.append("date_time >= ?")
            params.append(_day_start(start))
        if end:
            clauses.append("date_time <= ?")
            params.append(_day_end(end))
        if status:
            clauses.append("status = ?")
            params.append(status)
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY date_time DESC, alert_id DESC"
        return [self._alert(r) for r in self._run(sql, params, fetch=True)]

    def set_alert_status(self, alert_id: int, status: str) -> bool:
        exists = self._run("SELECT COUNT(*) AS n FROM Alerts WHERE alert_id = ?",
                           (alert_id,), fetch=True)[0]["n"]
        if not exists:
            return False
        self._run("UPDATE Alerts SET status = ? WHERE alert_id = ?", (status, alert_id))
        return True

    def count_alerts(self, status=None) -> int:
        if status:
            rows = self._run("SELECT COUNT(*) AS n FROM Alerts WHERE status = ?",
                             (status,), fetch=True)
        else:
            rows = self._run("SELECT COUNT(*) AS n FROM Alerts", fetch=True)
        return int(rows[0]["n"])


# ------------------------------------------------------------------- MySQL
class MySQLDatabase(SQLDatabase):
    PLACEHOLDER = "%s"

    def __init__(self, settings: Optional[dict] = None):
        super().__init__()
        self.settings = dict(settings or config.MYSQL_CONFIG)

    def _connect(self):
        try:
            import mysql.connector
        except ImportError as exc:
            raise DatabaseError(
                "The MySQL driver is missing. Run: pip install mysql-connector-python\n"
                "(or set AQUASENSE_DB=sqlite to use the built-in SQLite database)."
            ) from exc
        s = self.settings
        try:
            conn = mysql.connector.connect(host=s["host"], port=s["port"],
                                           user=s["user"], password=s["password"])
            cur = conn.cursor()
            cur.execute(f"CREATE DATABASE IF NOT EXISTS `{s['database']}` "
                        "CHARACTER SET utf8mb4")
            cur.close()
            conn.database = s["database"]
            return conn
        except mysql.connector.Error as exc:
            raise DatabaseError(
                f"Could not connect to MySQL at {s['host']}:{s['port']} "
                f"as '{s['user']}': {exc}") from exc

    def _ddl(self) -> List[str]:
        return [
            """CREATE TABLE IF NOT EXISTS Water_Readings (
                   reading_id  INT AUTO_INCREMENT PRIMARY KEY,
                   date_time   DATETIME      NOT NULL,
                   ph          DECIMAL(4,2)  NOT NULL,
                   tds         DECIMAL(8,2)  NOT NULL,
                   turbidity   DECIMAL(8,2)  NOT NULL,
                   temperature DECIMAL(5,2)  NOT NULL,
                   INDEX idx_reading_time (date_time))""",
            """CREATE TABLE IF NOT EXISTS Consumption_Records (
                   record_id INT AUTO_INCREMENT PRIMARY KEY,
                   `date`    DATE          NOT NULL UNIQUE,
                   quantity  DECIMAL(10,2) NOT NULL)""",
            """CREATE TABLE IF NOT EXISTS Alerts (
                   alert_id    INT AUTO_INCREMENT PRIMARY KEY,
                   date_time   DATETIME     NOT NULL,
                   alert_type  VARCHAR(30)  NOT NULL,
                   description VARCHAR(255) NOT NULL,
                   status      VARCHAR(20)  NOT NULL DEFAULT 'ACTIVE',
                   INDEX idx_alert_time (date_time))""",
        ]


# ------------------------------------------------------------------ SQLite
class SQLiteDatabase(SQLDatabase):
    def __init__(self, path: Optional[str] = None):
        super().__init__()
        self.path = path or config.SQLITE_PATH

    def _connect(self):
        import sqlite3
        try:
            return sqlite3.connect(self.path, check_same_thread=False)
        except sqlite3.Error as exc:
            raise DatabaseError(f"Could not open SQLite database: {exc}") from exc

    def _adapt(self, value):
        if isinstance(value, datetime):
            return value.isoformat(sep=" ", timespec="seconds")
        if isinstance(value, date):
            return value.isoformat()
        return value

    def _ddl(self) -> List[str]:
        return [
            """CREATE TABLE IF NOT EXISTS Water_Readings (
                   reading_id  INTEGER PRIMARY KEY AUTOINCREMENT,
                   date_time   TEXT NOT NULL,
                   ph          REAL NOT NULL,
                   tds         REAL NOT NULL,
                   turbidity   REAL NOT NULL,
                   temperature REAL NOT NULL)""",
            """CREATE TABLE IF NOT EXISTS Consumption_Records (
                   record_id INTEGER PRIMARY KEY AUTOINCREMENT,
                   date      TEXT NOT NULL UNIQUE,
                   quantity  REAL NOT NULL)""",
            """CREATE TABLE IF NOT EXISTS Alerts (
                   alert_id    INTEGER PRIMARY KEY AUTOINCREMENT,
                   date_time   TEXT NOT NULL,
                   alert_type  TEXT NOT NULL,
                   description TEXT NOT NULL,
                   status      TEXT NOT NULL DEFAULT 'ACTIVE')""",
        ]


# ----------------------------------------------------------------- factory
def create_database() -> Database:
    """Return the backend chosen by AQUASENSE_DB (default: MySQL)."""
    if config.DB_BACKEND == "sqlite":
        return SQLiteDatabase()
    if config.DB_BACKEND == "mysql":
        return MySQLDatabase()
    raise DatabaseError(f"Unknown AQUASENSE_DB value: {config.DB_BACKEND!r} "
                        "(use 'mysql' or 'sqlite').")
