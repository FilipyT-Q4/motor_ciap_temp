import tkinter as tk
from tkinter import PhotoImage
from PIL import Image, ImageTk
import os
from pathlib import Path

IMGS = Path(__file__).parent.parent / "assets"

class HomeApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Motor CIAP")
        self.root.geometry("800x600")
        self.root.resizable(False, False)

        # ===== Fundo com imagem =====
        bg_image = Image.open(IMGS / "home.png")
        self.bg_photo = ImageTk.PhotoImage(bg_image)

        self.canvas = tk.Canvas(self.root, width=800, height=600)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.create_image(0, 0, image=self.bg_photo, anchor="nw")

        # ===== Botãode iniciar =====
        self.btn_iniciar = tk.Button(
        self.root,
        text="Iniciar",
        font=("Arial", 12, "bold"),
        bg="#FFFFFF",
        fg="#002A5C",
        borderwidth=0,
        cursor="hand2",
        activebackground="#CCCCCC",
        command=self.abrir_inicio
    )

    # Posição abaixo do ícone (ajuste conforme imagem)
        self.btn_iniciar.place(x=60, y=390, width=100, height=30)

    def abrir_inicio(self):
        print("Abrindo próxima tela...")
        self.root.destroy()  # Fecha a home
        # Aqui você pode importar e abrir outra tela, como:
        from .inicio import InicioApp
        InicioApp().mainloop()