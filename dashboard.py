from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QFrame,
    QGraphicsDropShadowEffect,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from data import INITIAL_INVENTORY, MENU_ITEMS, asset_path


class _AspectFillLabel(QLabel):
    """QLabel that center-crops a source pixmap to fill its available area."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._source_pixmap = QPixmap()
        self.setAlignment(Qt.AlignCenter)

    def set_source_pixmap(self, pixmap: QPixmap) -> None:
        self._source_pixmap = pixmap
        self._refresh_pixmap()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._refresh_pixmap()

    def _refresh_pixmap(self) -> None:
        if self._source_pixmap.isNull() or self.width() <= 0 or self.height() <= 0:
            return

        scaled = self._source_pixmap.scaled(
            self.size(),
            Qt.KeepAspectRatioByExpanding,
            Qt.SmoothTransformation,
        )

        x = max(0, (scaled.width() - self.width()) // 2)
        y = max(0, (scaled.height() - self.height()) // 2)
        cropped = scaled.copy(x, y, self.width(), self.height())
        self.setPixmap(cropped)


class DashboardView(QWidget):
    """Main UnityBucks café operations dashboard."""

    sale_requested = Signal(str, int)
    restock_requested = Signal(str, float)
    service_requested = Signal(str, str)

    CATEGORY_FILTERS = (
        ("All", None),
        ("Cultural Cups", "cultural_drink"),
        ("Café Drinks", "cafe_drink"),
        ("Veg Snacks", "veg_food"),
        ("Non-Veg Snacks", "nonveg_food"),
    )

    CATEGORY_NAMES = {
        "cultural_drink": "Cultural Cup",
        "cafe_drink": "Café Drink",
        "veg_food": "Veg Snack",
        "nonveg_food": "Non-Veg Snack",
    }

    def __init__(
        self,
        db,
        forecaster,
        inventory_ctrl,
        parent=None,
    ) -> None:
        super().__init__(parent)

        self.db = db
        self.forecaster = forecaster
        self.inventory_ctrl = inventory_ctrl

        self.current_weekday = datetime.now().strftime("%A")
        self.current_crowd = "Normal"
        self.current_category: str | None = None

        self._filter_buttons: dict[str, QPushButton] = {}

        self._build_ui()

        self.refresh_dashboard(
            self.current_weekday,
            self.current_crowd,
        )

    # ================================================================
    # PAGE STRUCTURE
    # ================================================================

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        self._build_alert_banner(root)

        main = QHBoxLayout()
        main.setSpacing(12)

        # LEFT
        left = QVBoxLayout()
        left.setSpacing(12)

        self.equipment_card = self._build_equipment_card()
        self.menu_card = self._build_menu_card()

        left.addWidget(self.equipment_card, 27)
        left.addWidget(self.menu_card, 73)

        # RIGHT
        right = QVBoxLayout()
        right.setSpacing(12)

        self.pantry_card = self._build_pantry_card()
        self.alerts_card = self._build_operations_alerts_card()

        right.addWidget(self.pantry_card, 74)
        right.addWidget(self.alerts_card, 26)

        main.addLayout(left, 56)
        main.addLayout(right, 44)

        root.addLayout(main, 1)

    # ================================================================
    # COMMON
    # ================================================================

    @staticmethod
    def _make_card(
        title: str,
    ) -> tuple[QFrame, QVBoxLayout]:
        card = QFrame()
        card.setObjectName("Card")

        layout = QVBoxLayout(card)
        layout.setContentsMargins(12, 11, 12, 11)
        layout.setSpacing(8)

        heading = QLabel(title)
        heading.setObjectName("SectionTitle")

        layout.addWidget(heading)

        return card, layout

    def _build_alert_banner(
        self,
        root: QVBoxLayout,
    ) -> None:
        self.alert_banner = QFrame()
        self.alert_banner.setObjectName("AlertBanner")
        self.alert_banner.hide()

        layout = QHBoxLayout(self.alert_banner)
        layout.setContentsMargins(14, 7, 8, 7)
        layout.setSpacing(10)

        self.alert_banner_label = QLabel()
        self.alert_banner_label.setWordWrap(True)

        dismiss = QPushButton("Dismiss")
        dismiss.setMaximumWidth(85)
        dismiss.clicked.connect(self.alert_banner.hide)

        layout.addWidget(self.alert_banner_label, 1)
        layout.addWidget(dismiss)

        root.addWidget(self.alert_banner)

    @staticmethod
    def _configure_status_table(
        table: QTableWidget,
    ) -> None:
        table.setEditTriggers(
            QAbstractItemView.NoEditTriggers
        )
        table.setSelectionMode(
            QAbstractItemView.NoSelection
        )
        table.setFocusPolicy(Qt.NoFocus)
        table.verticalHeader().hide()
        table.setShowGrid(False)
        table.setAlternatingRowColors(True)
        table.setSortingEnabled(False)

    # ================================================================
    # EQUIPMENT
    # ================================================================

    def _build_equipment_card(self) -> QFrame:
        card, layout = self._make_card(
            "Equipment Status"
        )

        self.equipment_table = QTableWidget(0, 5)

        self.equipment_table.setHorizontalHeaderLabels(
            [
                "Machine",
                "Status",
                "Next Service",
                "Days",
                "Action",
            ]
        )

        self._configure_status_table(
            self.equipment_table
        )

        header = self.equipment_table.horizontalHeader()

        header.setSectionResizeMode(
            0,
            QHeaderView.Stretch,
        )

        for column in (1, 2, 3):
            header.setSectionResizeMode(
                column,
                QHeaderView.ResizeToContents,
            )

        header.setSectionResizeMode(
            4,
            QHeaderView.Fixed,
        )

        self.equipment_table.setColumnWidth(
            4,
            100,
        )

        layout.addWidget(self.equipment_table)

        return card

    def _refresh_equipment(self) -> None:
        equipment = self.db.get_equipment()

        self.equipment_table.setRowCount(
            len(equipment)
        )

        today = date.today()

        for row, item in enumerate(equipment):
            try:
                last_service = date.fromisoformat(
                    str(item["last_service"])
                )
            except (TypeError, ValueError):
                last_service = today

            interval = int(
                item["service_interval_days"]
            )

            next_service = (
                last_service
                + timedelta(days=interval)
            )

            days_remaining = (
                next_service - today
            ).days

            if days_remaining < 0:
                status = "Overdue"
                days_text = (
                    f"{abs(days_remaining)} overdue"
                )
            elif days_remaining <= 3:
                status = "Due Soon"
                days_text = str(days_remaining)
            else:
                status = "Operational"
                days_text = str(days_remaining)

            self._table_text(
                self.equipment_table,
                row,
                0,
                str(item["name"]),
            )

            self._table_text(
                self.equipment_table,
                row,
                1,
                status,
            )

            self._table_text(
                self.equipment_table,
                row,
                2,
                next_service.isoformat(),
            )

            self._table_text(
                self.equipment_table,
                row,
                3,
                days_text,
            )

            button = QPushButton("Serviced ✓")
            button.setObjectName("ServiceButton")

            button.setToolTip(
                "Mark this equipment as serviced today"
            )

            equip_id = str(item["id"])

            button.clicked.connect(
                lambda checked=False, eid=equip_id:
                self.service_requested.emit(
                    eid,
                    date.today().isoformat(),
                )
            )

            self.equipment_table.setCellWidget(
                row,
                4,
                button,
            )

        self.equipment_table.resizeRowsToContents()

    # ================================================================
    # PANTRY
    # ================================================================

    def _build_pantry_card(self) -> QFrame:
        """Build the pantry as an image-first overview with an on-demand stock table."""
        card = QFrame()
        card.setObjectName("Card")

        layout = QVBoxLayout(card)
        layout.setContentsMargins(12, 11, 12, 11)
        layout.setSpacing(8)

        header_row = QHBoxLayout()
        header_row.setSpacing(8)

        self.pantry_heading = QLabel("Inventory Intelligence")
        self.pantry_heading.setObjectName("SectionTitle")

        self.pantry_toggle_button = QPushButton("Ingredient Stocks →")
        self.pantry_toggle_button.setObjectName("PantryToggleButton")
        self.pantry_toggle_button.setToolTip(
            "Open the complete live ingredient stock table"
        )
        self.pantry_toggle_button.clicked.connect(
            self._toggle_pantry_view
        )

        header_row.addWidget(self.pantry_heading)
        header_row.addStretch(1)
        header_row.addWidget(self.pantry_toggle_button)
        layout.addLayout(header_row)

        self.pantry_stack = QStackedWidget()
        self.pantry_stack.setObjectName("PantryStack")

        # ------------------------------------------------------------
        # DEFAULT OVERVIEW — IMAGE FIRST
        # ------------------------------------------------------------
        overview = QFrame()
        overview.setObjectName("PantryOverview")

        overview_grid = QGridLayout(overview)
        overview_grid.setContentsMargins(0, 0, 0, 0)
        overview_grid.setSpacing(0)

        self.pantry_hero = _AspectFillLabel()
        self.pantry_hero.setObjectName("PantryHeroImage")
        self.pantry_hero.setMinimumHeight(300)

        hero_path = asset_path("assets/ui/pantry_hero.jpg")
        hero_pixmap = QPixmap(hero_path)

        if not hero_pixmap.isNull():
            self.pantry_hero.set_source_pixmap(hero_pixmap)
        else:
            self.pantry_hero.setText(
                "UNITYBUCKS\nInventory Intelligence"
            )

        overview_grid.addWidget(self.pantry_hero, 0, 0)

        # Compact information panel floats over the bottom of the image.
        summary_panel = QFrame()
        summary_panel.setObjectName("PantryHeroSummary")

        summary_layout = QVBoxLayout(summary_panel)
        summary_layout.setContentsMargins(18, 14, 18, 14)
        summary_layout.setSpacing(5)

        eyebrow = QLabel("TODAY'S PANTRY")
        eyebrow.setObjectName("PantryEyebrow")

        self.pantry_summary_title = QLabel(
            "Stock ready for service"
        )
        self.pantry_summary_title.setObjectName("PantryHeroTitle")

        self.pantry_summary_text = QLabel(
            "Live inventory status will appear here."
        )
        self.pantry_summary_text.setObjectName("PantryHeroText")
        self.pantry_summary_text.setWordWrap(True)

        open_stocks = QPushButton("View Ingredient Stocks")
        open_stocks.setObjectName("PantryPrimaryButton")
        open_stocks.clicked.connect(self._show_pantry_table)

        summary_layout.addWidget(eyebrow)
        summary_layout.addWidget(self.pantry_summary_title)
        summary_layout.addWidget(self.pantry_summary_text)
        summary_layout.addSpacing(3)
        summary_layout.addWidget(open_stocks, 0, Qt.AlignLeft)

        overview_grid.addWidget(
            summary_panel,
            0,
            0,
            Qt.AlignLeft | Qt.AlignRight | Qt.AlignBottom,
        )

        # ------------------------------------------------------------
        # LIVE STOCK TABLE — EXISTING FUNCTIONALITY PRESERVED
        # ------------------------------------------------------------
        table_page = QFrame()
        table_page.setObjectName("PantryTablePage")

        table_layout = QVBoxLayout(table_page)
        table_layout.setContentsMargins(0, 0, 0, 0)
        table_layout.setSpacing(6)

        table_hint = QLabel(
            "Live stock, freshness and restocking controls"
        )
        table_hint.setObjectName("MutedLabel")
        table_layout.addWidget(table_hint)

        self.pantry_table = QTableWidget(0, 6)
        self.pantry_table.setHorizontalHeaderLabels(
            [
                "Ingredient",
                "Stock",
                "Unit",
                "Status",
                "Freshness",
                "Action",
            ]
        )

        self._configure_status_table(self.pantry_table)

        header = self.pantry_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)

        for column in (1, 2, 3, 4, 5):
            header.setSectionResizeMode(
                column,
                QHeaderView.ResizeToContents,
            )

        table_layout.addWidget(self.pantry_table, 1)

        self.pantry_stack.addWidget(overview)
        self.pantry_stack.addWidget(table_page)
        self.pantry_stack.setCurrentIndex(0)

        layout.addWidget(self.pantry_stack, 1)

        return card

    def _toggle_pantry_view(self) -> None:
        if self.pantry_stack.currentIndex() == 0:
            self._show_pantry_table()
        else:
            self._show_pantry_overview()

    def _show_pantry_table(self) -> None:
        self.pantry_stack.setCurrentIndex(1)
        self.pantry_heading.setText("Ingredient Pantry")
        self.pantry_toggle_button.setText("← Back to Overview")
        self.pantry_toggle_button.setToolTip(
            "Return to the inventory overview"
        )

    def _show_pantry_overview(self) -> None:
        self.pantry_stack.setCurrentIndex(0)
        self.pantry_heading.setText("Inventory Intelligence")
        self.pantry_toggle_button.setText("Ingredient Stocks →")
        self.pantry_toggle_button.setToolTip(
            "Open the complete live ingredient stock table"
        )

    def _refresh_pantry(self) -> None:
        inventory = self.db.get_inventory()

        analysis = (
            self.inventory_ctrl.analyze_requirements(
                self.current_weekday,
                self.current_crowd,
                now=datetime.now(),
            )
        )

        analysis_by_name = {
            str(item["ingredient"]): item
            for item in analysis
        }

        shortage_count = sum(
            1
            for item in analysis
            if str(item.get("status", "")) == "Shortage"
        )
        overstock_count = sum(
            1
            for item in analysis
            if str(item.get("status", "")) == "Overstock"
        )
        total_items = len(inventory)

        if shortage_count > 0:
            self.pantry_summary_title.setText(
                f"{shortage_count} ingredient"
                f"{'s' if shortage_count != 1 else ''} need attention"
            )
        else:
            self.pantry_summary_title.setText(
                "Stock ready for service"
            )

        summary_parts = [
            f"{total_items} ingredients tracked"
        ]
        if shortage_count:
            summary_parts.append(f"{shortage_count} understock")
        else:
            summary_parts.append("no live shortages")
        if overstock_count:
            summary_parts.append(f"{overstock_count} overstock")

        self.pantry_summary_text.setText(
            "  •  ".join(summary_parts)
        )

        self.pantry_table.setRowCount(
            len(inventory)
        )

        for row, item in enumerate(inventory):
            ingredient = str(item["ingredient"])
            unit = str(item["unit"])
            stock = float(item["stock"])

            requirement = analysis_by_name.get(
                ingredient,
                {},
            )

            raw_status = str(
                requirement.get(
                    "status",
                    "Optimal",
                )
            )

            status = {
                "Shortage": "Understock",
                "Optimal": "Optimal",
                "Overstock": "Overstock",
            }.get(
                raw_status,
                raw_status,
            )

            self._table_text(
                self.pantry_table,
                row,
                0,
                self._display_name(ingredient),
            )

            self._table_text(
                self.pantry_table,
                row,
                1,
                self._format_quantity(
                    stock,
                    unit,
                ),
                Qt.AlignRight | Qt.AlignVCenter,
            )

            self._table_text(
                self.pantry_table,
                row,
                2,
                unit,
            )

            self._table_text(
                self.pantry_table,
                row,
                3,
                status,
            )

            self._table_text(
                self.pantry_table,
                row,
                4,
                self._freshness_text(ingredient),
            )

            add_button = QPushButton("+")
            add_button.setObjectName("RestockButton")
            add_button.setFixedSize(30, 26)

            add_button.setToolTip(
                f"Add stock for "
                f"{self._display_name(ingredient)}"
            )

            add_button.clicked.connect(
                lambda checked=False,
                ing=ingredient,
                u=unit:
                self._prompt_restock(
                    ing,
                    u,
                )
            )

            self.pantry_table.setCellWidget(
                row,
                5,
                add_button,
            )

        self.pantry_table.resizeRowsToContents()

    def _prompt_restock(
        self,
        ingredient: str,
        unit: str,
    ) -> None:
        display = self._display_name(
            ingredient
        )

        if unit == "piece":
            amount, accepted = QInputDialog.getInt(
                self,
                f"Restock {display}",
                f"Amount received ({unit}):",
                10,
                1,
                1_000_000_000,
                1,
            )

            if not accepted or amount <= 0:
                return

            self.restock_requested.emit(
                ingredient,
                float(amount),
            )

            return

        amount, accepted = QInputDialog.getDouble(
            self,
            f"Restock {display}",
            f"Amount received ({unit}):",
            500.0,
            0.01,
            1_000_000_000.0,
            2,
        )

        if not accepted or amount <= 0:
            return

        self.restock_requested.emit(
            ingredient,
            float(amount),
        )

    # ================================================================
    # MENU
    # ================================================================

    def _build_menu_card(self) -> QFrame:
        card, layout = self._make_card(
            "Menu & Makeable Portions"
        )

        filter_row = QHBoxLayout()
        filter_row.setSpacing(5)

        for label, category in self.CATEGORY_FILTERS:
            button = QPushButton(label)
            button.setObjectName("FilterPill")
            button.setCheckable(True)

            active = category is None

            button.setChecked(active)
            button.setProperty(
                "checked",
                "true" if active else "false",
            )

            button.clicked.connect(
                lambda checked=False, cat=category:
                self._set_category_filter(cat)
            )

            self._filter_buttons[label] = button
            filter_row.addWidget(button)

        filter_row.addStretch(1)

        layout.addLayout(filter_row)

        self.menu_scroll = QScrollArea()
        self.menu_scroll.setWidgetResizable(True)
        self.menu_scroll.setFrameShape(QFrame.NoFrame)

        self.menu_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff
        )

        self.menu_container = QWidget()

        self.menu_grid = QGridLayout(
            self.menu_container
        )

        self.menu_grid.setContentsMargins(
            1,
            1,
            1,
            1,
        )

        self.menu_grid.setHorizontalSpacing(8)
        self.menu_grid.setVerticalSpacing(8)

        self.menu_scroll.setWidget(
            self.menu_container
        )

        layout.addWidget(
            self.menu_scroll,
            1,
        )

        return card

    def _set_category_filter(
        self,
        category: str | None,
    ) -> None:
        self.current_category = category

        for label, value in self.CATEGORY_FILTERS:
            button = self._filter_buttons[label]

            active = value == category

            button.blockSignals(True)
            button.setChecked(active)

            button.setProperty(
                "checked",
                "true" if active else "false",
            )

            button.style().unpolish(button)
            button.style().polish(button)
            button.update()

            button.blockSignals(False)

        self._refresh_menu()

    def _clear_menu(self) -> None:
        while self.menu_grid.count():
            item = self.menu_grid.takeAt(0)

            widget = item.widget()

            if widget is not None:
                widget.deleteLater()

    def _refresh_menu(self) -> None:
        self._clear_menu()

        visible = [
            dish
            for dish in MENU_ITEMS
            if (
                self.current_category is None
                or dish["category"]
                == self.current_category
            )
        ]

        # Exactly 3 columns.
        columns = 3

        for index, dish in enumerate(visible):
            row = index // columns
            column = index % columns

            self.menu_grid.addWidget(
                self._create_dish_card(dish),
                row,
                column,
            )

        for column in range(columns):
            self.menu_grid.setColumnStretch(
                column,
                1,
            )

    # ================================================================
    # DISH CARD — SHOWCASE DESIGN
    # ================================================================

    def _create_dish_card(
        self,
        dish: dict[str, Any],
    ) -> QFrame:
        """
        Build a compact showcase card.

        Design goals:
        - 3 columns x 2 visible rows
        - image remains the visual hero
        - no opaque or blurred strip over artwork
        - name/region float directly over image
        - subtle text shadow improves readability
        - operational controls remain below image
        """

        card = QFrame()
        card.setObjectName("DishCard")

        card.setMinimumWidth(165)
        card.setMinimumHeight(205)
        card.setMaximumHeight(235)

        outer = QVBoxLayout(card)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # ------------------------------------------------------------
        # HERO IMAGE AREA
        # ------------------------------------------------------------

        photo_area = QFrame()
        photo_area.setObjectName("DishPhotoArea")

        photo_area.setMinimumHeight(135)
        photo_area.setMaximumHeight(150)

        photo_layout = QGridLayout(photo_area)
        photo_layout.setContentsMargins(0, 0, 0, 0)
        photo_layout.setSpacing(0)

        image_label = QLabel()
        image_label.setObjectName("DishImage")
        image_label.setAlignment(Qt.AlignCenter)

        image_label.setMinimumHeight(135)

        image_path = dish.get("image")

        if image_path:
            pixmap = QPixmap(
                asset_path(
                    str(image_path)
                )
            )

            if not pixmap.isNull():
                # SHOWCASE RULE:
                # Preserve the entire cultural cup / holder rather than
                # cropping its distinctive design.
                image_label.setPixmap(
                    pixmap.scaled(
                        320,
                        150,
                        Qt.KeepAspectRatio,
                        Qt.SmoothTransformation,
                    )
                )

            else:
                image_label.setText(
                    str(dish["region"])
                )

        else:
            image_label.setText(
                str(dish["region"])
            )

        photo_layout.addWidget(
            image_label,
            0,
            0,
        )

        # ------------------------------------------------------------
        # TEXT DIRECTLY OVER IMAGE
        # ------------------------------------------------------------

        text_overlay = QWidget()
        text_overlay.setObjectName(
            "DishTextOverlay"
        )

        text_layout = QVBoxLayout(
            text_overlay
        )

        text_layout.setContentsMargins(
            8,
            4,
            8,
            5,
        )
        text_layout.setSpacing(0)

        name = QLabel(
            str(dish["name"])
        )
        name.setObjectName("DishName")

        region = QLabel(
            str(dish["region"])
        )
        region.setObjectName("DishRegion")

        # Give the TEXT a shadow rather than covering the photograph.
        name_shadow = QGraphicsDropShadowEffect(name)
        name_shadow.setBlurRadius(5.0)
        name_shadow.setOffset(1.0, 1.0)
        name_shadow.setColor(
            QColor(0, 0, 0, 235)
        )
        name.setGraphicsEffect(
            name_shadow
        )

        region_shadow = QGraphicsDropShadowEffect(region)
        region_shadow.setBlurRadius(4.0)
        region_shadow.setOffset(1.0, 1.0)
        region_shadow.setColor(
            QColor(0, 0, 0, 235)
        )
        region.setGraphicsEffect(
            region_shadow
        )

        text_layout.addWidget(name)
        text_layout.addWidget(region)

        photo_layout.addWidget(
            text_overlay,
            0,
            0,
            Qt.AlignLeft
            | Qt.AlignRight
            | Qt.AlignBottom,
        )

        # ------------------------------------------------------------
        # INFO BUTTON
        # ------------------------------------------------------------

        info_button = QPushButton("ⓘ")
        info_button.setObjectName("InfoButton")

        info_button.setFixedSize(
            30,
            30,
        )

        info_button.setToolTip(
            f"About {dish['name']}"
        )

        info_button.clicked.connect(
            lambda checked=False, d=dish:
            self._show_dish_dialog(d)
        )

        photo_layout.addWidget(
            info_button,
            0,
            0,
            Qt.AlignTop
            | Qt.AlignRight,
        )

        outer.addWidget(
            photo_area,
            3,
        )

        # ------------------------------------------------------------
        # OPERATIONAL FOOTER
        # ------------------------------------------------------------

        controls_frame = QFrame()
        controls_frame.setObjectName(
            "DishControls"
        )

        controls = QVBoxLayout(
            controls_frame
        )

        controls.setContentsMargins(
            8,
            4,
            8,
            6,
        )

        controls.setSpacing(3)

        try:
            makeable = (
                self.inventory_ctrl
                .get_makeable_portions(
                    str(dish["id"])
                )
            )
        except (ValueError, KeyError):
            makeable = 0

        meta_row = QHBoxLayout()
        meta_row.setSpacing(5)

        price = QLabel(
            f"₹{float(dish['price']):,.0f}"
        )
        price.setObjectName(
            "DishPrice"
        )

        makeable_label = QLabel(
            f"Makeable: {makeable}"
        )
        makeable_label.setObjectName(
            "MutedLabel"
        )

        meta_row.addWidget(price)
        meta_row.addStretch(1)
        meta_row.addWidget(
            makeable_label
        )

        action_row = QHBoxLayout()
        action_row.setSpacing(5)

        quantity = QSpinBox()

        if makeable > 0:
            quantity.setRange(
                1,
                min(25, makeable),
            )
        else:
            quantity.setRange(1, 1)
            quantity.setEnabled(False)

        quantity.setFixedWidth(54)

        sold = QPushButton("Sold")
        sold.setObjectName("SoldButton")

        sold.setEnabled(
            makeable > 0
        )

        dish_id = str(dish["id"])

        sold.clicked.connect(
            lambda checked=False,
            did=dish_id,
            spin=quantity:
            self.sale_requested.emit(
                did,
                spin.value(),
            )
        )

        action_row.addWidget(quantity)
        action_row.addWidget(
            sold,
            1,
        )

        controls.addLayout(meta_row)
        controls.addLayout(action_row)

        outer.addWidget(
            controls_frame,
            1,
        )

        return card

    # ================================================================
    # DISH DETAIL DIALOG
    # ================================================================

    def _show_dish_dialog(
        self,
        dish: dict[str, Any],
    ) -> None:
        dialog = QDialog(self)
        dialog.setObjectName(
            "DishDetailDialog"
        )

        dialog.setWindowTitle(
            str(dish["name"])
        )

        dialog.resize(
            700,
            690,
        )

        dialog.setMinimumSize(
            600,
            580,
        )

        root = QVBoxLayout(dialog)
        root.setContentsMargins(
            18,
            18,
            18,
            18,
        )
        root.setSpacing(12)

        # ------------------------------------------------------------
        # LARGE SHOWCASE IMAGE
        # ------------------------------------------------------------

        image = QLabel()
        image.setObjectName("DialogImage")
        image.setAlignment(Qt.AlignCenter)

        image.setMinimumHeight(260)
        image.setMaximumHeight(310)

        image_path = dish.get("image")

        if image_path:
            pixmap = QPixmap(
                asset_path(
                    str(image_path)
                )
            )

            if not pixmap.isNull():
                image.setPixmap(
                    pixmap.scaled(
                        650,
                        300,
                        Qt.KeepAspectRatio,
                        Qt.SmoothTransformation,
                    )
                )

            else:
                image.setText(
                    str(dish["region"])
                )

        root.addWidget(image)

        # ------------------------------------------------------------
        # TITLE / CATEGORY / PRICE
        # ------------------------------------------------------------

        heading = QHBoxLayout()

        title_box = QVBoxLayout()

        name = QLabel(
            str(dish["name"])
        )
        name.setObjectName(
            "PageTitle"
        )

        category_name = (
            self.CATEGORY_NAMES.get(
                str(dish["category"]),
                str(dish["category"]),
            )
        )

        subtitle = QLabel(
            f"{dish['region']}  •  "
            f"{category_name}"
        )
        subtitle.setObjectName(
            "MutedLabel"
        )

        title_box.addWidget(name)
        title_box.addWidget(subtitle)

        price = QLabel(
            f"₹{float(dish['price']):,.0f}"
        )
        price.setObjectName(
            "KpiValue"
        )

        heading.addLayout(
            title_box,
            1,
        )

        heading.addWidget(
            price,
            0,
            Qt.AlignTop,
        )

        root.addLayout(heading)

        # ------------------------------------------------------------
        # DESCRIPTION
        # ------------------------------------------------------------

        story_title = QLabel(
            "The Story"
        )
        story_title.setObjectName(
            "SectionTitle"
        )

        description = QLabel(
            str(dish["description"])
        )
        description.setWordWrap(True)

        root.addWidget(story_title)
        root.addWidget(description)

        # ------------------------------------------------------------
        # INGREDIENTS
        # ------------------------------------------------------------

        recipe_title = QLabel(
            "Ingredients • One Serving"
        )
        recipe_title.setObjectName(
            "SectionTitle"
        )

        root.addWidget(recipe_title)

        recipe = dish.get(
            "recipe",
            {},
        )

        recipe_table = QTableWidget(
            len(recipe),
            3,
        )

        recipe_table.setObjectName(
            "RecipeTable"
        )

        recipe_table.setHorizontalHeaderLabels(
            [
                "Ingredient",
                "Quantity",
                "Unit",
            ]
        )

        recipe_table.setEditTriggers(
            QAbstractItemView.NoEditTriggers
        )

        recipe_table.setSelectionMode(
            QAbstractItemView.NoSelection
        )

        recipe_table.verticalHeader().hide()
        recipe_table.setShowGrid(False)

        header = recipe_table.horizontalHeader()

        header.setSectionResizeMode(
            0,
            QHeaderView.Stretch,
        )

        header.setSectionResizeMode(
            1,
            QHeaderView.ResizeToContents,
        )

        header.setSectionResizeMode(
            2,
            QHeaderView.ResizeToContents,
        )

        for row, (
            ingredient,
            quantity,
        ) in enumerate(
            recipe.items()
        ):
            metadata = INITIAL_INVENTORY.get(
                ingredient,
                {},
            )

            unit = str(
                metadata.get(
                    "unit",
                    "",
                )
            )

            self._table_text(
                recipe_table,
                row,
                0,
                self._display_name(
                    ingredient
                ),
            )

            self._table_text(
                recipe_table,
                row,
                1,
                self._format_quantity(
                    float(quantity),
                    unit,
                ),
                Qt.AlignRight
                | Qt.AlignVCenter,
            )

            self._table_text(
                recipe_table,
                row,
                2,
                unit,
            )

        recipe_table.resizeRowsToContents()

        recipe_table.setMaximumHeight(
            min(
                210,
                48
                + max(
                    1,
                    len(recipe),
                )
                * 31,
            )
        )

        root.addWidget(recipe_table)

        # ------------------------------------------------------------
        # FOOTER
        # ------------------------------------------------------------

        try:
            makeable = (
                self.inventory_ctrl
                .get_makeable_portions(
                    str(dish["id"])
                )
            )
        except (ValueError, KeyError):
            makeable = 0

        footer = QHBoxLayout()

        makeable_label = QLabel(
            f"Makeable now: "
            f"{makeable} portions"
        )
        makeable_label.setObjectName(
            "SectionTitle"
        )

        close_button = QPushButton(
            "Close"
        )

        close_button.clicked.connect(
            dialog.accept
        )

        footer.addWidget(
            makeable_label
        )

        footer.addStretch(1)

        footer.addWidget(
            close_button
        )

        root.addLayout(footer)

        dialog.exec()

    # ================================================================
    # LIVE ALERTS
    # ================================================================

    def _build_operations_alerts_card(
        self,
    ) -> QFrame:
        card, layout = self._make_card(
            "Rush & Ingredient Alerts"
        )

        self.operations_alerts = QLabel()

        self.operations_alerts.setWordWrap(
            True
        )

        self.operations_alerts.setAlignment(
            Qt.AlignTop
            | Qt.AlignLeft
        )

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(
            QFrame.NoFrame
        )

        scroll.setWidget(
            self.operations_alerts
        )

        layout.addWidget(scroll)

        return card

    def _refresh_operations_alerts(
        self,
    ) -> None:
        now = datetime.now()

        lines: list[str] = []

        try:
            peak_alerts = (
                self.forecaster
                .get_peak_alerts(
                    self.current_weekday,
                    self.current_crowd,
                    now,
                )
            )
        except (
            ValueError,
            TypeError,
        ):
            peak_alerts = []

        lines.append(
            "<b>Upcoming Rush</b>"
        )

        if peak_alerts:
            for alert in peak_alerts:
                message = str(
                    alert.get(
                        "message",
                        "",
                    )
                )

                if message:
                    lines.append(
                        f"• {message}"
                    )
        else:
            lines.append(
                "No major rush predicted "
                "15–45 minutes ahead."
            )

        try:
            analysis = (
                self.inventory_ctrl
                .analyze_requirements(
                    self.current_weekday,
                    self.current_crowd,
                    now=now,
                )
            )
        except (
            ValueError,
            TypeError,
        ):
            analysis = []

        shortages = [
            item
            for item in analysis
            if (
                item.get("status")
                == "Shortage"
                and float(
                    item.get(
                        "recommended_order_qty",
                        0.0,
                    )
                )
                > 0
            )
        ]

        lines.append("")
        lines.append(
            "<b>Live Ingredient Needs</b>"
        )

        if not shortages:
            lines.append(
                "Remaining stock is sufficient "
                "for the current forecast."
            )
        else:
            shortages.sort(
                key=lambda item:
                float(
                    item.get(
                        "estimated_cost",
                        0.0,
                    )
                ),
                reverse=True,
            )

            for item in shortages[:6]:
                ingredient = self._display_name(
                    str(item["ingredient"])
                )

                unit = str(item["unit"])

                buy = float(
                    item[
                        "recommended_order_qty"
                    ]
                )

                cost = float(
                    item["estimated_cost"]
                )

                lines.append(
                    f"• {ingredient}: buy "
                    f"{self._format_quantity(buy, unit)} "
                    f"{unit} • ₹{cost:,.0f}"
                )

            if len(shortages) > 6:
                lines.append(
                    f"• +{len(shortages) - 6} "
                    "more ingredient needs"
                )

        self.operations_alerts.setText(
            "<br>".join(lines)
        )

    # ================================================================
    # PURCHASE PLAN
    # ================================================================

    def show_purchase_plan(
        self,
    ) -> None:
        """Show complete full-day stock purchase recommendations."""

        try:
            analysis = (
                self.inventory_ctrl
                .analyze_requirements(
                    self.current_weekday,
                    self.current_crowd,
                    now=None,
                )
            )

        except (
            ValueError,
            TypeError,
        ) as exc:
            dialog = QDialog(self)

            dialog.setWindowTitle(
                "Today's Purchase Plan"
            )

            layout = QVBoxLayout(dialog)

            message = QLabel(
                "Purchase plan could not "
                f"be calculated:\n{exc}"
            )

            message.setWordWrap(True)

            close = QPushButton("Close")
            close.clicked.connect(
                dialog.accept
            )

            layout.addWidget(message)
            layout.addWidget(close)

            dialog.exec()
            return

        purchases = [
            item
            for item in analysis
            if float(
                item.get(
                    "recommended_order_qty",
                    0.0,
                )
            )
            > 0
        ]

        purchases.sort(
            key=lambda item:
                float(
                    item.get(
                        "estimated_cost",
                        0.0,
                    )
                ),
            reverse=True,
        )

        dialog = QDialog(self)
        dialog.setObjectName(
            "PurchasePlanDialog"
        )

        dialog.setWindowTitle(
            "Today's Purchase Plan"
        )

        dialog.resize(
            820,
            620,
        )

        dialog.setMinimumSize(
            700,
            500,
        )

        root = QVBoxLayout(dialog)

        root.setContentsMargins(
            20,
            20,
            20,
            20,
        )

        root.setSpacing(10)

        title = QLabel(
            "Today's Purchase Plan"
        )
        title.setObjectName(
            "PageTitle"
        )

        condition = QLabel(
            f"{self.current_weekday}  •  "
            f"{self.current_crowd}"
        )
        condition.setObjectName(
            "KpiValue"
        )

        explanation = QLabel(
            "Recommended stock purchases based on today's "
            "full-day predicted demand and safety stock."
        )
        explanation.setObjectName(
            "MutedLabel"
        )
        explanation.setWordWrap(True)

        cultural_line = QLabel(
            "UNITYBUCKS  •  "
            "Prepare with foresight  •  "
            "Serve with warmth"
        )
        cultural_line.setObjectName(
            "CulturalAccent"
        )

        root.addWidget(title)
        root.addWidget(condition)
        root.addWidget(explanation)
        root.addWidget(cultural_line)

        if purchases:
            table = QTableWidget(
                len(purchases),
                7,
            )

            table.setObjectName(
                "RecipeTable"
            )

            table.setHorizontalHeaderLabels(
                [
                    "Ingredient",
                    "Current",
                    "Predicted Need",
                    "Safety",
                    "Buy",
                    "Unit",
                    "Est. Cost ₹",
                ]
            )

            table.setEditTriggers(
                QAbstractItemView.NoEditTriggers
            )

            table.setSelectionMode(
                QAbstractItemView.NoSelection
            )

            table.verticalHeader().hide()
            table.setShowGrid(False)

            header = table.horizontalHeader()

            header.setSectionResizeMode(
                0,
                QHeaderView.Stretch,
            )

            for column in range(1, 7):
                header.setSectionResizeMode(
                    column,
                    QHeaderView.ResizeToContents,
                )

            total_cost = 0.0

            for row, item in enumerate(
                purchases
            ):
                ingredient = str(
                    item["ingredient"]
                )

                unit = str(
                    item["unit"]
                )

                current = float(
                    item["current_stock"]
                )

                predicted = float(
                    item["predicted_need"]
                )

                safety = float(
                    item["safety_stock"]
                )

                buy = float(
                    item[
                        "recommended_order_qty"
                    ]
                )

                cost = float(
                    item["estimated_cost"]
                )

                total_cost += cost

                values = (
                    self._display_name(
                        ingredient
                    ),
                    self._format_quantity(
                        current,
                        unit,
                    ),
                    self._format_quantity(
                        predicted,
                        unit,
                    ),
                    self._format_quantity(
                        safety,
                        unit,
                    ),
                    self._format_quantity(
                        buy,
                        unit,
                    ),
                    unit,
                    f"{cost:,.2f}",
                )

                for column, value in enumerate(
                    values
                ):
                    alignment = (
                        Qt.AlignLeft
                        | Qt.AlignVCenter
                    )

                    if column in (
                        1,
                        2,
                        3,
                        4,
                        6,
                    ):
                        alignment = (
                            Qt.AlignRight
                            | Qt.AlignVCenter
                        )

                    self._table_text(
                        table,
                        row,
                        column,
                        value,
                        alignment,
                    )

            table.resizeRowsToContents()

            root.addWidget(
                table,
                1,
            )

            total = QLabel(
                "Estimated Total Purchase Cost: "
                f"₹{total_cost:,.2f}"
            )

            total.setObjectName(
                "KpiValue"
            )

            root.addWidget(total)

        else:
            sufficient = QFrame()
            sufficient.setObjectName(
                "PurchaseSuccess"
            )

            sufficient_layout = QVBoxLayout(
                sufficient
            )

            message = QLabel(
                "✓ Current stock is sufficient for "
                "today's predicted demand and safety stock."
            )

            message.setObjectName(
                "SectionTitle"
            )

            message.setWordWrap(True)

            sufficient_layout.addWidget(
                message
            )

            root.addWidget(
                sufficient,
                1,
            )

        note = QLabel(
            "Planning recommendation only • "
            "No inventory is automatically purchased or modified."
        )

        note.setObjectName(
            "MutedLabel"
        )

        root.addWidget(note)

        footer = QHBoxLayout()
        footer.addStretch(1)

        close = QPushButton(
            "Close"
        )

        close.setMinimumWidth(100)

        close.clicked.connect(
            dialog.accept
        )

        footer.addWidget(close)

        root.addLayout(footer)

        dialog.exec()

    # ================================================================
    # PUBLIC API
    # ================================================================

    def refresh_dashboard(
        self,
        weekday: str,
        crowd: str,
    ) -> None:
        self.current_weekday = weekday
        self.current_crowd = crowd

        self._refresh_equipment()
        self._refresh_pantry()
        self._refresh_menu()
        self._refresh_operations_alerts()

    def show_peak_alert(
        self,
        message: str,
    ) -> None:
        if not message:
            return

        self.alert_banner_label.setText(
            message
        )

        self.alert_banner.show()

    # ================================================================
    # FRESHNESS
    # ================================================================

    def _freshness_text(
        self,
        ingredient: str,
    ) -> str:
        metadata = INITIAL_INVENTORY.get(
            ingredient
        )

        if not metadata:
            return "Unknown"

        days_stocked = int(
            metadata.get(
                "days_stocked",
                0,
            )
        )

        shelf_life = int(
            metadata.get(
                "shelf_life_days",
                0,
            )
        )

        if shelf_life <= 0:
            return "Unknown"

        remaining = (
            shelf_life
            - days_stocked
        )

        if remaining <= 0:
            return "Expired"

        ratio = (
            remaining
            / shelf_life
        )

        if (
            remaining <= 2
            or ratio <= 0.20
        ):
            return (
                f"Use Soon ({remaining}d)"
            )

        return (
            f"Fresh ({remaining}d)"
        )

    # ================================================================
    # HELPERS
    # ================================================================

    @staticmethod
    def _display_name(
        value: str,
    ) -> str:
        return (
            value.replace(
                "_",
                " ",
            )
            .strip()
            .title()
        )

    @staticmethod
    def _format_quantity(
        quantity: float,
        unit: str,
    ) -> str:
        if unit == "piece":
            return str(
                int(round(quantity))
            )

        if float(quantity).is_integer():
            return str(
                int(quantity)
            )

        return (
            f"{quantity:.2f}"
            .rstrip("0")
            .rstrip(".")
        )

    @staticmethod
    def _table_text(
        table: QTableWidget,
        row: int,
        column: int,
        text: str,
        alignment=(
            Qt.AlignLeft
            | Qt.AlignVCenter
        ),
    ) -> None:
        item = QTableWidgetItem(
            str(text)
        )

        item.setTextAlignment(
            alignment
        )

        table.setItem(
            row,
            column,
            item,
        )
