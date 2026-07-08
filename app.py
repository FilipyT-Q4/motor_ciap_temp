import sys

from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QStackedWidget,
)

from globals import BASE_WINDOW_SIZE


class MotorCIAP(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Motor CIAP")
        self.resize(*BASE_WINDOW_SIZE)

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.stack = QStackedWidget()
        layout.addWidget(self.stack)

        self.setCentralWidget(container)

        self.frames = {}

        from gui.home import HomeFrame
        from gui.inicio.inicio import InicioFrame
        # from gui.execucao import ExecucaoFrame

        page_classes = (
            HomeFrame,
            InicioFrame,
            # ExecucaoFrame,
        )

        for PageClass in page_classes:
            frame = PageClass(self.stack, self)
            self.frames[PageClass.__name__] = frame
            self.stack.addWidget(frame)

        self.show_frame("HomeFrame")

    def show_frame(self, frame_name):
        if frame_name not in self.frames:
            print(f"Frame '{frame_name}' has not been loaded yet.")
            return

        frame = self.frames[frame_name]
        self.stack.setCurrentWidget(frame)


if __name__ == "__main__":
    app = QApplication(sys.argv)

    window = MotorCIAP()
    window.show()

    sys.exit(app.exec())