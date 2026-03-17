import ttkbootstrap as tb
from ttkbootstrap.constants import *

class MotorCIAP(tb.Window):

    def __init__(self):
        super().__init__(themename="flatly")

        self.title("Motor CIAP")
        self.geometry("800x600")

        container = tb.Frame(self)
        container.pack(fill="both", expand=True)

        self.frames = {}

        from gui.home import HomeFrame
        from gui.inicio import InicioFrame
        from gui.execucao import ExecucaoFrame

        for F in (HomeFrame, InicioFrame, ExecucaoFrame):
            frame = F(container, self)
            self.frames[F.__name__] = frame
            frame.place(relwidth=1, relheight=1)

        self.show_frame("HomeFrame")

    def show_frame(self, frame_name):
        frame = self.frames[frame_name]
        frame.tkraise()


if __name__ == "__main__":
    app = MotorCIAP()
    app.mainloop()