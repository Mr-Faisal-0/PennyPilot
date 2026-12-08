"""Database connection and schema management for PennyPilot.

Supports MySQL (via PyMySQL) as the primary production database and SQLite
as a lightweight embedded adapter for automated CI and offline testing.
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Iterator

import pymysql
from pymysql.constants import CLIENT
from pymysql.cursors import DictCursor


DEFAULT_CATEGORIES: list[tuple[str, str, str, str]] = [
    ("Food", "expense", "#F97316", "utensils"),
    ("Travel", "expense", "#0EA5E9", "car"),
    ("Education", "expense", "#8B5CF6", "book"),
    ("Shopping", "expense", "#EC4899", "shopping-bag"),
    ("Utilities & Bills", "expense", "#EAB308", "zap"),
    ("Housing & Rent", "expense", "#6366F1", "home"),
    ("Entertainment", "expense", "#14B8A6", "film"),
    ("Health & Wellness", "expense", "#EF4444", "heart"),
    ("Salary", "income", "#10B981", "briefcase"),
    ("Freelance & Stipend", "income", "#059669", "laptop"),
    ("Investments & Returns", "income", "#22C55E", "trending-up"),
    ("Other", "both", "#64748B", "layers"),
]


SQLITE_SCHEMA_STATEMENTS: list[str] = [
    """
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL UNIQUE,
        password_hash TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        type TEXT NOT NULL DEFAULT 'expense',
        color TEXT NOT NULL DEFAULT '#10B981',
        icon TEXT NOT NULL DEFAULT 'tag',
        is_default INTEGER NOT NULL DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS transactions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        category_id INTEGER NOT NULL,
        title TEXT NOT NULL,
        type TEXT NOT NULL,
        amount REAL NOT NULL,
        txn_date TEXT NOT NULL,
        payment_method TEXT NOT NULL DEFAULT 'UPI',
        notes TEXT NOT NULL DEFAULT '',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
        FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE RESTRICT
    )
    """,
    "CREATE INDEX IF NOT EXISTS idx_txn_user_date ON transactions(user_id, txn_date)",
    "CREATE INDEX IF NOT EXISTS idx_txn_user_category ON transactions(user_id, category_id)",
    "CREATE INDEX IF NOT EXISTS idx_txn_amount ON transactions(amount)",
    """
    CREATE TABLE IF NOT EXISTS budgets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        category_id INTEGER NOT NULL,
        month TEXT NOT NULL,
        monthly_limit REAL NOT NULL,
        alert_threshold REAL NOT NULL DEFAULT 80.00,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
        FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE CASCADE,
        UNIQUE(user_id, category_id, month)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS notifications (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        budget_id INTEGER NULL,
        message TEXT NOT NULL,
        level TEXT NOT NULL DEFAULT 'warning',
        status TEXT NOT NULL DEFAULT 'processed',
        is_read INTEGER NOT NULL DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
        FOREIGN KEY (budget_id) REFERENCES budgets(id) ON DELETE SET NULL
    )
    """,
]


MYSQL_SCHEMA_STATEMENTS: list[str] = [
    """
    CREATE TABLE IF NOT EXISTS users (
        id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(120) NOT NULL,
        email VARCHAR(190) NOT NULL UNIQUE,
        password_hash VARCHAR(255) NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    """
    CREATE TABLE IF NOT EXISTS categories (
        id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(80) NOT NULL UNIQUE,
        type ENUM('expense', 'income', 'both') NOT NULL DEFAULT 'expense',
        color VARCHAR(16) NOT NULL DEFAULT '#10B981',
        icon VARCHAR(32) NOT NULL DEFAULT 'tag',
        is_default BOOLEAN NOT NULL DEFAULT TRUE,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    """
    CREATE TABLE IF NOT EXISTS transactions (
        id INT AUTO_INCREMENT PRIMARY KEY,
        user_id INT NOT NULL,
        category_id INT NOT NULL,
        title VARCHAR(180) NOT NULL,
        type ENUM('income', 'expense') NOT NULL,
        amount DECIMAL(12, 2) NOT NULL,
        txn_date DATE NOT NULL,
        payment_method VARCHAR(50) NOT NULL DEFAULT 'UPI',
        notes VARCHAR(500) NOT NULL DEFAULT '',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
        CONSTRAINT fk_transactions_user FOREIGN KEY (user_id)
            REFERENCES users(id) ON DELETE CASCADE,
        CONSTRAINT fk_transactions_category FOREIGN KEY (category_id)
            REFERENCES categories(id) ON DELETE RESTRICT,
        INDEX idx_txn_user_date (user_id, txn_date),
        INDEX idx_txn_user_category (user_id, category_id),
        INDEX idx_txn_amount (amount)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    """
    CREATE TABLE IF NOT EXISTS budgets (
        id INT AUTO_INCREMENT PRIMARY KEY,
        user_id INT NOT NULL,
        category_id INT NOT NULL,
        month CHAR(7) NOT NULL,
        monthly_limit DECIMAL(12, 2) NOT NULL,
        alert_threshold DECIMAL(5, 2) NOT NULL DEFAULT 80.00,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        CONSTRAINT fk_budgets_user FOREIGN KEY (user_id)
            REFERENCES users(id) ON DELETE CASCADE,
        CONSTRAINT fk_budgets_category FOREIGN KEY (category_id)
            REFERENCES categories(id) ON DELETE CASCADE,
        UNIQUE KEY uq_user_category_month (user_id, category_id, month),
        INDEX idx_budget_user_month (user_id, month)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
    """
    CREATE TABLE IF NOT EXISTS notifications (
        id INT AUTO_INCREMENT PRIMARY KEY,
        user_id INT NOT NULL,
        budget_id INT NULL,
        message VARCHAR(320) NOT NULL,
        level ENUM('info', 'warning', 'critical') NOT NULL DEFAULT 'warning',
        status ENUM('pending', 'processed') NOT NULL DEFAULT 'processed',
        is_read BOOLEAN NOT NULL DEFAULT FALSE,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        CONSTRAINT fk_notifications_user FOREIGN KEY (user_id)
            REFERENCES users(id) ON DELETE CASCADE,
        CONSTRAINT fk_notifications_budget FOREIGN KEY (budget_id)
            REFERENCES budgets(id) ON DELETE SET NULL,
        INDEX idx_notifications_user_read (user_id, is_read, created_at)
    ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
    """,
]


def _normalize_value(value: Any) -> Any:
    """Convert MySQL driver types (Decimal, date, datetime) into JSON-safe primitives."""
    if isinstance(value, Decimal):
        return round(float(value), 2)
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M:%S")
    if isinstance(value, date):
        return value.isoformat()
    return value


def _normalize_row(row: dict[str, Any] | sqlite3.Row | None) -> dict[str, Any] | None:
    if row is None:
        return None
    mapping = dict(row)
    return {k: _normalize_value(v) for k, v in mapping.items()}


class DatabaseManager:
    """Unified database adapter abstracting MySQL (PyMySQL) and SQLite."""

    def __init__(self, config: Any) -> None:
        self.backend: str = getattr(config, "DB_BACKEND", "mysql").lower()
        self.config = config
        self._memory_conn: sqlite3.Connection | None = None

    def _adapt_sql(self, sql: str) -> str:
        """Convert `%s` placeholders to `?` when executing against SQLite."""
        if self.backend == "sqlite":
            return sql.replace("%s", "?")
        return sql

    def _connect_sqlite(self) -> sqlite3.Connection:
        path = getattr(self.config, "SQLITE_PATH", ":memory:")
        if path == ":memory:":
            if self._memory_conn is None:
                self._memory_conn = sqlite3.connect(":memory:", check_same_thread=False)
                self._memory_conn.row_factory = sqlite3.Row
                self._memory_conn.execute("PRAGMA foreign_keys = ON")
            return self._memory_conn

        conn = sqlite3.connect(path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _connect_mysql(self, include_db: bool = True) -> pymysql.connections.Connection:
        kwargs: dict[str, Any] = {
            "host": self.config.MYSQL_HOST,
            "port": int(self.config.MYSQL_PORT),
            "user": self.config.MYSQL_USER,
            "password": self.config.MYSQL_PASSWORD,
            "charset": "utf8mb4",
            "cursorclass": DictCursor,
            "client_flag": CLIENT.FOUND_ROWS,
            "connect_timeout": 5,
            "read_timeout": 15,
            "write_timeout": 15,
            "autocommit": False,
        }
        if include_db:
            kwargs["database"] = self.config.MYSQL_DATABASE
        try:
            return pymysql.connect(**kwargs)
        except pymysql.err.OperationalError as exc:
            raise RuntimeError(
                f"Could not connect to MySQL at {self.config.MYSQL_HOST}:{self.config.MYSQL_PORT} "
                f"({exc}). Start MySQL or set DB_BACKEND=sqlite in .env for embedded dev mode."
            ) from exc

    @contextmanager
    def connection(self) -> Iterator[Any]:
        """Yield a database connection with automatic commit/rollback."""
        if self.backend == "sqlite":
            conn = self._connect_sqlite()
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                if getattr(self.config, "SQLITE_PATH", ":memory:") != ":memory:":
                    conn.close()
        else:
            conn = self._connect_mysql(include_db=True)
            try:
                yield conn
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def init_schema(self) -> None:
        """Create database (MySQL), all 5 relational tables, and default categories."""
        if self.backend == "mysql":
            root_conn = self._connect_mysql(include_db=False)
            try:
                with root_conn.cursor() as cur:
                    cur.execute(
                        f"CREATE DATABASE IF NOT EXISTS `{self.config.MYSQL_DATABASE}` "
                        "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                    )
                root_conn.commit()
            finally:
                root_conn.close()

            with self.connection() as conn:
                with conn.cursor() as cur:
                    for stmt in MYSQL_SCHEMA_STATEMENTS:
                        cur.execute(stmt)
                    for name, cat_type, color, icon in DEFAULT_CATEGORIES:
                        cur.execute(
                            "INSERT IGNORE INTO categories (name, type, color, icon, is_default) "
                            "VALUES (%s, %s, %s, %s, %s)",
                            (name, cat_type, color, icon, True),
                        )
        else:
            with self.connection() as conn:
                for stmt in SQLITE_SCHEMA_STATEMENTS:
                    conn.execute(stmt)
                for name, cat_type, color, icon in DEFAULT_CATEGORIES:
                    conn.execute(
                        "INSERT OR IGNORE INTO categories (name, type, color, icon, is_default) "
                        "VALUES (?, ?, ?, ?, ?)",
                        (name, cat_type, color, icon, 1),
                    )

    def fetch_all(self, sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
        query = self._adapt_sql(sql)
        with self.connection() as conn:
            if self.backend == "sqlite":
                rows = conn.execute(query, params).fetchall()
                return [_normalize_row(r) for r in rows if r is not None]
            with conn.cursor() as cur:
                cur.execute(query, params)
                return [_normalize_row(r) for r in cur.fetchall() if r is not None]

    def fetch_one(self, sql: str, params: tuple[Any, ...] = ()) -> dict[str, Any] | None:
        query = self._adapt_sql(sql)
        with self.connection() as conn:
            if self.backend == "sqlite":
                row = conn.execute(query, params).fetchone()
                return _normalize_row(row)
            with conn.cursor() as cur:
                cur.execute(query, params)
                return _normalize_row(cur.fetchone())

    def execute(self, sql: str, params: tuple[Any, ...] = ()) -> int:
        """Execute INSERT/UPDATE/DELETE and return lastrowid (for INSERT) or rowcount."""
        query = self._adapt_sql(sql)
        with self.connection() as conn:
            if self.backend == "sqlite":
                cur = conn.execute(query, params)
                return cur.lastrowid if query.lstrip().upper().startswith("INSERT") else cur.rowcount
            with conn.cursor() as cur:
                cur.execute(query, params)
                return cur.lastrowid if query.lstrip().upper().startswith("INSERT") else cur.rowcount

    def close(self) -> None:
        if self._memory_conn is not None:
            self._memory_conn.close()
            self._memory_conn = None
