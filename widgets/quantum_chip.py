from __future__ import annotations

from enum import Enum

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel

from src.config.styles import COLOR_DANFE, COLOR_ERRO, COLOR_SUCESSO, QUANTUM_BLUE


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    color = str(hex_color or "").strip().lstrip("#")
    if len(color) != 6:
        return (47, 69, 127)
    return tuple(int(color[i : i + 2], 16) for i in (0, 2, 4))


class QuantumChipColor(Enum):
    BLUE = QUANTUM_BLUE
    RED = COLOR_ERRO
    YELLOW = COLOR_DANFE
    GREEN = COLOR_SUCESSO


class QuantumChip(QLabel):
    def __init__(
        self,
        text: str,
        *,
        color: QuantumChipColor | str = QuantumChipColor.BLUE,
        font_size: int = 12,
        background_opacity: float = 0.18,
        parent=None,
    ):
        super().__init__(str(text or ""), parent)
        raw_color = color.value if isinstance(color, QuantumChipColor) else str(color or QuantumChipColor.BLUE.value)
        r, g, b = _hex_to_rgb(raw_color)
        opacity = max(0.0, min(1.0, float(background_opacity)))

        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet(
            f"""
            QLabel {{
                color: {raw_color};
                background-color: rgba({r}, {g}, {b}, {opacity});
                border: none;
                border-radius: 10px;
                padding: 4px 10px;
                font-family: 'Montserrat', 'Segoe UI', Arial;
                font-size: {font_size}px;
                font-weight: 700;
            }}
            """
        )


__all__ = ["QuantumChip", "QuantumChipColor"]
