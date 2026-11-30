from __future__ import annotations

from datetime import datetime
from typing import Any

import numpy as np

from data import (
    CROWD_MULTIPLIERS,
    MENU_ITEMS,
    NONVEG_DAY_MULTIPLIER,
    WEEKDAY_MULTIPLIERS,
)


class DemandForecaster:
    """
    Deterministic synthetic demand forecaster for the UnityBucks demo.

    This class is NOT a machine-learning model and is NOT trained on real
    customer data. Demand is generated mathematically from configurable
    baselines, Gaussian rush-hour peaks, and deterministic multipliers.

    For a dish d at time t, the unrounded demand model is

        D_d(t) =
            [B_d(t) + sum_k G_{d,k}(t)]
            * W
            * C
            * N_d

    where:

        B_d(t)
            is the sinusoidally modulated baseline demand;

        G_{d,k}(t)
            is the kth Gaussian demand peak;

        W
            is the weekday multiplier;

        C
            is the crowd-condition multiplier;

        N_d
            is the piecewise non-vegetarian multiplier.

    The operating-hours rule is

        D*_d(t) = D_d(t),   8 <= t < 22
                  0,        otherwise.

    Final hourly predictions are deterministic nonnegative integers obtained
    by rounding the nonnegative mathematical demand to the nearest integer.
    """

    OPENING_HOUR = 8
    CLOSING_HOUR = 22

    NONVEG_REDUCED_DAYS = {
        "Tuesday",
        "Thursday",
        "Saturday",
    }

    def __init__(self) -> None:
        self._menu_by_id: dict[str, dict[str, Any]] = {
            item["id"]: item for item in MENU_ITEMS
        }

    @staticmethod
    def gaussian_peak(
        t: np.ndarray | float,
        amplitude: float,
        center: float,
        sigma: float,
    ) -> np.ndarray | float:
        """
        Evaluate a Gaussian demand peak.

        The Gaussian model is

            G(t) = A * exp(-(t - mu)^2 / (2 * sigma^2))

        where:

            t
                is time in decimal hours;

            A
                is the peak amplitude, representing the additional demand
                produced at the centre of the rush;

            mu
                is the centre of the peak in hours;

            sigma
                controls the temporal spread of the peak. A smaller sigma
                represents a narrow, concentrated rush while a larger sigma
                produces a broader demand period.

        At t = mu,

            G(mu) = A.

        Parameters are synthetic configuration values used for the UnityBucks
        demonstration and are not learned from historical customer data.
        """
        if sigma <= 0:
            raise ValueError("Gaussian sigma must be greater than zero.")

        values = np.asarray(t, dtype=float)

        result = float(amplitude) * np.exp(
            -((values - float(center)) ** 2)
            / (2.0 * float(sigma) ** 2)
        )

        if np.ndim(values) == 0:
            return float(result)

        return result

    @staticmethod
    def sinusoidal_baseline(
        t: np.ndarray | float,
        base: float,
        amp: float = 0.15,
        period: float = 24.0,
        phase: float = 8.0,
    ) -> np.ndarray | float:
        """
        Evaluate the gently modulated baseline demand.

        The baseline model is

            B(t) = b * [1 + a*sin(2*pi*(t - phi)/P)]

        where:

            b
                is the dish's base hourly demand;

            a
                is the fractional modulation amplitude. The default 0.15
                allows approximately +/-15% variation around the base;

            P
                is the sinusoidal period in hours, defaulting to 24;

            phi
                is the phase offset in hours.

        This component introduces smooth within-day variation without adding
        arbitrary discontinuous demand boosts.
        """
        if period <= 0:
            raise ValueError("Sinusoidal period must be greater than zero.")

        if base < 0:
            raise ValueError("Baseline demand cannot be negative.")

        if amp < 0:
            raise ValueError(
                "Sinusoidal modulation amplitude cannot be negative."
            )

        values = np.asarray(t, dtype=float)

        result = float(base) * (
            1.0
            + float(amp)
            * np.sin(
                (2.0 * np.pi * (values - float(phase)))
                / float(period)
            )
        )

        result = np.maximum(0.0, result)

        if np.ndim(values) == 0:
            return float(result)

        return result

    @staticmethod
    def _validate_weekday(weekday: str) -> None:
        if weekday not in WEEKDAY_MULTIPLIERS:
            valid = ", ".join(WEEKDAY_MULTIPLIERS)
            raise ValueError(
                f"Unknown weekday '{weekday}'. Expected one of: {valid}."
            )

    @staticmethod
    def _validate_crowd(crowd: str) -> None:
        if crowd not in CROWD_MULTIPLIERS:
            valid = ", ".join(CROWD_MULTIPLIERS)
            raise ValueError(
                f"Unknown crowd condition '{crowd}'. "
                f"Expected one of: {valid}."
            )

    def _get_dish(self, dish_id: str) -> dict[str, Any]:
        dish = self._menu_by_id.get(dish_id)

        if dish is None:
            raise ValueError(f"Unknown menu item: {dish_id}")

        return dish

    def _category_multiplier(
        self,
        dish: dict[str, Any],
        weekday: str,
    ) -> float:
        """
        Return the piecewise category multiplier.

        For non-vegetarian dishes,

            N_d = 0.4,
                if weekday is Tuesday, Thursday, or Saturday

            N_d = 1.0,
                otherwise.

        Vegetarian food and all drinks always receive N_d = 1.0.
        """
        if (
            dish["category"] == "nonveg_food"
            and weekday in self.NONVEG_REDUCED_DAYS
        ):
            return float(NONVEG_DAY_MULTIPLIER)

        return 1.0

    def _predict_raw(
        self,
        dish: dict[str, Any],
        t: np.ndarray | float,
        weekday: str,
        crowd: str,
    ) -> np.ndarray | float:
        """
        Evaluate the complete continuous synthetic demand equation.

        Before rounding,

            raw(t) =
                [baseline(t) + sum(Gaussian peaks)]
                * weekday_multiplier
                * crowd_multiplier
                * category_multiplier.

        The weekday multiplier models broad day-to-day variation.

        The crowd multiplier models explicitly selected operating conditions:

            Uncrowded -> 0.70
            Normal    -> 1.00
            Event     -> 1.65

        The non-vegetarian multiplier is piecewise and is applied only on
        Tuesday, Thursday, and Saturday.

        Finally, demand is forced to zero outside the café operating interval

            8 <= t < 22.
        """
        self._validate_weekday(weekday)
        self._validate_crowd(crowd)

        values = np.asarray(t, dtype=float)

        baseline = np.asarray(
            self.sinusoidal_baseline(
                values,
                float(dish["base_hourly"]),
            ),
            dtype=float,
        )

        peak_total = np.zeros_like(values, dtype=float)

        for peak in dish.get("peaks", []):
            peak_total = peak_total + np.asarray(
                self.gaussian_peak(
                    values,
                    amplitude=float(peak["amplitude"]),
                    center=float(peak["center"]),
                    sigma=float(peak["sigma"]),
                ),
                dtype=float,
            )

        weekday_multiplier = float(
            WEEKDAY_MULTIPLIERS[weekday]
        )

        crowd_multiplier = float(
            CROWD_MULTIPLIERS[crowd]
        )

        category_multiplier = self._category_multiplier(
            dish,
            weekday,
        )

        raw = (
            (baseline + peak_total)
            * weekday_multiplier
            * crowd_multiplier
            * category_multiplier
        )

        within_hours = (
            (values >= self.OPENING_HOUR)
            & (values < self.CLOSING_HOUR)
        )

        raw = np.where(
            within_hours,
            np.maximum(0.0, raw),
            0.0,
        )

        if np.ndim(values) == 0:
            return float(raw)

        return raw

    def predict_dish_hourly(
        self,
        dish_id: str,
        weekday: str,
        crowd: str,
    ) -> tuple[np.ndarray, np.ndarray]:
        """
        Predict deterministic integer hourly demand for one menu item.

        Returned hours are

            [8, 9, ..., 21]

        representing the fourteen operating slots

            08:00-09:00, ..., 21:00-22:00.

        Integer predictions are calculated consistently as

            round(max(0, raw demand)).

        No random noise is added, making forecasts reproducible for charts,
        inventory calculations, tests, and demonstrations.
        """
        dish = self._get_dish(dish_id)

        self._validate_weekday(weekday)
        self._validate_crowd(crowd)

        hours = np.arange(
            self.OPENING_HOUR,
            self.CLOSING_HOUR,
            dtype=int,
        )

        raw = np.asarray(
            self._predict_raw(
                dish,
                hours.astype(float),
                weekday,
                crowd,
            ),
            dtype=float,
        )

        counts = np.rint(
            np.maximum(0.0, raw)
        ).astype(int)

        return hours, counts

    def predict_total_cafe_hourly(
        self,
        weekday: str,
        crowd: str,
    ) -> tuple[np.ndarray, np.ndarray]:
        """
        Return deterministic total café demand for every operating hour.

        Total demand is the sum of the already-integerized predictions for all
        25 menu items. This ensures that totals displayed in charts agree with
        the individual dish predictions used by inventory calculations.
        """
        self._validate_weekday(weekday)
        self._validate_crowd(crowd)

        hours = np.arange(
            self.OPENING_HOUR,
            self.CLOSING_HOUR,
            dtype=int,
        )

        totals = np.zeros(len(hours), dtype=int)

        for dish in MENU_ITEMS:
            dish_hours, counts = self.predict_dish_hourly(
                dish["id"],
                weekday,
                crowd,
            )

            if not np.array_equal(dish_hours, hours):
                raise RuntimeError(
                    "Dish forecast returned inconsistent operating hours."
                )

            totals += counts

        return hours, totals

    def get_predicted_ingredient_usage(
        self,
        weekday: str,
        crowd: str,
        start_hour: int = 8,
    ) -> dict[str, float]:
        """
        Calculate predicted ingredient consumption for the remaining day.

        For ingredient i,

            U_i =
                sum_d sum_t
                    prediction_d(t) * recipe_quantity_{d,i}

        where t ranges from ``start_hour`` through 21 inclusive.

        For example, if one predicted dish requires 150 ml of milk and its
        predicted demand is 10 portions, it contributes 1500 ml to the
        predicted milk usage.

        ``start_hour`` is clamped to the café's operating interval. A value
        at or after 22 therefore produces zero remaining usage.
        """
        self._validate_weekday(weekday)
        self._validate_crowd(crowd)

        if isinstance(start_hour, bool):
            raise ValueError("start_hour must be an integer hour.")

        try:
            start_hour = int(start_hour)
        except (TypeError, ValueError) as exc:
            raise ValueError(
                "start_hour must be an integer hour."
            ) from exc

        effective_start = max(
            self.OPENING_HOUR,
            start_hour,
        )

        usage: dict[str, float] = {}

        # After closing there is no remaining predicted demand.
        if effective_start >= self.CLOSING_HOUR:
            return usage

        for dish in MENU_ITEMS:
            hours, counts = self.predict_dish_hourly(
                dish["id"],
                weekday,
                crowd,
            )

            mask = (
                (hours >= effective_start)
                & (hours < self.CLOSING_HOUR)
            )

            predicted_portions = int(
                np.sum(counts[mask])
            )

            if predicted_portions <= 0:
                continue

            for ingredient, quantity_per_portion in dish[
                "recipe"
            ].items():
                amount = (
                    float(quantity_per_portion)
                    * predicted_portions
                )

                usage[ingredient] = (
                    usage.get(ingredient, 0.0)
                    + amount
                )

        return usage

    def get_peak_alerts(
        self,
        weekday: str,
        crowd: str,
        now: datetime,
    ) -> list[dict[str, Any]]:
        """
        Return structured alerts for demand peaks 15-45 minutes ahead.

        The forecaster operates in hourly slots. For each operating slot h,
        the slot is considered impending when its beginning is approximately
        15 to 45 minutes after ``now``.

        A dish-level alert is generated when

            predicted dish demand >= 50 units/hour.

        A café-wide alert is generated when

            predicted total demand >= 80 units/hour.

        Alerts contain stable keys so main.py can de-duplicate them for the
        current date.

        No actual sales are invented here; these values are mathematical
        synthetic forecasts only.
        """
        self._validate_weekday(weekday)
        self._validate_crowd(crowd)

        if not isinstance(now, datetime):
            raise TypeError("now must be a datetime instance.")

        alerts: list[dict[str, Any]] = []

        current_decimal_hour = (
            now.hour
            + now.minute / 60.0
            + now.second / 3600.0
        )

        candidate_hours: list[int] = []

        for hour in range(
            self.OPENING_HOUR,
            self.CLOSING_HOUR,
        ):
            minutes_until = (
                float(hour) - current_decimal_hour
            ) * 60.0

            if 15.0 <= minutes_until <= 45.0:
                candidate_hours.append(hour)

        if not candidate_hours:
            return alerts

        # Dish-level alerts.
        for dish in MENU_ITEMS:
            hours, counts = self.predict_dish_hourly(
                dish["id"],
                weekday,
                crowd,
            )

            hour_to_count = {
                int(hour): int(count)
                for hour, count in zip(hours, counts)
            }

            for peak_hour in candidate_hours:
                predicted_qty = hour_to_count.get(
                    peak_hour,
                    0,
                )

                if predicted_qty < 50:
                    continue

                alerts.append(
                    {
                        "key": (
                            f"dish:{dish['id']}:"
                            f"{peak_hour:02d}"
                        ),
                        "dish_id": dish["id"],
                        "dish_name": dish["name"],
                        "peak_hour": peak_hour,
                        "predicted_qty": predicted_qty,
                        "message": (
                            f"Chef Rush Alert: "
                            f"{dish['name']} is forecast at "
                            f"{predicted_qty} orders around "
                            f"{peak_hour:02d}:00. "
                            f"Prepare ingredients and service "
                            f"capacity now."
                        ),
                    }
                )

        # Café-wide alerts.
        total_hours, total_counts = (
            self.predict_total_cafe_hourly(
                weekday,
                crowd,
            )
        )

        total_by_hour = {
            int(hour): int(count)
            for hour, count in zip(
                total_hours,
                total_counts,
            )
        }

        for peak_hour in candidate_hours:
            predicted_qty = total_by_hour.get(
                peak_hour,
                0,
            )

            if predicted_qty < 80:
                continue

            alerts.append(
                {
                    "key": f"cafe:{peak_hour:02d}",
                    "dish_id": None,
                    "dish_name": "All Café Items",
                    "peak_hour": peak_hour,
                    "predicted_qty": predicted_qty,
                    "message": (
                        f"Café Rush Alert: total demand is "
                        f"forecast at {predicted_qty} orders "
                        f"around {peak_hour:02d}:00. "
                        f"Prepare the counter, ingredients and "
                        f"equipment for the upcoming rush."
                    ),
                }
            )

        alerts.sort(
            key=lambda alert: (
                int(alert["peak_hour"]),
                0 if alert["dish_id"] is not None else 1,
                str(alert["dish_name"]),
            )
        )

        return alerts