from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QDialog,
)
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWebEngineCore import (
    QWebEnginePage,
    QWebEngineSettings,
)
from PySide6.QtPdf import QPdfDocument
from PySide6.QtPdfWidgets import QPdfView

from data import asset_path


class UnityBucksWebPage(QWebEnginePage):
    """Handle local navigation, PDF documents and external links."""

    def __init__(self, owner):
        super().__init__(owner)
        self.owner = owner

    def acceptNavigationRequest(
        self, url, navigation_type, is_main_frame
    ):
        if is_main_frame:
            if url.isLocalFile():
                if url.toLocalFile().lower().endswith(".pdf"):
                    self.owner.open_project_book()
                    return False

            elif url.scheme() in ("http", "https"):
                QDesktopServices.openUrl(url)
                return False

        return super().acceptNavigationRequest(
            url, navigation_type, is_main_frame
        )

    def createWindow(self, window_type):
        page = ExternalLinkPage(self)
        return page


class ExternalLinkPage(QWebEnginePage):
    """Open external links in the user's default browser."""

    def acceptNavigationRequest(
        self, url, navigation_type, is_main_frame
    ):
        if url.scheme() in ("http", "https"):
            QDesktopServices.openUrl(url)
            self.deleteLater()
            return False

        return super().acceptNavigationRequest(
            url, navigation_type, is_main_frame
        )


class AboutView(QWidget):
    """
    UnityBucks V2 interactive About experience.

    Renders the approved HTML prototype using QtWebEngine,
    preserving its CSS, JavaScript, animations and interactions.
    """

    def __init__(self, parent=None):
        super().__init__(parent)

        self.web_view = None
        self.web_page = None

        self.html_path = Path(
            asset_path("assets/about.html")
        ).resolve()

        self.pdf_path = Path(
            asset_path("assets/about.pdf")
        ).resolve()

        self._build_ui()

    def _build_ui(self):
        self.setObjectName("AboutView")

        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(0, 0, 0, 0)
        self.root.setSpacing(0)

        if not self.html_path.is_file():
            self._show_fallback()
            return

        self.web_view = QWebEngineView(self)
        self.web_view.setObjectName("AboutWebView")

        self.web_page = UnityBucksWebPage(self)
        self.web_view.setPage(self.web_page)

        settings = self.web_view.settings()

        attributes = QWebEngineSettings.WebAttribute

        settings.setAttribute(
            attributes.JavascriptEnabled,
            True,
        )

        settings.setAttribute(
            attributes.LocalContentCanAccessFileUrls,
            True,
        )

        # Required temporarily for the external photographs
        # still referenced by the HTML prototype.
        settings.setAttribute(
            attributes.LocalContentCanAccessRemoteUrls,
            True,
        )

        settings.setAttribute(
            attributes.AutoLoadImages,
            True,
        )

        settings.setAttribute(
            attributes.JavascriptCanOpenWindows,
            True,
        )

        self.web_page.setBackgroundColor(
            Qt.GlobalColor.black
        )

        self.root.addWidget(self.web_view, 1)

        self.web_view.loadFinished.connect(
            self._on_load_finished
        )

        self.web_view.load(
            QUrl.fromLocalFile(str(self.html_path))
        )

    def _on_load_finished(self, success):
        if not success:
            print(
                "UnityBucks: About HTML failed to load:",
                self.html_path,
            )

    def _show_fallback(self):
        self.root.addStretch(1)

        title = QLabel("UNITYBUCKS")
        title.setObjectName("PageTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)

        message = QLabel(
            "One Café. Many Cultures. One India.\n\n"
            "The interactive About page could not be found.\n\n"
            "Required file:\nassets/about.html"
        )

        message.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        message.setWordWrap(True)

        book = QPushButton("Open Project Book")
        book.clicked.connect(self.open_project_book)

        self.root.addWidget(title)
        self.root.addWidget(message)

        self.root.addWidget(
            book,
            0,
            Qt.AlignmentFlag.AlignCenter,
        )

        self.root.addStretch(1)

    def open_project_book(self):
        """Open the original project PDF inside UnityBucks."""

        dialog = QDialog(self)
        dialog.setWindowTitle("UnityBucks — Project Book")
        dialog.resize(950, 750)

        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        if not self.pdf_path.is_file():
            message = QLabel(
                "Project Book not found.\n\n"
                "Expected file: assets/about.pdf"
            )

            message.setAlignment(
                Qt.AlignmentFlag.AlignCenter
            )

            layout.addWidget(message, 1)

        else:
            document = QPdfDocument(dialog)

            error = document.load(str(self.pdf_path))

            if error == QPdfDocument.Error.None_:
                viewer = QPdfView(dialog)

                viewer.setDocument(document)

                viewer.setPageMode(
                    QPdfView.PageMode.MultiPage
                )

                viewer.setZoomMode(
                    QPdfView.ZoomMode.FitToWidth
                )

                viewer.setPageSpacing(12)

                layout.addWidget(viewer, 1)

            else:
                message = QLabel(
                    f"Unable to open Project Book.\n{error}"
                )

                message.setWordWrap(True)

                layout.addWidget(message, 1)

        close_button = QPushButton("Close Project Book")
        close_button.clicked.connect(dialog.accept)

        layout.addWidget(close_button)

        dialog.exec()
