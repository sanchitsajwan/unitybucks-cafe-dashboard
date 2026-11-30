from __future__ import annotations

import logging
import sqlite3
import sys
from datetime import date, datetime
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from about import AboutView
from analytics import AnalyticsView
from dashboard import DashboardView
from data import (
    CROWD_MULTIPLIERS,
    LOGO_PATH,
    WEEKDAY_MULTIPLIERS,
    asset_path,
)
from database import DatabaseManager
from forecasting import DemandForecaster
from inventory import InventoryController


logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)s: %(message)s",
)

LOGGER = logging.getLogger("UnityBucks")


class OpeningConditionsDialog(QDialog):
    """Collect operating conditions before the café dashboard opens."""

    def __init__(
        self,
        default_weekday: str,
        default_crowd: str = "Normal",
        default_event_name: str = "",
        parent=None,
    ) -> None:
        super().__init__(parent)

        self.setWindowTitle(
            "UnityBucks — Opening Conditions"
        )
        self.setModal(True)
        self.setMinimumWidth(400)

        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(14)

        title = QLabel("Opening Conditions")
        title.setObjectName("SectionTitle")

        description = QLabel(
            "Choose today's operating conditions. "
            "These values control UnityBucks' deterministic "
            "demand forecast and full-day purchase plan."
        )
        description.setObjectName("MutedLabel")
        description.setWordWrap(True)

        root.addWidget(title)
        root.addWidget(description)

        form = QFormLayout()
        form.setSpacing(10)

        self.weekday_combo = QComboBox()
        self.weekday_combo.addItems(
            list(WEEKDAY_MULTIPLIERS.keys())
        )

        weekday_index = self.weekday_combo.findText(
            default_weekday
        )

        if weekday_index >= 0:
            self.weekday_combo.setCurrentIndex(
                weekday_index
            )

        self.crowd_combo = QComboBox()
        self.crowd_combo.addItems(
            list(CROWD_MULTIPLIERS.keys())
        )

        crowd_index = self.crowd_combo.findText(
            default_crowd
        )

        if crowd_index >= 0:
            self.crowd_combo.setCurrentIndex(
                crowd_index
            )

        self.event_name_edit = QLineEdit()
        self.event_name_edit.setPlaceholderText(
            "Optional — e.g. Campus Fest"
        )
        self.event_name_edit.setText(
            default_event_name
        )

        form.addRow(
            "Weekday:",
            self.weekday_combo,
        )
        form.addRow(
            "Crowd:",
            self.crowd_combo,
        )
        form.addRow(
            "Event:",
            self.event_name_edit,
        )

        root.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.Ok
            | QDialogButtonBox.Cancel
        )

        buttons.button(
            QDialogButtonBox.Ok
        ).setText("Open Café")

        buttons.accepted.connect(
            self.accept
        )
        buttons.rejected.connect(
            self.reject
        )

        root.addWidget(buttons)

    def conditions(
        self,
    ) -> tuple[str, str, str]:
        return (
            self.weekday_combo.currentText(),
            self.crowd_combo.currentText(),
            self.event_name_edit.text().strip(),
        )


class MainWindow(QMainWindow):
    """Main UnityBucks desktop application window."""

    HOME_PAGE = 0
    ANALYTICS_PAGE = 1
    ABOUT_PAGE = 2

    def __init__(self) -> None:
        super().__init__()

        self.setWindowTitle(
            "UnityBucks — Café Operations"
        )

        self.resize(1280, 800)
        self.setMinimumSize(1080, 700)

        # ------------------------------------------------------------
        # BUSINESS LAYER
        # ------------------------------------------------------------

        self.db = DatabaseManager()
        self.db.initialize_db()

        self.forecaster = DemandForecaster()

        self.inventory_ctrl = InventoryController(
            self.db,
            self.forecaster,
        )

        # ------------------------------------------------------------
        # CURRENT CONDITIONS
        # ------------------------------------------------------------

        self.current_weekday = (
            datetime.now().strftime("%A")
        )
        self.current_crowd = "Normal"
        self.current_event_name = ""

        # Rush-alert de-duplication only.
        # This is NOT used for purchase-plan popups.
        self._shown_alerts: set[
            tuple[str, str]
        ] = set()

        self._nav_buttons: list[
            QPushButton
        ] = []

        # Used to distinguish navigation INTO Home from ordinary
        # dashboard refreshes caused by sales/restocks/services.
        self._current_page_index: int | None = None

        # Prevent the initial _switch_page() call from opening the
        # purchase plan before the main window is actually visible.
        self._startup_complete = False

        # ------------------------------------------------------------
        # STARTUP CONDITIONS
        # ------------------------------------------------------------

        self._load_opening_conditions()

        # ------------------------------------------------------------
        # UI
        # ------------------------------------------------------------

        self._build_ui()
        self._connect_signals()

        # Populate all views without opening purchase-plan dialogs.
        self._refresh_operational_views()

        self._configure_rush_timer()

        self.statusBar().showMessage(
            "UnityBucks ready.",
            4000,
        )

    # ================================================================
    # STARTUP CONDITIONS
    # ================================================================

    def _load_opening_conditions(
        self,
    ) -> None:
        today_iso = date.today().isoformat()

        try:
            saved = self.db.get_opening_conditions(
                today_iso
            )

        except sqlite3.Error as exc:
            LOGGER.warning(
                "Could not read saved opening conditions: %s",
                exc,
            )
            saved = None

        default_weekday = (
            datetime.now().strftime("%A")
        )
        default_crowd = "Normal"
        default_event = ""

        if saved:
            saved_weekday = str(
                saved.get(
                    "weekday",
                    default_weekday,
                )
            )

            saved_crowd = str(
                saved.get(
                    "crowd",
                    default_crowd,
                )
            )

            if (
                saved_weekday
                in WEEKDAY_MULTIPLIERS
            ):
                default_weekday = saved_weekday

            if (
                saved_crowd
                in CROWD_MULTIPLIERS
            ):
                default_crowd = saved_crowd

            default_event = str(
                saved.get(
                    "event_name",
                    "",
                )
                or ""
            )

        dialog = OpeningConditionsDialog(
            default_weekday,
            default_crowd,
            default_event,
            self,
        )

        result = dialog.exec()

        if result == QDialog.Accepted:
            (
                self.current_weekday,
                self.current_crowd,
                self.current_event_name,
            ) = dialog.conditions()

        else:
            # Cancelling does not terminate UnityBucks.
            # Use the stored/default conditions.
            self.current_weekday = (
                default_weekday
            )
            self.current_crowd = (
                default_crowd
            )
            self.current_event_name = (
                default_event
            )

        try:
            self.db.save_opening_conditions(
                today_iso,
                self.current_weekday,
                self.current_crowd,
                self.current_event_name,
            )

        except (
            ValueError,
            sqlite3.Error,
        ) as exc:
            LOGGER.warning(
                "Could not save opening conditions: %s",
                exc,
            )

    # ================================================================
    # UI CONSTRUCTION
    # ================================================================

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)

        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        sidebar = self._build_sidebar()

        self.stack = QStackedWidget()

        self.dashboard_view = DashboardView(
            self.db,
            self.forecaster,
            self.inventory_ctrl,
        )

        self.analytics_view = AnalyticsView(
            self.db,
            self.forecaster,
        )

        self.about_view = AboutView()

        self.stack.addWidget(
            self.dashboard_view
        )

        self.stack.addWidget(
            self.analytics_view
        )

        self.stack.addWidget(
            self.about_view
        )

        root.addWidget(sidebar)
        root.addWidget(self.stack, 1)

        self.setStatusBar(
            QStatusBar()
        )

        # Set initial Home page WITHOUT triggering the purchase plan.
        self.stack.setCurrentIndex(
            self.HOME_PAGE
        )

        self._current_page_index = (
            self.HOME_PAGE
        )

        self._update_nav_state(
            self.HOME_PAGE
        )

    def _build_sidebar(
        self,
    ) -> QFrame:
        sidebar = QFrame()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(230)

        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(
            16,
            20,
            16,
            18,
        )
        layout.setSpacing(10)

        # ------------------------------------------------------------
        # LOGO
        # ------------------------------------------------------------

        logo_label = QLabel()
        logo_label.setAlignment(
            Qt.AlignCenter
        )
        logo_label.setFixedHeight(100)

        logo = QPixmap(
            asset_path(LOGO_PATH)
        )

        if not logo.isNull():
            logo_label.setPixmap(
                logo.scaled(
                    88,
                    88,
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation,
                )
            )

        else:
            logo_label.setText(
                "UNITYBUCKS"
            )

        brand = QLabel("UNITYBUCKS")
        brand.setObjectName("PageTitle")
        brand.setAlignment(
            Qt.AlignCenter
        )

        layout.addWidget(logo_label)
        layout.addWidget(brand)

        spacer = QWidget()
        spacer.setFixedHeight(8)

        layout.addWidget(spacer)

        # ------------------------------------------------------------
        # NAVIGATION
        # ------------------------------------------------------------

        pages = (
            "Home Dashboard",
            "Sales History & Graphs",
            "About Café",
        )

        for index, title in enumerate(
            pages
        ):
            button = QPushButton(title)
            button.setObjectName(
                "NavButton"
            )

            button.setProperty(
                "active",
                "false",
            )

            button.clicked.connect(
                lambda checked=False, i=index:
                self._switch_page(i)
            )

            self._nav_buttons.append(
                button
            )

            layout.addWidget(button)

        layout.addStretch(1)

        # ------------------------------------------------------------
        # LIVE CONDITIONS
        # ------------------------------------------------------------

        heading = QLabel(
            "LIVE CONDITIONS"
        )
        heading.setObjectName(
            "MutedLabel"
        )

        weekday_label = QLabel(
            "Weekday"
        )
        weekday_label.setObjectName(
            "MutedLabel"
        )

        self.weekday_combo = QComboBox()

        self.weekday_combo.addItems(
            list(
                WEEKDAY_MULTIPLIERS.keys()
            )
        )

        weekday_index = (
            self.weekday_combo.findText(
                self.current_weekday
            )
        )

        if weekday_index >= 0:
            self.weekday_combo.setCurrentIndex(
                weekday_index
            )

        crowd_label = QLabel(
            "Crowd Level"
        )
        crowd_label.setObjectName(
            "MutedLabel"
        )

        self.crowd_combo = QComboBox()

        self.crowd_combo.addItems(
            list(
                CROWD_MULTIPLIERS.keys()
            )
        )

        crowd_index = (
            self.crowd_combo.findText(
                self.current_crowd
            )
        )

        if crowd_index >= 0:
            self.crowd_combo.setCurrentIndex(
                crowd_index
            )

        layout.addWidget(heading)
        layout.addWidget(weekday_label)
        layout.addWidget(
            self.weekday_combo
        )
        layout.addWidget(crowd_label)
        layout.addWidget(
            self.crowd_combo
        )

        # ------------------------------------------------------------
        # EVENT LABEL
        # ------------------------------------------------------------

        self.event_label = QLabel()
        self.event_label.setObjectName(
            "MutedLabel"
        )
        self.event_label.setWordWrap(True)

        self._update_event_label()

        layout.addWidget(
            self.event_label
        )

        return sidebar

    # ================================================================
    # SIGNAL WIRING
    # ================================================================

    def _connect_signals(
        self,
    ) -> None:
        self.dashboard_view.sale_requested.connect(
            self._handle_sale
        )

        self.dashboard_view.restock_requested.connect(
            self._handle_restock
        )

        self.dashboard_view.service_requested.connect(
            self._handle_service
        )

        self.analytics_view.void_sale_requested.connect(
            self._handle_void_sale
        )

        self.weekday_combo.currentTextChanged.connect(
            self._conditions_changed
        )

        self.crowd_combo.currentTextChanged.connect(
            self._conditions_changed
        )

    # ================================================================
    # INITIAL PURCHASE PLAN
    # ================================================================

    def show_initial_purchase_plan(
        self,
    ) -> None:
        """
        Called after MainWindow.show().

        The main window must already be visible before the modal
        purchase-plan dialog is opened.
        """
        if self._startup_complete:
            return

        self._startup_complete = True

        self.dashboard_view.refresh_dashboard(
            self.current_weekday,
            self.current_crowd,
        )

        self.dashboard_view.show_purchase_plan()

    # ================================================================
    # NAVIGATION
    # ================================================================

    def _switch_page(
        self,
        index: int,
    ) -> None:
        if (
            index < 0
            or index >= self.stack.count()
        ):
            return

        previous_index = (
            self._current_page_index
        )

        # Clicking Home while ALREADY on Home is not considered
        # navigating into the page and therefore does not spam the
        # purchase-plan popup.
        navigating_into_home = (
            index == self.HOME_PAGE
            and previous_index
            != self.HOME_PAGE
        )

        self.stack.setCurrentIndex(
            index
        )

        self._current_page_index = index

        self._update_nav_state(index)

        # ------------------------------------------------------------
        # HOME
        # ------------------------------------------------------------

        if index == self.HOME_PAGE:
            self.dashboard_view.refresh_dashboard(
                self.current_weekday,
                self.current_crowd,
            )

            if (
                navigating_into_home
                and self._startup_complete
            ):
                # Schedule after navigation has visually completed.
                QTimer.singleShot(
                    0,
                    self.dashboard_view.show_purchase_plan,
                )

        # ------------------------------------------------------------
        # ANALYTICS
        # ------------------------------------------------------------

        elif index == self.ANALYTICS_PAGE:
            self.analytics_view.refresh_charts(
                self.current_weekday,
                self.current_crowd,
            )

        # About page contains static/current data and does not require
        # operational refresh on every navigation.

    def _update_nav_state(
        self,
        active_index: int,
    ) -> None:
        for index, button in enumerate(
            self._nav_buttons
        ):
            active = (
                index == active_index
            )

            button.setProperty(
                "active",
                "true"
                if active
                else "false",
            )

            button.style().unpolish(
                button
            )

            button.style().polish(
                button
            )

            button.update()

    # ================================================================
    # CONDITION CHANGES
    # ================================================================

    def _conditions_changed(
        self,
        _text: str,
    ) -> None:
        self.current_weekday = (
            self.weekday_combo.currentText()
        )

        self.current_crowd = (
            self.crowd_combo.currentText()
        )

        # Refresh forecasts immediately, but DO NOT show the purchase
        # plan merely because a condition was changed.
        self._refresh_operational_views()

        try:
            self.db.save_opening_conditions(
                date.today().isoformat(),
                self.current_weekday,
                self.current_crowd,
                self.current_event_name,
            )

        except (
            ValueError,
            sqlite3.Error,
        ) as exc:
            QMessageBox.warning(
                self,
                "Conditions Error",
                str(exc),
            )

        self._check_rush_alerts()

        self.statusBar().showMessage(
            (
                "Forecast conditions updated — "
                f"{self.current_weekday} • "
                f"{self.current_crowd}."
            ),
            4000,
        )

    # ================================================================
    # SALE
    # ================================================================

    def _handle_sale(
        self,
        dish_id: str,
        quantity: int,
    ) -> None:
        try:
            result = self.db.complete_sale(
                dish_id,
                quantity,
            )

            # Refresh only. Do NOT show purchase plan.
            self._refresh_operational_views()

            total = float(
                result["total_price"]
            )

            self.statusBar().showMessage(
                (
                    f"Sale completed — "
                    f"{quantity} item(s), "
                    f"₹{total:,.2f}."
                ),
                5000,
            )

            stock_alerts = result.get(
                "alerts",
                [],
            )

            if stock_alerts:
                self.dashboard_view.show_peak_alert(
                    "\n".join(
                        str(alert)
                        for alert
                        in stock_alerts
                    )
                )

        except ValueError as exc:
            QMessageBox.warning(
                self,
                "Sale Failed",
                str(exc),
            )

        except sqlite3.Error as exc:
            QMessageBox.critical(
                self,
                "Database Error",
                (
                    "The sale could not be "
                    f"completed.\n\n{exc}"
                ),
            )

    # ================================================================
    # RESTOCK
    # ================================================================

    def _handle_restock(
        self,
        ingredient: str,
        amount: float,
    ) -> None:
        """
        Handle stock received from an ingredient-row '+' button.

        DatabaseManager.restock_item() is the only operation here
        that changes persistent stock.
        """
        try:
            self.db.restock_item(
                ingredient,
                amount,
            )

            # Refresh Dashboard and Analytics immediately.
            # Do NOT trigger the full purchase-plan popup.
            self._refresh_operational_views()

            inventory_item = next(
                (
                    item
                    for item
                    in self.db.get_inventory()
                    if item["ingredient"]
                    == ingredient
                ),
                None,
            )

            unit = (
                str(
                    inventory_item["unit"]
                )
                if inventory_item
                else ""
            )

            display_name = (
                self._display_ingredient_name(
                    ingredient
                )
            )

            amount_text = (
                self._format_quantity(
                    amount,
                    unit,
                )
            )

            if unit:
                message = (
                    f"Restocked {display_name} "
                    f"by {amount_text} {unit}."
                )
            else:
                message = (
                    f"Restocked {display_name} "
                    f"by {amount_text}."
                )

            self.statusBar().showMessage(
                message,
                5000,
            )

        except ValueError as exc:
            QMessageBox.warning(
                self,
                "Restock Failed",
                str(exc),
            )

        except sqlite3.Error as exc:
            QMessageBox.critical(
                self,
                "Database Error",
                (
                    "The inventory could not "
                    f"be restocked.\n\n{exc}"
                ),
            )

    # ================================================================
    # EQUIPMENT SERVICE
    # ================================================================

    def _handle_service(
        self,
        equip_id: str,
        service_date: str,
    ) -> None:
        try:
            self.db.log_equipment_service(
                equip_id,
                service_date,
            )

            # Only Dashboard needs equipment refresh.
            # No purchase-plan popup.
            self.dashboard_view.refresh_dashboard(
                self.current_weekday,
                self.current_crowd,
            )

            equipment_name = (
                equip_id.replace(
                    "_",
                    " ",
                ).title()
            )

            for item in self.db.get_equipment():
                if (
                    str(item["id"])
                    == equip_id
                ):
                    equipment_name = str(
                        item["name"]
                    )
                    break

            self.statusBar().showMessage(
                (
                    f"{equipment_name} marked "
                    f"serviced on {service_date}."
                ),
                5000,
            )

        except ValueError as exc:
            QMessageBox.warning(
                self,
                "Service Update Failed",
                str(exc),
            )

        except sqlite3.Error as exc:
            QMessageBox.critical(
                self,
                "Database Error",
                (
                    "The equipment service record "
                    "could not be updated.\n\n"
                    f"{exc}"
                ),
            )

    # ================================================================
    # VOID SALE
    # ================================================================

    def _handle_void_sale(
        self,
        sale_id: int,
    ) -> None:
        confirmation = QMessageBox.question(
            self,
            "Void Sale",
            (
                f"Void sale #{sale_id}?\n\n"
                "The transaction will remain in "
                "sales history and its ingredient "
                "quantities will be restored."
            ),
            QMessageBox.Yes
            | QMessageBox.No,
            QMessageBox.No,
        )

        if (
            confirmation
            != QMessageBox.Yes
        ):
            return

        try:
            self.db.void_sale(
                sale_id
            )

            # Refresh only. No purchase-plan popup.
            self._refresh_operational_views()

            self.statusBar().showMessage(
                (
                    f"Sale #{sale_id} voided "
                    "and inventory restored."
                ),
                5000,
            )

        except ValueError as exc:
            QMessageBox.warning(
                self,
                "Void Failed",
                str(exc),
            )

        except sqlite3.Error as exc:
            QMessageBox.critical(
                self,
                "Database Error",
                (
                    "The sale could not be "
                    f"voided.\n\n{exc}"
                ),
            )

    # ================================================================
    # SHARED REFRESH
    # ================================================================

    def _refresh_operational_views(
        self,
    ) -> None:
        """
        Refresh operational data only.

        IMPORTANT:
        This method NEVER opens Today's Purchase Plan.

        Therefore it is safe to call after:
        - sales
        - restocks
        - voids
        - condition changes
        """
        self.dashboard_view.refresh_dashboard(
            self.current_weekday,
            self.current_crowd,
        )

        self.analytics_view.refresh_charts(
            self.current_weekday,
            self.current_crowd,
        )

    # ================================================================
    # RUSH TIMER
    # ================================================================

    def _configure_rush_timer(
        self,
    ) -> None:
        self.rush_timer = QTimer(self)

        self.rush_timer.setInterval(
            60_000
        )

        self.rush_timer.timeout.connect(
            self._check_rush_alerts
        )

        self.rush_timer.start()

        self._check_rush_alerts()

    def _check_rush_alerts(
        self,
    ) -> None:
        now = datetime.now()

        today_iso = (
            now.date().isoformat()
        )

        # Discard old-day keys if UnityBucks stays open overnight.
        self._shown_alerts = {
            key
            for key in self._shown_alerts
            if key[0] == today_iso
        }

        try:
            alerts = (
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
        ) as exc:
            LOGGER.warning(
                "Rush forecast check failed: %s",
                exc,
            )
            return

        new_messages: list[str] = []

        for alert in alerts:
            alert_key = str(
                alert.get(
                    "key",
                    "",
                )
            )

            if not alert_key:
                continue

            dedupe_key = (
                today_iso,
                alert_key,
            )

            if (
                dedupe_key
                in self._shown_alerts
            ):
                continue

            self._shown_alerts.add(
                dedupe_key
            )

            message = str(
                alert.get(
                    "message",
                    "",
                )
            )

            if message:
                new_messages.append(
                    message
                )

        if not new_messages:
            return

        self.dashboard_view.show_peak_alert(
            "\n".join(new_messages)
        )

        if len(new_messages) == 1:
            status_message = (
                new_messages[0]
            )

        else:
            status_message = (
                f"{len(new_messages)} new "
                "rush alerts — see Home Dashboard."
            )

        self.statusBar().showMessage(
            status_message,
            10_000,
        )

    # ================================================================
    # EVENT LABEL
    # ================================================================

    def _update_event_label(
        self,
    ) -> None:
        if self.current_event_name:
            self.event_label.setText(
                f"Event: "
                f"{self.current_event_name}"
            )
            self.event_label.show()

        else:
            self.event_label.clear()
            self.event_label.hide()

    # ================================================================
    # HELPERS
    # ================================================================

    @staticmethod
    def _display_ingredient_name(
        ingredient: str,
    ) -> str:
        return (
            ingredient.replace(
                "_",
                " ",
            )
            .strip()
            .title()
        )

    @staticmethod
    def _format_quantity(
        amount: float,
        unit: str,
    ) -> str:
        if unit == "piece":
            return str(
                int(round(amount))
            )

        return (
            f"{float(amount):.2f}"
            .rstrip("0")
            .rstrip(".")
        )


# ====================================================================
# STYLESHEET
# ====================================================================

def load_stylesheet(
    app: QApplication,
) -> None:
    """
    Load styles.qss safely.

    A missing or unreadable stylesheet must never prevent UnityBucks
    from starting.
    """
    stylesheet_path = Path(
        asset_path("styles.qss")
    )

    if not stylesheet_path.is_file():
        LOGGER.warning(
            "Stylesheet not found: %s",
            stylesheet_path,
        )
        return

    try:
        stylesheet = (
            stylesheet_path.read_text(
                encoding="utf-8"
            )
        )

        app.setStyleSheet(
            stylesheet
        )

    except (
        OSError,
        UnicodeError,
    ) as exc:
        LOGGER.warning(
            "Could not load stylesheet %s: %s",
            stylesheet_path,
            exc,
        )


# ====================================================================
# APPLICATION ENTRY POINT
# ====================================================================

def main() -> int:
    app = QApplication(sys.argv)

    app.setApplicationName(
        "UnityBucks"
    )

    app.setOrganizationName(
        "UnityBucks"
    )

    load_stylesheet(app)

    try:
        window = MainWindow()

    except sqlite3.Error as exc:
        LOGGER.exception(
            "Database initialization failed."
        )

        QMessageBox.critical(
            None,
            "UnityBucks Startup Error",
            (
                "UnityBucks could not initialize "
                "its database.\n\n"
                f"{exc}"
            ),
        )

        return 1

    except Exception as exc:
        LOGGER.exception(
            "Unexpected startup failure."
        )

        QMessageBox.critical(
            None,
            "UnityBucks Startup Error",
            (
                "UnityBucks could not start.\n\n"
                f"{exc}"
            ),
        )

        return 1

    window.show()

    # IMPORTANT:
    # Show Today's Purchase Plan only after the main window has become
    # visible and the Qt event loop has had a chance to process it.
    #
    # This is the INITIAL Home Dashboard opening.
    # Later navigation Analytics/About -> Home is handled separately
    # by MainWindow._switch_page().
    QTimer.singleShot(
        150,
        window.show_initial_purchase_plan,
    )

    return app.exec()


if __name__ == "__main__":
    sys.exit(main())