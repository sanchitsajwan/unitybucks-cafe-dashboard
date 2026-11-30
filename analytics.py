from __future__ import annotations

from typing import Any

import numpy as np
import pyqtgraph as pg

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from data import MENU_ITEMS


class AnalyticsView(QWidget):
    """Sales history and demand analytics page for UnityBucks."""

    void_sale_requested = Signal(int)

    FORECAST_COLOR = "#E09F3E"
    ACTUAL_COLOR = "#4E9F3D"
    CHART_BACKGROUND = "#1C1714"
    AXIS_COLOR = "#F5EFEA"
    GRID_ALPHA = 0.18

    def __init__(
        self,
        db,
        forecaster,
        parent=None,
    ) -> None:
        super().__init__(parent)

        self.db = db
        self.forecaster = forecaster

        self.current_weekday = "Monday"
        self.current_crowd = "Normal"

        self._menu_by_id: dict[str, dict[str, Any]] = {
            item["id"]: item for item in MENU_ITEMS
        }

        self._build_ui()

    # ------------------------------------------------------------------
    # UI construction
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(12)

        title = QLabel("Sales History & Graphs")
        title.setObjectName("PageTitle")
        root.addWidget(title)

        self._build_kpi_strip(root)
        self._build_charts(root)
        self._build_sales_history(root)

    def _build_kpi_strip(
        self,
        root: QVBoxLayout,
    ) -> None:
        strip = QFrame()
        strip.setObjectName("Card")

        layout = QGridLayout(strip)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setHorizontalSpacing(20)
        layout.setVerticalSpacing(6)

        self.revenue_value = self._make_kpi(
            layout,
            0,
            "Today's Revenue",
        )

        self.units_value = self._make_kpi(
            layout,
            1,
            "Cups / Snacks Sold",
        )

        self.transactions_value = self._make_kpi(
            layout,
            2,
            "Transactions",
        )

        filter_box = QVBoxLayout()
        filter_box.setSpacing(4)

        filter_label = QLabel("Dish Filter")
        filter_label.setObjectName("MutedLabel")

        self.dish_combo = QComboBox()
        self.dish_combo.addItem(
            "All Café Items",
            None,
        )

        for item in MENU_ITEMS:
            self.dish_combo.addItem(
                str(item["name"]),
                str(item["id"]),
            )

        self.dish_combo.currentIndexChanged.connect(
            self._filter_changed
        )

        filter_box.addWidget(filter_label)
        filter_box.addWidget(self.dish_combo)

        layout.addLayout(
            filter_box,
            0,
            3,
            2,
            1,
        )

        condition_box = QVBoxLayout()
        condition_box.setSpacing(4)

        condition_title = QLabel(
            "Active Conditions"
        )
        condition_title.setObjectName(
            "MutedLabel"
        )

        self.condition_label = QLabel(
            "Monday • Normal"
        )

        condition_box.addWidget(
            condition_title
        )
        condition_box.addWidget(
            self.condition_label
        )

        layout.addLayout(
            condition_box,
            0,
            4,
            2,
            1,
        )

        for column in range(5):
            layout.setColumnStretch(
                column,
                1,
            )

        root.addWidget(strip)

    @staticmethod
    def _make_kpi(
        layout: QGridLayout,
        column: int,
        title: str,
    ) -> QLabel:
        title_label = QLabel(title)
        title_label.setObjectName(
            "MutedLabel"
        )

        value_label = QLabel("0")
        value_label.setObjectName(
            "KpiValue"
        )

        layout.addWidget(
            title_label,
            0,
            column,
        )
        layout.addWidget(
            value_label,
            1,
            column,
        )

        return value_label

    def _build_charts(
        self,
        root: QVBoxLayout,
    ) -> None:
        charts_layout = QHBoxLayout()
        charts_layout.setSpacing(12)

        self.hourly_card = QFrame()
        self.hourly_card.setObjectName("Card")

        hourly_layout = QVBoxLayout(
            self.hourly_card
        )
        hourly_layout.setContentsMargins(
            12,
            12,
            12,
            12,
        )

        hourly_title = QLabel(
            "Hourly Demand — Forecast vs Actual"
        )
        hourly_title.setObjectName(
            "SectionTitle"
        )
        hourly_layout.addWidget(
            hourly_title
        )

        self.hourly_plot = pg.PlotWidget()
        self.hourly_plot.setBackground(
            self.CHART_BACKGROUND
        )
        self.hourly_plot.setMinimumHeight(
            270
        )

        self._configure_plot(
            self.hourly_plot
        )

        self.hourly_plot.setLabel(
            "left",
            "Units / Hour",
        )
        self.hourly_plot.setLabel(
            "bottom",
            "Time",
        )

        self.hourly_plot.addLegend(
            offset=(10, 10)
        )

        hourly_layout.addWidget(
            self.hourly_plot,
            1,
        )

        self.top_items_card = QFrame()
        self.top_items_card.setObjectName(
            "Card"
        )

        top_layout = QVBoxLayout(
            self.top_items_card
        )
        top_layout.setContentsMargins(
            12,
            12,
            12,
            12,
        )

        top_title = QLabel(
            "Top Items — Predicted vs Actual"
        )
        top_title.setObjectName(
            "SectionTitle"
        )
        top_layout.addWidget(top_title)

        self.top_items_plot = pg.PlotWidget()
        self.top_items_plot.setBackground(
            self.CHART_BACKGROUND
        )
        self.top_items_plot.setMinimumHeight(
            270
        )

        self._configure_plot(
            self.top_items_plot
        )

        self.top_items_plot.setLabel(
            "left",
            "Daily Units",
        )
        self.top_items_plot.setLabel(
            "bottom",
            "Menu Item",
        )

        self.top_items_plot.addLegend(
            offset=(10, 10)
        )

        top_layout.addWidget(
            self.top_items_plot,
            1,
        )

        self.hourly_card.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Expanding,
        )
        self.top_items_card.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Expanding,
        )

        charts_layout.addWidget(
            self.hourly_card,
            1,
        )
        charts_layout.addWidget(
            self.top_items_card,
            1,
        )

        root.addLayout(
            charts_layout,
            2,
        )

    def _configure_plot(
        self,
        plot: pg.PlotWidget,
    ) -> None:
        plot.showGrid(
            x=True,
            y=True,
            alpha=self.GRID_ALPHA,
        )

        plot.setMouseEnabled(
            x=False,
            y=False,
        )

        plot.setMenuEnabled(False)

        axis_pen = pg.mkPen(
            self.AXIS_COLOR
        )

        for axis_name in (
            "left",
            "bottom",
        ):
            axis = plot.getAxis(
                axis_name
            )
            axis.setPen(axis_pen)
            axis.setTextPen(axis_pen)

    def _build_sales_history(
        self,
        root: QVBoxLayout,
    ) -> None:
        card = QFrame()
        card.setObjectName("Card")

        layout = QVBoxLayout(card)
        layout.setContentsMargins(
            14,
            14,
            14,
            14,
        )
        layout.setSpacing(8)

        heading_row = QHBoxLayout()

        title = QLabel(
            "Today's Sales History"
        )
        title.setObjectName(
            "SectionTitle"
        )

        self.void_button = QPushButton(
            "Void Selected Sale"
        )
        self.void_button.setObjectName(
            "DangerButton"
        )
        self.void_button.setEnabled(False)

        self.void_button.clicked.connect(
            self._request_void
        )

        heading_row.addWidget(title)
        heading_row.addStretch(1)
        heading_row.addWidget(
            self.void_button
        )

        layout.addLayout(
            heading_row
        )

        self.sales_table = QTableWidget(
            0,
            6,
        )
        self.sales_table.setHorizontalHeaderLabels(
            [
                "Sale ID",
                "Timestamp",
                "Item Name",
                "Qty",
                "Total ₹",
                "Status",
            ]
        )

        self.sales_table.setAlternatingRowColors(
            True
        )
        self.sales_table.setSelectionBehavior(
            QAbstractItemView.SelectRows
        )
        self.sales_table.setSelectionMode(
            QAbstractItemView.SingleSelection
        )
        self.sales_table.setEditTriggers(
            QAbstractItemView.NoEditTriggers
        )
        self.sales_table.verticalHeader().setVisible(
            False
        )
        self.sales_table.setShowGrid(False)

        header = self.sales_table.horizontalHeader()

        header.setSectionResizeMode(
            0,
            QHeaderView.ResizeToContents,
        )
        header.setSectionResizeMode(
            1,
            QHeaderView.ResizeToContents,
        )
        header.setSectionResizeMode(
            2,
            QHeaderView.Stretch,
        )
        header.setSectionResizeMode(
            3,
            QHeaderView.ResizeToContents,
        )
        header.setSectionResizeMode(
            4,
            QHeaderView.ResizeToContents,
        )
        header.setSectionResizeMode(
            5,
            QHeaderView.ResizeToContents,
        )

        self.sales_table.itemSelectionChanged.connect(
            self._selection_changed
        )

        layout.addWidget(
            self.sales_table,
            1,
        )

        root.addWidget(
            card,
            2,
        )

    # ------------------------------------------------------------------
    # Public refresh API
    # ------------------------------------------------------------------

    def refresh_charts(
        self,
        weekday: str,
        crowd: str,
    ) -> None:
        self.current_weekday = weekday
        self.current_crowd = crowd

        self.condition_label.setText(
            f"{weekday} • {crowd}"
        )

        self._refresh_kpis()
        self._refresh_hourly_chart()
        self._refresh_top_items_chart()
        self._refresh_sales_history()

    # ------------------------------------------------------------------
    # KPIs
    # ------------------------------------------------------------------

    def _refresh_kpis(self) -> None:
        sales = self.db.get_today_sales()

        revenue = float(
            sales.get(
                "revenue",
                0.0,
            )
        )

        units = int(
            sales.get(
                "units",
                0,
            )
        )

        transactions = int(
            sales.get(
                "transactions",
                0,
            )
        )

        self.revenue_value.setText(
            f"₹{revenue:,.2f}"
        )
        self.units_value.setText(
            f"{units:,}"
        )
        self.transactions_value.setText(
            f"{transactions:,}"
        )

    # ------------------------------------------------------------------
    # Hourly forecast vs actual chart
    # ------------------------------------------------------------------

    def _filter_changed(
        self,
        _index: int,
    ) -> None:
        self._refresh_hourly_chart()

    def _selected_dish_id(
        self,
    ) -> str | None:
        value = self.dish_combo.currentData()

        if value is None:
            return None

        return str(value)

    def _refresh_hourly_chart(
        self,
    ) -> None:
        self.hourly_plot.clear()

        # clear() also removes legend contents.
        legend = self.hourly_plot.plotItem.legend
        if legend is not None:
            legend.clear()

        dish_id = self._selected_dish_id()

        if dish_id is None:
            hours, forecast = (
                self.forecaster
                .predict_total_cafe_hourly(
                    self.current_weekday,
                    self.current_crowd,
                )
            )

            actual_map = (
                self.db.get_hourly_actuals()
            )

        else:
            hours, forecast = (
                self.forecaster
                .predict_dish_hourly(
                    dish_id,
                    self.current_weekday,
                    self.current_crowd,
                )
            )

            actual_map = (
                self.db.get_hourly_actuals(
                    dish_id=dish_id
                )
            )

        hours = np.asarray(
            hours,
            dtype=int,
        )
        forecast = np.asarray(
            forecast,
            dtype=float,
        )

        actual = np.asarray(
            [
                int(
                    actual_map.get(
                        int(hour),
                        0,
                    )
                )
                for hour in hours
            ],
            dtype=float,
        )

        forecast_pen = pg.mkPen(
            self.FORECAST_COLOR,
            width=3,
        )

        actual_pen = pg.mkPen(
            self.ACTUAL_COLOR,
            width=3,
        )

        self.hourly_plot.plot(
            hours,
            forecast,
            pen=forecast_pen,
            symbol="o",
            symbolSize=6,
            symbolBrush=self.FORECAST_COLOR,
            symbolPen=self.FORECAST_COLOR,
            name="Synthetic Forecast",
        )

        self.hourly_plot.plot(
            hours,
            actual,
            pen=actual_pen,
            symbol="o",
            symbolSize=6,
            symbolBrush=self.ACTUAL_COLOR,
            symbolPen=self.ACTUAL_COLOR,
            name="Actual Sales",
        )

        ticks = [
            (
                int(hour),
                f"{int(hour):02d}:00",
            )
            for hour in hours
        ]

        self.hourly_plot.getAxis(
            "bottom"
        ).setTicks([ticks])

        self.hourly_plot.setXRange(
            7.5,
            21.5,
            padding=0,
        )

        max_value = max(
            float(
                np.max(forecast)
            )
            if forecast.size
            else 0.0,
            float(
                np.max(actual)
            )
            if actual.size
            else 0.0,
            1.0,
        )

        self.hourly_plot.setYRange(
            0,
            max_value * 1.15,
            padding=0,
        )

    # ------------------------------------------------------------------
    # Top items chart
    # ------------------------------------------------------------------

    def _refresh_top_items_chart(
        self,
    ) -> None:
        self.top_items_plot.clear()

        legend = (
            self.top_items_plot
            .plotItem
            .legend
        )

        if legend is not None:
            legend.clear()

        actual_by_dish = (
            self.db.get_dish_actuals()
        )

        item_data: list[
            tuple[
                dict[str, Any],
                int,
                int,
            ]
        ] = []

        for dish in MENU_ITEMS:
            _, hourly = (
                self.forecaster
                .predict_dish_hourly(
                    str(dish["id"]),
                    self.current_weekday,
                    self.current_crowd,
                )
            )

            predicted_daily = int(
                np.sum(hourly)
            )

            actual_daily = int(
                actual_by_dish.get(
                    str(dish["id"]),
                    0,
                )
            )

            item_data.append(
                (
                    dish,
                    predicted_daily,
                    actual_daily,
                )
            )

        # Rank primarily by predicted demand.
        # Actual sales break ties so the chart
        # remains useful during live demos.
        item_data.sort(
            key=lambda entry: (
                entry[1],
                entry[2],
            ),
            reverse=True,
        )

        # Showing every one of the 25 names would
        # make the compact dashboard chart unreadable.
        top_items = item_data[:8]

        if not top_items:
            return

        positions = np.arange(
            len(top_items),
            dtype=float,
        )

        predicted_values = np.asarray(
            [
                entry[1]
                for entry in top_items
            ],
            dtype=float,
        )

        actual_values = np.asarray(
            [
                entry[2]
                for entry in top_items
            ],
            dtype=float,
        )

        bar_width = 0.34

        predicted_bars = pg.BarGraphItem(
            x=positions - bar_width / 2,
            height=predicted_values,
            width=bar_width,
            brush=pg.mkBrush(
                self.FORECAST_COLOR
            ),
            pen=pg.mkPen(
                self.FORECAST_COLOR
            ),
            name="Predicted",
        )

        actual_bars = pg.BarGraphItem(
            x=positions + bar_width / 2,
            height=actual_values,
            width=bar_width,
            brush=pg.mkBrush(
                self.ACTUAL_COLOR
            ),
            pen=pg.mkPen(
                self.ACTUAL_COLOR
            ),
            name="Actual",
        )

        self.top_items_plot.addItem(
            predicted_bars
        )
        self.top_items_plot.addItem(
            actual_bars
        )

        labels = []

        for position, entry in zip(
            positions,
            top_items,
        ):
            dish = entry[0]
            name = str(dish["name"])

            # Keep x-axis labels readable while
            # preserving recognizable names.
            if len(name) > 18:
                name = name[:16] + "…"

            labels.append(
                (
                    float(position),
                    name,
                )
            )

        bottom_axis = (
            self.top_items_plot
            .getAxis("bottom")
        )
        bottom_axis.setTicks(
            [labels]
        )

        try:
            bottom_axis.setStyle(
                tickTextOffset=8,
                autoExpandTextSpace=True,
            )
        except TypeError:
            # Compatibility fallback for older
            # pyqtgraph versions.
            pass

        self.top_items_plot.setXRange(
            -0.7,
            len(top_items) - 0.3,
            padding=0,
        )

        max_value = max(
            float(
                np.max(predicted_values)
            )
            if predicted_values.size
            else 0.0,
            float(
                np.max(actual_values)
            )
            if actual_values.size
            else 0.0,
            1.0,
        )

        self.top_items_plot.setYRange(
            0,
            max_value * 1.15,
            padding=0,
        )

    # ------------------------------------------------------------------
    # Sales history
    # ------------------------------------------------------------------

    def _refresh_sales_history(
        self,
    ) -> None:
        history = (
            self.db.get_today_sales_history()
        )

        self.sales_table.setRowCount(
            len(history)
        )

        for row_index, sale in enumerate(
            history
        ):
            sale_id = int(sale["id"])
            quantity = int(
                sale["quantity"]
            )
            total = float(
                sale["total_price"]
            )
            voided = bool(
                sale["voided"]
            )

            values = (
                str(sale_id),
                self._format_timestamp(
                    str(sale["timestamp"])
                ),
                str(sale["dish_name"]),
                str(quantity),
                f"₹{total:,.2f}",
                "Voided"
                if voided
                else "Active",
            )

            for column, value in enumerate(
                values
            ):
                item = QTableWidgetItem(
                    value
                )

                if column == 0:
                    item.setData(
                        Qt.UserRole,
                        sale_id,
                    )

                if column in (
                    0,
                    3,
                    4,
                ):
                    item.setTextAlignment(
                        Qt.AlignRight
                        | Qt.AlignVCenter
                    )
                else:
                    item.setTextAlignment(
                        Qt.AlignLeft
                        | Qt.AlignVCenter
                    )

                if voided:
                    item.setForeground(
                        QColor("#A89B91")
                    )

                self.sales_table.setItem(
                    row_index,
                    column,
                    item,
                )

        self.sales_table.resizeRowsToContents()
        self.sales_table.clearSelection()
        self.void_button.setEnabled(False)

    @staticmethod
    def _format_timestamp(
        timestamp: str,
    ) -> str:
        try:
            # SQLite stores the timestamp in
            # datetime.isoformat() form.
            date_part, time_part = (
                timestamp.split(
                    "T",
                    1,
                )
            )

            return (
                f"{date_part} "
                f"{time_part[:8]}"
            )

        except (ValueError, IndexError):
            return timestamp

    def _selection_changed(
        self,
    ) -> None:
        row = self.sales_table.currentRow()

        if row < 0:
            self.void_button.setEnabled(
                False
            )
            return

        id_item = self.sales_table.item(
            row,
            0,
        )
        status_item = (
            self.sales_table.item(
                row,
                5,
            )
        )

        if (
            id_item is None
            or status_item is None
        ):
            self.void_button.setEnabled(
                False
            )
            return

        is_active = (
            status_item.text() == "Active"
        )

        self.void_button.setEnabled(
            is_active
        )

    def _request_void(self) -> None:
        row = self.sales_table.currentRow()

        if row < 0:
            return

        id_item = self.sales_table.item(
            row,
            0,
        )
        status_item = self.sales_table.item(
            row,
            5,
        )

        if (
            id_item is None
            or status_item is None
        ):
            return

        if status_item.text() != "Active":
            return

        sale_id = id_item.data(
            Qt.UserRole
        )

        if sale_id is None:
            try:
                sale_id = int(
                    id_item.text()
                )
            except ValueError:
                return

        try:
            sale_id = int(sale_id)
        except (TypeError, ValueError):
            return

        if sale_id <= 0:
            return

        # Database mutation is deliberately
        # delegated to MainWindow.
        self.void_sale_requested.emit(
            sale_id
        )