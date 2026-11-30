from __future__ import annotations

import sqlite3
from datetime import date, datetime
from pathlib import Path
from typing import Any

from data import (
    EQUIPMENT_LIST,
    INITIAL_INVENTORY,
    MENU_ITEMS,
    get_db_path,
)


class DatabaseManager:
    """SQLite persistence layer for UnityBucks."""

    def __init__(self, db_path: str | None = None) -> None:
        self.db_path = db_path or get_db_path()

        # Useful when tests supply a database inside a temporary directory.
        parent = Path(self.db_path).expanduser().parent
        parent.mkdir(parents=True, exist_ok=True)

        self._menu_by_id: dict[str, dict[str, Any]] = {
            item["id"]: item for item in MENU_ITEMS
        }

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=30.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    @staticmethod
    def _timestamp() -> str:
        return datetime.now().isoformat(timespec="seconds")

    @staticmethod
    def _today_iso() -> str:
        return date.today().isoformat()

    # ------------------------------------------------------------------
    # Initialization
    # ------------------------------------------------------------------

    def initialize_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS sales (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    dish_id TEXT NOT NULL,
                    dish_name TEXT NOT NULL,
                    quantity INTEGER NOT NULL CHECK(quantity > 0),
                    unit_price REAL NOT NULL CHECK(unit_price >= 0),
                    total_price REAL NOT NULL CHECK(total_price >= 0),
                    timestamp TEXT NOT NULL,
                    voided INTEGER NOT NULL DEFAULT 0
                        CHECK(voided IN (0, 1))
                );

                CREATE TABLE IF NOT EXISTS inventory (
                    ingredient TEXT PRIMARY KEY,
                    unit TEXT NOT NULL
                        CHECK(unit IN ('g', 'ml', 'piece')),
                    stock REAL NOT NULL CHECK(stock >= 0),
                    min_threshold REAL NOT NULL CHECK(min_threshold >= 0),
                    safety_stock REAL NOT NULL CHECK(safety_stock >= 0),
                    max_stock REAL NOT NULL CHECK(max_stock >= 0),
                    cost_per_unit REAL NOT NULL CHECK(cost_per_unit >= 0)
                );

                CREATE TABLE IF NOT EXISTS stock_ledger (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ingredient TEXT NOT NULL
                        REFERENCES inventory(ingredient),
                    delta REAL NOT NULL,
                    reason TEXT NOT NULL,
                    sale_id INTEGER NULL
                        REFERENCES sales(id),
                    timestamp TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS equipment (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    status TEXT NOT NULL,
                    last_service TEXT NOT NULL,
                    service_interval_days INTEGER NOT NULL
                        CHECK(service_interval_days > 0)
                );

                CREATE TABLE IF NOT EXISTS service_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    equipment_id TEXT NOT NULL
                        REFERENCES equipment(id),
                    service_date TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS opening_conditions (
                    date TEXT PRIMARY KEY,
                    weekday TEXT NOT NULL,
                    crowd TEXT NOT NULL,
                    event_name TEXT NOT NULL DEFAULT ''
                );

                CREATE INDEX IF NOT EXISTS idx_sales_timestamp
                    ON sales(timestamp);

                CREATE INDEX IF NOT EXISTS idx_sales_dish_timestamp
                    ON sales(dish_id, timestamp);

                CREATE INDEX IF NOT EXISTS idx_stock_ledger_sale
                    ON stock_ledger(sale_id);

                CREATE INDEX IF NOT EXISTS idx_service_history_equipment
                    ON service_history(equipment_id);
                """
            )

            inventory_count = conn.execute(
                "SELECT COUNT(*) AS count FROM inventory"
            ).fetchone()["count"]

            if inventory_count == 0:
                conn.executemany(
                    """
                    INSERT INTO inventory (
                        ingredient,
                        unit,
                        stock,
                        min_threshold,
                        safety_stock,
                        max_stock,
                        cost_per_unit
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            ingredient,
                            values["unit"],
                            float(values["stock"]),
                            float(values["min_threshold"]),
                            float(values["safety_stock"]),
                            float(values["max_stock"]),
                            float(values["cost_per_unit"]),
                        )
                        for ingredient, values in INITIAL_INVENTORY.items()
                    ],
                )

            equipment_count = conn.execute(
                "SELECT COUNT(*) AS count FROM equipment"
            ).fetchone()["count"]

            if equipment_count == 0:
                conn.executemany(
                    """
                    INSERT INTO equipment (
                        id,
                        name,
                        status,
                        last_service,
                        service_interval_days
                    )
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            item["id"],
                            item["name"],
                            item["status"],
                            item["last_service"],
                            int(item["service_interval_days"]),
                        )
                        for item in EQUIPMENT_LIST
                    ],
                )

    # ------------------------------------------------------------------
    # Sales queries
    # ------------------------------------------------------------------

    def get_today_sales(self) -> dict[str, Any]:
        today = self._today_iso()

        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT
                    COALESCE(SUM(total_price), 0.0) AS revenue,
                    COALESCE(SUM(quantity), 0) AS units,
                    COUNT(*) AS transactions
                FROM sales
                WHERE substr(timestamp, 1, 10) = ?
                  AND voided = 0
                """,
                (today,),
            ).fetchone()

        return {
            "revenue": float(row["revenue"]),
            "units": int(row["units"]),
            "transactions": int(row["transactions"]),
        }

    def get_today_sales_history(self) -> list[dict[str, Any]]:
        today = self._today_iso()

        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT
                    id,
                    dish_id,
                    dish_name,
                    quantity,
                    unit_price,
                    total_price,
                    timestamp,
                    voided
                FROM sales
                WHERE substr(timestamp, 1, 10) = ?
                ORDER BY timestamp DESC, id DESC
                """,
                (today,),
            ).fetchall()

        return [dict(row) for row in rows]

    def get_hourly_actuals(
        self,
        dish_id: str | None = None,
        date: str | None = None,
    ) -> dict[int, int]:
        target_date = date or self._today_iso()

        sql = """
            SELECT
                CAST(substr(timestamp, 12, 2) AS INTEGER) AS hour,
                COALESCE(SUM(quantity), 0) AS units
            FROM sales
            WHERE substr(timestamp, 1, 10) = ?
              AND voided = 0
        """
        params: list[Any] = [target_date]

        if dish_id is not None:
            sql += " AND dish_id = ?"
            params.append(dish_id)

        sql += """
            GROUP BY CAST(substr(timestamp, 12, 2) AS INTEGER)
            ORDER BY hour
        """

        with self._connect() as conn:
            rows = conn.execute(sql, params).fetchall()

        return {
            int(row["hour"]): int(row["units"])
            for row in rows
        }

    def get_dish_actuals(
        self,
        date: str | None = None,
    ) -> dict[str, int]:
        target_date = date or self._today_iso()

        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT
                    dish_id,
                    COALESCE(SUM(quantity), 0) AS units
                FROM sales
                WHERE substr(timestamp, 1, 10) = ?
                  AND voided = 0
                GROUP BY dish_id
                ORDER BY dish_id
                """,
                (target_date,),
            ).fetchall()

        return {
            str(row["dish_id"]): int(row["units"])
            for row in rows
        }

    # ------------------------------------------------------------------
    # Inventory
    # ------------------------------------------------------------------

    def get_inventory(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT
                    ingredient,
                    unit,
                    stock,
                    min_threshold,
                    safety_stock,
                    max_stock,
                    cost_per_unit
                FROM inventory
                ORDER BY ingredient COLLATE NOCASE
                """
            ).fetchall()

        return [dict(row) for row in rows]

    def restock_item(
        self,
        ingredient: str,
        amount: float,
    ) -> None:
        try:
            amount = float(amount)
        except (TypeError, ValueError) as exc:
            raise ValueError("Restock amount must be numeric.") from exc

        if amount <= 0:
            raise ValueError("Restock amount must be greater than zero.")

        timestamp = self._timestamp()

        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")

            row = conn.execute(
                """
                SELECT ingredient
                FROM inventory
                WHERE ingredient = ?
                """,
                (ingredient,),
            ).fetchone()

            if row is None:
                raise ValueError(
                    f"Unknown inventory ingredient: {ingredient}"
                )

            conn.execute(
                """
                UPDATE inventory
                SET stock = stock + ?
                WHERE ingredient = ?
                """,
                (amount, ingredient),
            )

            conn.execute(
                """
                INSERT INTO stock_ledger (
                    ingredient,
                    delta,
                    reason,
                    sale_id,
                    timestamp
                )
                VALUES (?, ?, ?, NULL, ?)
                """,
                (
                    ingredient,
                    amount,
                    "Restock",
                    timestamp,
                ),
            )

            conn.commit()

        except Exception:
            conn.rollback()
            raise

        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Equipment
    # ------------------------------------------------------------------

    def get_equipment(self) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT
                    id,
                    name,
                    status,
                    last_service,
                    service_interval_days
                FROM equipment
                ORDER BY name COLLATE NOCASE
                """
            ).fetchall()

        return [dict(row) for row in rows]

    def log_equipment_service(
        self,
        equip_id: str,
        service_date: str,
    ) -> None:
        try:
            datetime.strptime(service_date, "%Y-%m-%d")
        except (TypeError, ValueError) as exc:
            raise ValueError(
                "service_date must use ISO YYYY-MM-DD format."
            ) from exc

        conn = self._connect()
        try:
            conn.execute("BEGIN IMMEDIATE")

            equipment = conn.execute(
                """
                SELECT id
                FROM equipment
                WHERE id = ?
                """,
                (equip_id,),
            ).fetchone()

            if equipment is None:
                raise ValueError(
                    f"Unknown equipment ID: {equip_id}"
                )

            conn.execute(
                """
                UPDATE equipment
                SET last_service = ?,
                    status = 'Operational'
                WHERE id = ?
                """,
                (service_date, equip_id),
            )

            conn.execute(
                """
                INSERT INTO service_history (
                    equipment_id,
                    service_date
                )
                VALUES (?, ?)
                """,
                (equip_id, service_date),
            )

            conn.commit()

        except Exception:
            conn.rollback()
            raise

        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Atomic sale processing
    # ------------------------------------------------------------------

    def complete_sale(
        self,
        dish_id: str,
        quantity: int,
    ) -> dict[str, Any]:
        dish = self._menu_by_id.get(dish_id)

        if dish is None:
            raise ValueError(f"Unknown menu item: {dish_id}")

        if isinstance(quantity, bool) or not isinstance(quantity, int):
            raise ValueError("Sale quantity must be an integer.")

        if quantity <= 0:
            raise ValueError("Sale quantity must be greater than zero.")

        recipe: dict[str, float] = dish["recipe"]

        required: dict[str, float] = {
            ingredient: float(per_portion) * quantity
            for ingredient, per_portion in recipe.items()
        }

        timestamp = self._timestamp()
        unit_price = float(dish["price"])
        total_price = unit_price * quantity

        conn = self._connect()

        try:
            conn.execute("BEGIN IMMEDIATE")

            inventory_rows: dict[str, sqlite3.Row] = {}

            # Validate every required ingredient before inserting the sale
            # or modifying any stock.
            for ingredient, required_amount in required.items():
                row = conn.execute(
                    """
                    SELECT
                        ingredient,
                        stock,
                        min_threshold
                    FROM inventory
                    WHERE ingredient = ?
                    """,
                    (ingredient,),
                ).fetchone()

                if row is None:
                    raise ValueError(
                        f"Recipe ingredient is missing from inventory: "
                        f"{ingredient}"
                    )

                available = float(row["stock"])

                if available + 1e-9 < required_amount:
                    raise ValueError(
                        f"Insufficient {ingredient}: "
                        f"required {required_amount:g}, "
                        f"available {available:g}."
                    )

                inventory_rows[ingredient] = row

            cursor = conn.execute(
                """
                INSERT INTO sales (
                    dish_id,
                    dish_name,
                    quantity,
                    unit_price,
                    total_price,
                    timestamp,
                    voided
                )
                VALUES (?, ?, ?, ?, ?, ?, 0)
                """,
                (
                    dish["id"],
                    dish["name"],
                    quantity,
                    unit_price,
                    total_price,
                    timestamp,
                ),
            )

            sale_id = int(cursor.lastrowid)

            alerts: list[str] = []

            for ingredient, required_amount in required.items():
                conn.execute(
                    """
                    UPDATE inventory
                    SET stock = stock - ?
                    WHERE ingredient = ?
                    """,
                    (required_amount, ingredient),
                )

                conn.execute(
                    """
                    INSERT INTO stock_ledger (
                        ingredient,
                        delta,
                        reason,
                        sale_id,
                        timestamp
                    )
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        ingredient,
                        -required_amount,
                        f"Sale: {dish['name']}",
                        sale_id,
                        timestamp,
                    ),
                )

                previous = inventory_rows[ingredient]
                remaining = (
                    float(previous["stock"]) - required_amount
                )
                threshold = float(previous["min_threshold"])

                if remaining < threshold:
                    alerts.append(
                        f"{ingredient} is below its minimum threshold "
                        f"({remaining:g} remaining)."
                    )

            conn.commit()

            return {
                "sale_id": sale_id,
                "total_price": total_price,
                "alerts": alerts,
            }

        except Exception:
            conn.rollback()
            raise

        finally:
            conn.close()

    def void_sale(self, sale_id: int) -> None:
        if isinstance(sale_id, bool) or not isinstance(sale_id, int):
            raise ValueError("sale_id must be an integer.")

        if sale_id <= 0:
            raise ValueError("sale_id must be positive.")

        timestamp = self._timestamp()

        conn = self._connect()

        try:
            conn.execute("BEGIN IMMEDIATE")

            sale = conn.execute(
                """
                SELECT
                    id,
                    dish_id,
                    dish_name,
                    quantity,
                    voided
                FROM sales
                WHERE id = ?
                """,
                (sale_id,),
            ).fetchone()

            if sale is None:
                raise ValueError(
                    f"Sale ID {sale_id} does not exist."
                )

            if int(sale["voided"]) == 1:
                raise ValueError(
                    f"Sale ID {sale_id} has already been voided."
                )

            dish = self._menu_by_id.get(str(sale["dish_id"]))

            if dish is None:
                raise ValueError(
                    "Cannot reverse sale because its menu item "
                    f"'{sale['dish_id']}' is no longer defined."
                )

            quantity = int(sale["quantity"])

            for ingredient, per_portion in dish["recipe"].items():
                restore_amount = float(per_portion) * quantity

                inventory_row = conn.execute(
                    """
                    SELECT ingredient
                    FROM inventory
                    WHERE ingredient = ?
                    """,
                    (ingredient,),
                ).fetchone()

                if inventory_row is None:
                    raise ValueError(
                        "Cannot reverse sale because recipe ingredient "
                        f"'{ingredient}' is missing from inventory."
                    )

                conn.execute(
                    """
                    UPDATE inventory
                    SET stock = stock + ?
                    WHERE ingredient = ?
                    """,
                    (restore_amount, ingredient),
                )

                conn.execute(
                    """
                    INSERT INTO stock_ledger (
                        ingredient,
                        delta,
                        reason,
                        sale_id,
                        timestamp
                    )
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        ingredient,
                        restore_amount,
                        f"Void reversal: {sale['dish_name']}",
                        sale_id,
                        timestamp,
                    ),
                )

            updated = conn.execute(
                """
                UPDATE sales
                SET voided = 1
                WHERE id = ?
                  AND voided = 0
                """,
                (sale_id,),
            )

            if updated.rowcount != 1:
                raise ValueError(
                    f"Sale ID {sale_id} could not be voided."
                )

            conn.commit()

        except Exception:
            conn.rollback()
            raise

        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Opening conditions
    # ------------------------------------------------------------------

    def get_opening_conditions(
        self,
        date: str,
    ) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT
                    date,
                    weekday,
                    crowd,
                    event_name
                FROM opening_conditions
                WHERE date = ?
                """,
                (date,),
            ).fetchone()

        return dict(row) if row is not None else None

    def save_opening_conditions(
        self,
        date: str,
        weekday: str,
        crowd: str,
        event_name: str = "",
    ) -> None:
        if not date:
            raise ValueError("date is required.")

        if not weekday:
            raise ValueError("weekday is required.")

        if not crowd:
            raise ValueError("crowd is required.")

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO opening_conditions (
                    date,
                    weekday,
                    crowd,
                    event_name
                )
                VALUES (?, ?, ?, ?)
                ON CONFLICT(date)
                DO UPDATE SET
                    weekday = excluded.weekday,
                    crowd = excluded.crowd,
                    event_name = excluded.event_name
                """,
                (
                    date,
                    weekday,
                    crowd,
                    event_name or "",
                ),
            )