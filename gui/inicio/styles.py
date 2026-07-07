from PySide6.QtCore import Qt
from PySide6.QtGui import QColor


FONT_FAMILY = "Montserrat"

COLOR_PRIMARY = "#243F82"
COLOR_MUTED = "#63729B"
COLOR_BORDER = "#AAB7D5"
COLOR_BORDER_DARK = "#8798C0"
COLOR_CARD_BG = "#FFFFFF"
COLOR_BODY_BG = "#FFFFFF"
COLOR_ICON_BG = "#F0F4FB"
COLOR_DROPDOWN_BG = "#F4FAFF"
COLOR_DROPDOWN_BORDER = "#8DBDDD"
COLOR_DROPDOWN_HOVER = "#EAF8FF"
COLOR_SUCCESS = "#1D8F4F"
COLOR_SUCCESS_BORDER = "#63B980"
COLOR_SUCCESS_BG = "#F1FFF6"


def card_stylesheet(scale):
    radius = max(8, round(10 * scale))

    return f"""
        FileSelectionCard {{
            background-color: {COLOR_CARD_BG};
            border-radius: {radius}px;
        }}
    """


def icon_container_stylesheet(scale):
    radius = max(13, round(17 * scale))

    return f"""
        QLabel {{
            background-color: {COLOR_ICON_BG};
            border-radius: {radius}px;
        }}
    """


def number_label_stylesheet(scale):
    radius = max(8, round(11 * scale))
    font_size = max(10, round(12 * scale))

    return f"""
        QLabel {{
            background-color: {COLOR_PRIMARY};
            color: #FFFFFF;
            border-radius: {radius}px;
            font-size: {font_size}px;
            font-weight: 700;
            font-family: '{FONT_FAMILY}', 'Segoe UI', Arial;
        }}
    """


def title_label_stylesheet(scale):
    font_size = max(11, round(13 * scale))

    return f"""
        QLabel {{
            color: {COLOR_PRIMARY};
            font-size: {font_size}px;
            font-weight: 800;
            font-family: '{FONT_FAMILY}', 'Segoe UI', Arial;
        }}
    """


def subtitle_label_stylesheet(scale):
    font_size = max(9, round(10 * scale))

    return f"""
        QLabel {{
            color: {COLOR_MUTED};
            font-size: {font_size}px;
            font-weight: 400;
            font-family: '{FONT_FAMILY}', 'Segoe UI', Arial;
        }}
    """


def path_dot_stylesheet(scale):
    font_size = max(10, round(13 * scale))

    return f"""
        QLabel {{
            color: {COLOR_PRIMARY};
            font-size: {font_size}px;
            font-weight: 900;
            font-family: '{FONT_FAMILY}', 'Segoe UI', Arial;
        }}
    """


def path_label_stylesheet(scale):
    font_size = max(9, round(10 * scale))

    return f"""
        QLabel {{
            color: {COLOR_PRIMARY};
            font-size: {font_size}px;
            font-weight: 600;
            font-family: '{FONT_FAMILY}', 'Segoe UI', Arial;
        }}
    """


def action_button_stylesheet(scale):
    font_size = max(10, round(11 * scale))
    radius = max(7, round(8 * scale))

    return f"""
        QPushButton {{
            background-color: #FFFFFF;
            color: #5F719D;
            border: 1px solid {COLOR_BORDER};
            border-radius: {radius}px;
            font-family: '{FONT_FAMILY}', 'Segoe UI', Arial;
            font-size: {font_size}px;
            font-weight: 700;
            padding: 0px;
        }}

        QPushButton:hover {{
            background-color: #F5F7FC;
            border: 1px solid {COLOR_BORDER_DARK};
            color: {COLOR_PRIMARY};
        }}

        QPushButton:pressed {{
            background-color: #E8EDF7;
        }}
    """


def excel_combo_stylesheet(scale):
    font_size = max(9, round(10 * scale))
    radius = max(6, round(8 * scale))
    padding_left = max(8, round(10 * scale))
    drop_width = max(26, round(30 * scale))

    return f"""
        QComboBox {{
            background-color: {COLOR_DROPDOWN_BG};
            color: {COLOR_PRIMARY};
            border: 1px solid {COLOR_DROPDOWN_BORDER};
            border-radius: {radius}px;
            padding-left: {padding_left}px;
            padding-right: {drop_width}px;
            font-family: '{FONT_FAMILY}', 'Segoe UI', Arial;
            font-size: {font_size}px;
            font-weight: 600;
        }}

        QComboBox:hover {{
            background-color: {COLOR_DROPDOWN_HOVER};
            border: 1px solid #6DAFD5;
        }}

        QComboBox::drop-down {{
            border: none;
            width: {drop_width}px;
            subcontrol-origin: padding;
            subcontrol-position: top right;
        }}

        QComboBox::down-arrow {{
            image: none;
            width: 0px;
            height: 0px;
        }}

        QComboBox QAbstractItemView {{
            background-color: #FFFFFF;
            color: {COLOR_PRIMARY};
            selection-background-color: {COLOR_DROPDOWN_HOVER};
            selection-color: {COLOR_PRIMARY};
            border: 1px solid #A9C6DC;
            outline: none;
            padding: 6px;
            font-family: '{FONT_FAMILY}', 'Segoe UI', Arial;
            font-size: {font_size}px;
        }}
    """


def footer_button_stylesheet(scale, primary):
    radius = max(8, round(10 * scale))
    font_size = max(10, round(12 * scale))

    if primary:
        return f"""
            QPushButton {{
                background-color: {COLOR_BORDER_DARK};
                color: #FFFFFF;
                border: none;
                border-radius: {radius}px;
                font-family: '{FONT_FAMILY}', 'Segoe UI', Arial;
                font-size: {font_size}px;
                font-weight: 800;
                padding: 0px;
            }}

            QPushButton:hover {{
                background-color: #7488B4;
            }}

            QPushButton:pressed {{
                background-color: #6379AA;
            }}
        """

    return f"""
        QPushButton {{
            background-color: #FFFFFF;
            color: {COLOR_PRIMARY};
            border: 1px solid {COLOR_BORDER_DARK};
            border-radius: {radius}px;
            font-family: '{FONT_FAMILY}', 'Segoe UI', Arial;
            font-size: {font_size}px;
            font-weight: 700;
            padding: 0px;
        }}

        QPushButton:hover {{
            background-color: #F3F6FD;
        }}

        QPushButton:pressed {{
            background-color: #E8EDF7;
        }}
    """