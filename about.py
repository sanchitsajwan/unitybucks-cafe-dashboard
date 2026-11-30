from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtPdf import QPdfDocument
from PySide6.QtPdfWidgets import QPdfView
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from data import (
    ABOUT_PDF_PATH,
    LOGO_PATH,
    asset_path,
)


class AboutView(QWidget):
    """
    UnityBucks About page.

    Left:
        Fixed UnityBucks identity, concept and founders.

    Right:
        Embedded vertically scrollable About Us PDF.

    The PDF is resolved through asset_path(), so the same code works
    during development and after PyInstaller packaging.
    """

    def __init__(self, parent=None) -> None:
        super().__init__(parent)

        # These must remain alive while QPdfView is using them.
        self.pdf_document: QPdfDocument | None = None
        self.pdf_view: QPdfView | None = None

        self._build_ui()

    # ================================================================
    # MAIN PAGE
    # ================================================================

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(10)

        page_title = QLabel("About Café")
        page_title.setObjectName("PageTitle")

        page_subtitle = QLabel(
            "The story, people and idea behind UnityBucks"
        )
        page_subtitle.setObjectName("MutedLabel")

        root.addWidget(page_title)
        root.addWidget(page_subtitle)

        body = QHBoxLayout()
        body.setSpacing(14)

        identity_panel = self._build_identity_panel()
        pdf_panel = self._build_pdf_panel()

        # Fixed information panel on left, large PDF area on right.
        body.addWidget(identity_panel, 30)
        body.addWidget(pdf_panel, 70)

        root.addLayout(body, 1)

    # ================================================================
    # LEFT — FIXED IDENTITY PANEL
    # ================================================================

    def _build_identity_panel(self) -> QFrame:
        panel = QFrame()
        panel.setObjectName("AboutIdentityPanel")

        panel.setMinimumWidth(260)
        panel.setMaximumWidth(360)

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(22, 18, 22, 18)
        layout.setSpacing(9)

        # ------------------------------------------------------------
        # LOGO
        # ------------------------------------------------------------

        logo_label = QLabel()
        logo_label.setObjectName("AboutLogo")
        logo_label.setAlignment(Qt.AlignCenter)
        logo_label.setFixedHeight(115)

        logo = QPixmap(
            asset_path(LOGO_PATH)
        )

        if not logo.isNull():
            logo_label.setPixmap(
                logo.scaled(
                    105,
                    105,
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation,
                )
            )
        else:
            logo_label.setText("UNITYBUCKS")

        layout.addWidget(logo_label)

        # ------------------------------------------------------------
        # BRAND
        # ------------------------------------------------------------

        brand = QLabel("UNITYBUCKS")
        brand.setObjectName("AboutBrandTitle")
        brand.setAlignment(Qt.AlignCenter)

        tagline = QLabel(
            "One Café. Many Cultures. One India."
        )
        tagline.setObjectName("AboutTagline")
        tagline.setAlignment(Qt.AlignCenter)
        tagline.setWordWrap(True)

        layout.addWidget(brand)
        layout.addWidget(tagline)

        # ------------------------------------------------------------
        # INTRO
        # ------------------------------------------------------------

        intro = QLabel(
            "UnityBucks is a cultural café operations concept "
            "that brings regional Indian beverages, food and "
            "distinctive serving traditions into one modern café "
            "experience.\n\n"
            "The idea combines cultural storytelling with practical "
            "café operations such as demand forecasting, inventory "
            "planning, sales tracking and equipment monitoring."
        )

        intro.setObjectName("AboutIntro")
        intro.setWordWrap(True)
        intro.setAlignment(
            Qt.AlignLeft | Qt.AlignTop
        )

        layout.addWidget(intro)

        layout.addWidget(
            self._divider()
        )

        # ------------------------------------------------------------
        # FOUNDERS
        # ------------------------------------------------------------

        founders_heading = QLabel(
            "CO-FOUNDERS"
        )
        founders_heading.setObjectName(
            "AboutSmallHeading"
        )

        layout.addWidget(founders_heading)

        layout.addWidget(
            self._founder_card("Sanchit")
        )
        layout.addWidget(
            self._founder_card("Vinayak")
        )
        layout.addWidget(
            self._founder_card("Manav")
        )

        layout.addWidget(
            self._divider()
        )

        # ------------------------------------------------------------
        # INSPIRATION
        # ------------------------------------------------------------

        inspiration_heading = QLabel(
            "THE INSPIRATION"
        )
        inspiration_heading.setObjectName(
            "AboutSmallHeading"
        )

        inspiration = QLabel(
            "Inspired by the Statue of Unity's idea of unity in "
            "diversity, UnityBucks brings distinct regional identities "
            "into one café while allowing each drink, dish and serving "
            "style to retain its own character."
        )

        inspiration.setObjectName(
            "AboutIntro"
        )
        inspiration.setWordWrap(True)

        layout.addWidget(
            inspiration_heading
        )
        layout.addWidget(
            inspiration
        )

        layout.addStretch(1)

        # ------------------------------------------------------------
        # HOURS
        # ------------------------------------------------------------

        hours_card = QFrame()
        hours_card.setObjectName(
            "AboutHoursCard"
        )

        hours_layout = QVBoxLayout(
            hours_card
        )
        hours_layout.setContentsMargins(
            12,
            8,
            12,
            8,
        )
        hours_layout.setSpacing(2)

        hours_heading = QLabel(
            "CAFÉ OPERATING HOURS"
        )
        hours_heading.setObjectName(
            "AboutSmallHeading"
        )
        hours_heading.setAlignment(
            Qt.AlignCenter
        )

        hours = QLabel(
            "08:00 — 22:00"
        )
        hours.setObjectName(
            "AboutHours"
        )
        hours.setAlignment(
            Qt.AlignCenter
        )

        hours_layout.addWidget(
            hours_heading
        )
        hours_layout.addWidget(
            hours
        )

        layout.addWidget(
            hours_card
        )

        return panel

    # ================================================================
    # FOUNDER CARD
    # ================================================================

    @staticmethod
    def _founder_card(
        name: str,
    ) -> QFrame:
        card = QFrame()
        card.setObjectName("FounderCard")

        layout = QHBoxLayout(card)
        layout.setContentsMargins(
            11,
            7,
            11,
            7,
        )
        layout.setSpacing(8)

        initial = QLabel(
            name[0].upper()
        )
        initial.setAlignment(
            Qt.AlignCenter
        )
        initial.setFixedSize(
            28,
            28,
        )

        # Small local style only for the founder initial medallion.
        initial.setStyleSheet(
            """
            QLabel {
                background-color: #8D2A10;
                color: #F5D487;
                border: 1px solid #D6A23D;
                border-radius: 14px;
                font-weight: 700;
            }
            """
        )

        text_layout = QVBoxLayout()
        text_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )
        text_layout.setSpacing(0)

        name_label = QLabel(name)
        name_label.setObjectName(
            "FounderName"
        )

        role_label = QLabel(
            "Co-Founder"
        )
        role_label.setObjectName(
            "FounderRole"
        )

        text_layout.addWidget(
            name_label
        )
        text_layout.addWidget(
            role_label
        )

        layout.addWidget(initial)
        layout.addLayout(
            text_layout,
            1,
        )

        return card

    # ================================================================
    # DIVIDER
    # ================================================================

    @staticmethod
    def _divider() -> QFrame:
        divider = QFrame()
        divider.setObjectName(
            "AboutDivider"
        )
        divider.setFrameShape(
            QFrame.HLine
        )

        return divider

    # ================================================================
    # RIGHT — PDF PANEL
    # ================================================================

    def _build_pdf_panel(
        self,
    ) -> QFrame:
        panel = QFrame()
        panel.setObjectName(
            "AboutPdfPanel"
        )

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(
            14,
            12,
            14,
            14,
        )
        layout.setSpacing(8)

        # ------------------------------------------------------------
        # HEADER
        # ------------------------------------------------------------

        header = QHBoxLayout()

        title_box = QVBoxLayout()
        title_box.setContentsMargins(
            0,
            0,
            0,
            0,
        )
        title_box.setSpacing(1)

        title = QLabel(
            "About UnityBucks"
        )
        title.setObjectName(
            "AboutPdfTitle"
        )

        subtitle = QLabel(
            "Scroll through our story, concept and project documentation"
        )
        subtitle.setObjectName(
            "AboutPdfSubtitle"
        )

        title_box.addWidget(title)
        title_box.addWidget(subtitle)

        header.addLayout(
            title_box,
            1,
        )

        layout.addLayout(header)

        # ------------------------------------------------------------
        # PDF FILE
        # ------------------------------------------------------------

        pdf_path = Path(
            asset_path(
                ABOUT_PDF_PATH
            )
        )

        if not pdf_path.is_file():
            layout.addWidget(
                self._build_pdf_fallback(
                    "About Us PDF not found.",
                    (
                        "Place the document at:\n"
                        f"{ABOUT_PDF_PATH}"
                    ),
                ),
                1,
            )

            return panel

        # ------------------------------------------------------------
        # PDF DOCUMENT
        # ------------------------------------------------------------

        try:
            self.pdf_document = QPdfDocument(
                self
            )

            load_error = (
                self.pdf_document.load(
                    str(pdf_path)
                )
            )

            # FIX:
            # QPdfDocument.load() returns a QPdfDocument.Error enum.
            # Do NOT attempt int(load_error).
            if (
                load_error
                != QPdfDocument.Error.None_
            ):
                error_text = str(
                    load_error
                )

                self.pdf_document = None

                layout.addWidget(
                    self._build_pdf_fallback(
                        "Unable to open About Us PDF.",
                        (
                            "Qt found the PDF but could not "
                            "load it.\n\n"
                            f"PDF error: {error_text}"
                        ),
                    ),
                    1,
                )

                return panel

            # --------------------------------------------------------
            # PDF VIEW
            # --------------------------------------------------------

            self.pdf_view = QPdfView(
                panel
            )

            self.pdf_view.setDocument(
                self.pdf_document
            )

            # Show all PDF pages vertically.
            self.pdf_view.setPageMode(
                QPdfView.PageMode.MultiPage
            )

            # Fit document to the width of the right-hand area.
            self.pdf_view.setZoomMode(
                QPdfView.ZoomMode.FitToWidth
            )

            # Small visual separation between PDF pages.
            self.pdf_view.setPageSpacing(
                10
            )

            layout.addWidget(
                self.pdf_view,
                1,
            )

        except Exception as exc:
            self.pdf_document = None
            self.pdf_view = None

            layout.addWidget(
                self._build_pdf_fallback(
                    "PDF viewer unavailable.",
                    (
                        "UnityBucks could not initialize "
                        "the embedded PDF viewer.\n\n"
                        f"{exc}"
                    ),
                ),
                1,
            )

        return panel

    # ================================================================
    # PDF FALLBACK
    # ================================================================

    @staticmethod
    def _build_pdf_fallback(
        title_text: str,
        detail_text: str,
    ) -> QFrame:
        frame = QFrame()
        frame.setObjectName(
            "PdfFallback"
        )

        layout = QVBoxLayout(
            frame
        )
        layout.setContentsMargins(
            24,
            24,
            24,
            24,
        )
        layout.setSpacing(10)

        layout.addStretch(1)

        title = QLabel(
            title_text
        )
        title.setObjectName(
            "PdfFallbackTitle"
        )
        title.setAlignment(
            Qt.AlignCenter
        )

        details = QLabel(
            detail_text
        )
        details.setObjectName(
            "PdfFallbackText"
        )
        details.setAlignment(
            Qt.AlignCenter
        )
        details.setWordWrap(True)

        layout.addWidget(title)
        layout.addWidget(details)

        layout.addStretch(1)

        return frame