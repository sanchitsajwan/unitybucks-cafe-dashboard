from __future__ import annotations

import math
from datetime import datetime
from typing import Any

from data import MENU_ITEMS


class InventoryController:
    """Pure business-logic controller for UnityBucks inventory analysis.

    This class performs inventory calculations and forecasting analysis only.
    It never deducts stock for sales. All sale-related inventory mutations
    belong exclusively to DatabaseManager.complete_sale().
    """

    OPENING_HOUR = 8
    CLOSING_HOUR = 22

    def __init__(self, db, forecaster) -> None:
        self.db = db
        self.forecaster = forecaster

        self._menu_by_id: dict[str, dict[str, Any]] = {
            item["id"]: item for item in MENU_ITEMS
        }

    def analyze_requirements(
        self,
        weekday: str,
        crowd: str,
        now: datetime | None = None,
    ) -> list[dict[str, Any]]:
        """Analyze stock against forecast demand for the remaining café day.

        If ``now`` is supplied, forecasting starts from the current integer
        hour, but never earlier than the 08:00 opening hour.

        If the current time is at or after 22:00, remaining predicted demand
        is zero.

        For every inventory ingredient:

            net_balance = current_stock - predicted_need

            recommended_order_qty =
                max(
                    0,
                    predicted_need + safety_stock - current_stock
                )

            estimated_cost =
                recommended_order_qty * cost_per_unit

        Status rules are evaluated in this order:

        1. Shortage:
           current_stock < min_threshold
           OR
           current_stock < predicted_need

        2. Overstock:
           current_stock > max_stock
           OR
           current_stock > predicted_need + max_stock * 0.85

        3. Otherwise:
           Optimal
        """
        if now is not None and not isinstance(now, datetime):
            raise TypeError("now must be a datetime instance or None.")

        inventory = self.db.get_inventory()

        if now is None:
            start_hour = self.OPENING_HOUR
            predicted_usage = (
                self.forecaster.get_predicted_ingredient_usage(
                    weekday,
                    crowd,
                    start_hour=start_hour,
                )
            )
        elif now.hour >= self.CLOSING_HOUR:
            # Café is closed, so there is no remaining demand today.
            predicted_usage = {}
        else:
            start_hour = max(
                self.OPENING_HOUR,
                now.hour,
            )

            predicted_usage = (
                self.forecaster.get_predicted_ingredient_usage(
                    weekday,
                    crowd,
                    start_hour=start_hour,
                )
            )

        analysis: list[dict[str, Any]] = []

        for item in inventory:
            ingredient = str(item["ingredient"])
            unit = str(item["unit"])

            current_stock = float(item["stock"])
            min_threshold = float(item["min_threshold"])
            safety_stock = float(item["safety_stock"])
            max_stock = float(item["max_stock"])
            cost_per_unit = float(item["cost_per_unit"])

            predicted_need = float(
                predicted_usage.get(ingredient, 0.0)
            )

            net_balance = current_stock - predicted_need

            recommended_order_qty = max(
                0.0,
                predicted_need
                + safety_stock
                - current_stock,
            )

            estimated_cost = (
                recommended_order_qty
                * cost_per_unit
            )

            if (
                current_stock < min_threshold
                or current_stock < predicted_need
            ):
                status = "Shortage"

            elif (
                current_stock > max_stock
                or current_stock
                > predicted_need + max_stock * 0.85
            ):
                status = "Overstock"

            else:
                status = "Optimal"

            analysis.append(
                {
                    "ingredient": ingredient,
                    "unit": unit,
                    "current_stock": current_stock,
                    "predicted_need": predicted_need,
                    "safety_stock": safety_stock,
                    "max_stock": max_stock,
                    "net_balance": net_balance,
                    "status": status,
                    "recommended_order_qty": recommended_order_qty,
                    "estimated_cost": estimated_cost,
                }
            )

        return analysis

    def get_stock_alerts(self) -> list[str]:
        """Return alerts for ingredients currently below minimum stock.

        This method deliberately uses current physical inventory rather than
        performing sale deductions or modifying database state.
        """
        alerts: list[str] = []

        for item in self.db.get_inventory():
            ingredient = str(item["ingredient"])
            stock = float(item["stock"])
            threshold = float(item["min_threshold"])
            unit = str(item["unit"])

            if stock < threshold:
                deficit = threshold - stock

                alerts.append(
                    f"{ingredient}: low stock — "
                    f"{stock:g} {unit} remaining, "
                    f"minimum {threshold:g} {unit} "
                    f"(short by {deficit:g} {unit})."
                )

        return alerts

    def get_makeable_portions(
        self,
        dish_id: str,
    ) -> int:
        """Return the maximum number of complete portions currently makeable.

        For each recipe ingredient i,

            portions_i =
                floor(current_stock_i / quantity_per_portion_i)

        The dish's makeable quantity is therefore

            min_i(portions_i)

        across every ingredient in its recipe.

        If any ingredient is missing or cannot supply one complete portion,
        the result is zero.

        This method is read-only. It NEVER deducts inventory.
        """
        dish = self._menu_by_id.get(dish_id)

        if dish is None:
            raise ValueError(
                f"Unknown menu item: {dish_id}"
            )

        recipe = dish.get("recipe", {})

        if not recipe:
            return 0

        inventory_rows = self.db.get_inventory()

        inventory_by_name: dict[str, dict[str, Any]] = {
            str(item["ingredient"]): item
            for item in inventory_rows
        }

        possible_portions: list[int] = []

        for ingredient, per_portion in recipe.items():
            quantity_per_portion = float(per_portion)

            if quantity_per_portion <= 0:
                raise ValueError(
                    f"Invalid recipe quantity for "
                    f"{dish['name']}: {ingredient} must "
                    f"be greater than zero."
                )

            inventory_item = inventory_by_name.get(
                ingredient
            )

            if inventory_item is None:
                return 0

            current_stock = float(
                inventory_item["stock"]
            )

            if current_stock < quantity_per_portion:
                return 0

            portions = math.floor(
                current_stock / quantity_per_portion
            )

            possible_portions.append(portions)

        if not possible_portions:
            return 0

        return max(
            0,
            min(possible_portions),
        )