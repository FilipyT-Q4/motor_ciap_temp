from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtSvgWidgets import QSvgWidget
from PySide6.QtWidgets import (
    QDialog,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout
)


ASSETS = Path(__file__).parent.parent / "assets" / "icons"


class CustomDialog(QDialog):

    def __init__(
        self,
        title,
        message,
        dialog_type="success",
        confirm=False,
        parent=None
    ):
        super().__init__(parent)

        self.setWindowFlags(Qt.FramelessWindowHint | Qt.Dialog)
        self.setModal(True)
        self.setFixedSize(360, 260)

        self.setStyleSheet("""
            QDialog{
                background:white;
                border:2px solid #008DEB;
                border-radius:10px;
            }

            QLabel#title{
                color:#30498D;
                font-size:20px;
                font-weight:bold;
            }

            QLabel#message{
                color:#5A6D9E;
                font-size:13px;
            }

            QPushButton{
                background:#4A5F9D;
                color:white;
                border:none;
                border-radius:8px;
                min-width:95px;
                min-height:34px;
                font-weight:bold;
            }

            QPushButton:hover{
                background:#6175B3;
            }

            QPushButton#cancel{
                background:white;
                color:#4A5F9D;
                border:1px solid #AAB6D9;
            }

            QPushButton#cancel:hover{
                background:#F3F5FB;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(8)
        layout.setAlignment(Qt.AlignCenter)

        # --------------------------
        # Ícone
        # --------------------------

        icon = QSvgWidget(str(self._icon_path(dialog_type)))
        icon.setFixedSize(70, 70)

        # --------------------------
        # Título
        # --------------------------

        lbl_title = QLabel(title)
        lbl_title.setObjectName("title")
        lbl_title.setAlignment(Qt.AlignCenter)

        # --------------------------
        # Mensagem
        # --------------------------

        lbl_message = QLabel(message)
        lbl_message.setObjectName("message")
        lbl_message.setWordWrap(True)
        lbl_message.setAlignment(Qt.AlignCenter)

        layout.addWidget(icon, alignment=Qt.AlignCenter)
        layout.addWidget(lbl_title)
        layout.addWidget(lbl_message)
        layout.addStretch()

        botoes = QHBoxLayout()

        if confirm:

            btn_cancelar = QPushButton("Cancelar")
            btn_cancelar.setObjectName("cancel")
            btn_cancelar.clicked.connect(self.reject)

            btn_ok = QPushButton("OK")
            btn_ok.clicked.connect(self.accept)

            botoes.addWidget(btn_cancelar)
            botoes.addStretch()
            botoes.addWidget(btn_ok)

        else:

            btn_ok = QPushButton("OK")
            btn_ok.clicked.connect(self.accept)

            botoes.addStretch()
            botoes.addWidget(btn_ok)
            botoes.addStretch()

        layout.addLayout(botoes)

    def _icon_path(self, dialog_type):

        icons = {
            "success": ASSETS / "sucesso-icone.svg",
            "error": ASSETS / "erro-icone.svg",
            "question": ASSETS / "reprocessar-icone.svg",
        }

        return icons.get(dialog_type, ASSETS / "info.svg")