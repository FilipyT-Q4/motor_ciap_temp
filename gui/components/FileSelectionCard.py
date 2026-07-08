import os

from typing import cast
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QPixmap, QIcon
from PySide6.QtWidgets import QWidget, QLabel, QPushButton, QComboBox, QAbstractButton

from globals import ASSETS

from gui.inicio.styles import (
    card_stylesheet,
    icon_container_stylesheet,
    number_label_stylesheet,
    title_label_stylesheet,
    subtitle_label_stylesheet,
    path_dot_stylesheet,
    path_label_stylesheet,
    action_button_stylesheet,
    excel_combo_stylesheet,
)


try:
    from widgets.quantum_button import QuantumButton
except Exception:
    QuantumButton = None


class FileSelectionCard(QWidget):
    ICONS_DIR = ASSETS / "icons"

    ICON_FALLBACKS = {
        "folder": [
            "pasta.svg",
            "procurar-pasta.svg",
        ],
        "sped": [
            "txt.svg",
            "procurar-arquivo.svg",
        ],
        "excel": [
            "excel.svg",
            "procurar-arquivo.svg",
        ],
        "success": [
            "sucesso.svg",
        ],
        "error": [
            "erro.svg",
        ],
        "reprocess": [
            "reprocessar.svg",
        ],
        "file": [
            "arquivo.svg",
        ],
    }

    def __init__(
        self,
        parent,
        index,
        title,
        subtitle,
        button_text,
        callback,
        icon_name="folder",
        show_header_selector=False,
    ):
        super().__init__(parent)

        self.index = index
        self.title_text = title
        self.subtitle_text = subtitle
        self.icon_name = icon_name
        self.show_header_selector = show_header_selector
        self.selected_path = ""
        self.icon_pixmap = QPixmap()

        self.header_combo_callback = None

        self.icon_container = QLabel(self)
        self.icon_container.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.icon_label = QLabel(self.icon_container)
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.number_label = QLabel(str(index), self)
        self.number_label.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.title_label = QLabel(title, self)
        self.subtitle_label = QLabel(subtitle, self)

        self.action_button = self._create_action_button(button_text)
        self.action_button.clicked.connect(callback)

        self.path_dot = QLabel("◉", self)
        self.path_dot.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.path_dot.setVisible(False)

        self.path_label = QLabel("", self)
        self.path_label.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        self.path_label.setToolTip("")
        self.path_label.setVisible(False)

        self.header_combo = QComboBox(self)
        self.header_combo.setVisible(False)
        self.header_combo.setMaxVisibleItems(10)

        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)

        self.action_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.action_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)

        self._load_icon()

    def _create_action_button(self, text: str) -> QAbstractButton:
        if QuantumButton is not None:
            for factory_name in ("infoSecondary", "secondary", "primary"):
                factory = getattr(QuantumButton, factory_name, None)

                if callable(factory):
                    try:
                        button = cast(
                            QAbstractButton,
                            factory(
                                text,
                                self,
                                padding="0px",
                                font_size=11,
                                disable_min_size=True,
                            ),
                        )
                    except TypeError:
                        try:
                            button = cast(QAbstractButton, factory(text, self))
                        except TypeError:
                            continue

                    return button

        return QPushButton(text, self)

    def _load_icon(self):
        possible_names = []

        if self.icon_name:
            possible_names.append(self.icon_name)

            if not self.icon_name.endswith((".svg", ".png", ".jpg", ".jpeg")):
                possible_names.append(f"{self.icon_name}.svg")
                possible_names.append(f"{self.icon_name}.png")

            possible_names.extend(self.ICON_FALLBACKS.get(self.icon_name, []))

        if self.show_header_selector:
            possible_names.extend(self.ICON_FALLBACKS["excel"])
        else:
            possible_names.extend(self.ICON_FALLBACKS["folder"])

        for name in possible_names:
            path = self.ICONS_DIR / name

            if path.exists():
                icon = QIcon(str(path))
                pixmap = icon.pixmap(QSize(64, 64))

                if not pixmap.isNull():
                    self.icon_pixmap = pixmap
                    self.icon_label.setPixmap(pixmap)
                    return

        self.icon_pixmap = QPixmap()
        self.icon_label.setText("")

    def set_icon_name(self, icon_name):
        self.icon_name = icon_name
        self._load_icon()
        self.position_children()

    def set_selected_file(self, path):
        self.selected_path = path or ""

        has_path = bool(path)

        self.path_dot.setVisible(has_path)
        self.path_label.setVisible(has_path)

        if not has_path:
            self.path_label.setText("")
            self.path_label.setToolTip("")
            self.action_button.setText("Selecionar")
            return

        self.path_label.setText(self._short_path(path))
        self.path_label.setToolTip(path)
        self.action_button.setText("Alterar")

        self.position_children()

    def set_excel_preview(self, df):
        self.header_combo.clear()

        if df is None or df.empty:
            self.header_combo.setVisible(False)
            return

        rows = df.head(10)

        for idx, (_, row) in enumerate(rows.iterrows(), start=1):
            values = []

            for value in row.tolist()[:5]:
                text = self._format_excel_preview_value(value)

                if len(text) > 16:
                    text = text[:15] + "…"

                values.append(text)

            preview = "  |  ".join(values)

            self.header_combo.addItem(
                f"Linha {idx}    {preview}",
                idx,
            )

        self.header_combo.setVisible(True)
        self.position_children()

    def _format_excel_preview_value(self, value):
        if value is None:
            return "—"

        try:
            if value != value:
                return "—"
        except Exception:
            pass

        text = str(value).replace("\n", " ").strip()

        if not text:
            return "—"

        lowered = text.lower()

        if lowered in ("nan", "none", "null", "nat"):
            return "—"

        if text.endswith(".0"):
            numeric_part = text[:-2]

            if numeric_part.replace("-", "", 1).isdigit():
                return numeric_part

        return text

    def selected_header_row(self):
        if not self.header_combo.isVisible():
            return None

        return self.header_combo.currentData()

    def resizeEvent(self, event):
        self.position_children()
        super().resizeEvent(event)

    def position_children(self):
        w = max(1, self.width())
        h = max(1, self.height())

        scale = min(w / 664, h / 70)

        has_combo = self.header_combo.isVisible()
        is_small_width = w < 720 * scale

        icon_size = round(34 * scale)
        number_size = round(22 * scale)

        button_w = round(122 * scale)
        button_h = round(31 * scale)

        combo_h = round(28 * scale)

        icon_x = round(16 * scale)
        number_x = round(62 * scale)
        text_x = round(112 * scale)

        self.icon_container.setGeometry(
            icon_x,
            round((h - icon_size) / 2),
            icon_size,
            icon_size,
        )

        if not self.icon_pixmap.isNull():
            icon_side = max(20, round(23 * scale))

            self.icon_label.setPixmap(
                self.icon_pixmap.scaled(
                    icon_side,
                    icon_side,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )

        self.icon_label.setGeometry(0, 0, icon_size, icon_size)

        self.number_label.setGeometry(
            number_x,
            round((h - number_size) / 2),
            number_size,
            number_size,
        )

        if is_small_width:
            button_w = round(112 * scale)
            button_h = round(29 * scale)

            button_x = round(w - 128 * scale)
            button_y = round(8 * scale)

            path_dot_x = button_x
            path_dot_w = 0

            path_label_x = button_x
            path_label_y = button_y + button_h + round(2 * scale)
            path_label_w = button_w
            path_label_h = round(16 * scale)

            path_alignment = Qt.AlignmentFlag.AlignCenter | Qt.AlignmentFlag.AlignVCenter
        else:
            button_x = round(w - 315 * scale)
            button_y = round((h - button_h) / 2)

            path_dot_x = round(w - 168 * scale)
            path_dot_w = round(20 * scale)

            path_label_x = round(w - 142 * scale)
            path_label_y = round((h - 24 * scale) / 2)
            path_label_w = round(132 * scale)
            path_label_h = round(24 * scale)

            path_alignment = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter

        title_y = round(8 * scale if has_combo else 12 * scale)
        subtitle_y = round(28 * scale if has_combo else 32 * scale)

        available_text_w = max(
            round(170 * scale),
            button_x - text_x - round(26 * scale),
        )

        self.title_label.setGeometry(
            text_x,
            title_y,
            available_text_w,
            round(22 * scale),
        )

        self.subtitle_label.setGeometry(
            text_x,
            subtitle_y,
            available_text_w,
            round(19 * scale),
        )

        if has_combo:
            combo_w = min(round(455 * scale), available_text_w)

            self.header_combo.setGeometry(
                text_x,
                round(49 * scale),
                combo_w,
                combo_h,
            )

        self.action_button.setGeometry(
            button_x,
            button_y,
            button_w,
            button_h,
        )

        self.path_dot.setGeometry(
            path_dot_x,
            round((h - 20 * scale) / 2),
            path_dot_w,
            round(20 * scale),
        )

        self.path_label.setAlignment(path_alignment)
        self.path_label.setGeometry(
            path_label_x,
            path_label_y,
            path_label_w,
            path_label_h,
        )

        if self.selected_path:
            self.path_label.setText(self._short_path(self.selected_path))

        self.path_dot.setVisible(bool(self.selected_path) and not is_small_width)
        self.path_label.setVisible(bool(self.selected_path))

        self.apply_dynamic_styles(scale)

    def apply_dynamic_styles(self, scale):
        self.setStyleSheet(card_stylesheet(scale))
        self.icon_container.setStyleSheet(icon_container_stylesheet(scale))
        self.number_label.setStyleSheet(number_label_stylesheet(scale))
        self.title_label.setStyleSheet(title_label_stylesheet(scale))
        self.subtitle_label.setStyleSheet(subtitle_label_stylesheet(scale))
        self.path_dot.setStyleSheet(path_dot_stylesheet(scale))
        self.path_label.setStyleSheet(path_label_stylesheet(scale))
        self.action_button.setStyleSheet(action_button_stylesheet(scale))
        self.header_combo.setStyleSheet(excel_combo_stylesheet(scale))

    def _short_path(self, path):
        if not path:
            return ""

        name = os.path.basename(os.path.normpath(path))
        card_w = max(1, self.width())

        if card_w < 520:
            if len(name) > 8:
                return name[:7] + "…"

            return name

        if card_w < 720:
            if len(name) > 13:
                return name[:12] + "…"

            return name

        if len(name) > 30:
            return name[:27] + "..."

        return name