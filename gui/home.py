import ttkbootstrap as tb
import tkinter as tk
from PIL import Image, ImageTk, ImageOps
from pathlib import Path

ASSETS = Path(__file__).parent.parent / "assets"

class HomeFrame(tb.Frame):

    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller

        self.canvas = tk.Canvas(self, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        self.bg_original = Image.open(ASSETS / "home.png")

        self.bg_photo = None
        self.bg_image_id = None

        self.bind("<Configure>", self._resize_background)

        # Botão iniciar (criado depois do resize)
        self.btn_iniciar = tb.Button(
            self,
            text="Iniciar",
            bootstyle="success",
            command=lambda: controller.show_frame("InicioFrame")
        )

    def _resize_background(self, event):
        largura = event.width
        altura = event.height

        imagem_redimensionada = ImageOps.fit(
            self.bg_original,
            (largura, altura),
            Image.LANCZOS
        )

        self.bg_photo = ImageTk.PhotoImage(imagem_redimensionada)

        if self.bg_image_id is None:
            self.bg_image_id = self.canvas.create_image(
                0, 0,
                image=self.bg_photo,
                anchor="nw"
            )
            self.canvas.create_window(120, 420, window=self.btn_iniciar)
        else:
            self.canvas.itemconfig(self.bg_image_id, image=self.bg_photo)