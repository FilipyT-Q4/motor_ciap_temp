import tkinter as tk
from PIL import Image, ImageTk
from pathlib import Path
from tkinter import messagebox
from parser.carrega_excel import  carregar_planilhas_auxiliares
from parser.sped_parser import selecionar_pasta_speds, selecionar_arquivo_base_sped

ASSETS = Path(__file__).parent.parent / "assets"

class InicioApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Motor CIAP | Início")
        self.geometry("800x600")
        self.resizable(False, False)

        # Imagem de fundo com layout da interface
        self.canvas = tk.Canvas(self, width=800, height=600, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)

        bg_image = Image.open(ASSETS / "inicio.png")
        self.bg_photo = ImageTk.PhotoImage(bg_image)
        self.canvas.create_image(0, 0, image=self.bg_photo, anchor="nw")

        # Botão "Escolher pasta"
        self.botao_escolher = tk.Button(
            self,
            text="📥  Escolher pasta",
            font=("Helvetica", 12, "bold"),
            bg="#3346a0",
            fg="white",
            relief="flat",
            padx=30,
            pady=5,
            command=self.abrir_seletor_pasta,
            cursor="hand2"
        )
        # Ajustar posição conforme imagem
        self.canvas.create_window(60, 400, anchor="nw", window=self.botao_escolher)


    def abrir_seletor_pasta(self):
        try:
            mensagens = []

            # Etapa 1: Seleciona pasta de SPEDs
            pasta_speds, arquivos_sped = selecionar_pasta_speds()
            if not arquivos_sped:
                messagebox.showwarning("Atenção", "Nenhum arquivo SPED encontrado.")
                return
            mensagens.append("✔️ Pasta de SPEDs carregada.")

            # Etapa 2: Seleciona arquivo base + mês/ano
            arquivo_base, mes, ano = selecionar_arquivo_base_sped(pasta_speds)
            if not arquivo_base or not mes or not ano:
                messagebox.showerror("Erro", "Não foi possível identificar o arquivo base corretamente.")
                return
            mensagens.append("✔️ Arquivo base carregado.")

            # Etapa 3: Seleciona planilhas auxiliares
            planilhas = carregar_planilhas_auxiliares()
            if not planilhas:
                messagebox.showerror("Erro", "Erro ao carregar planilhas auxiliares.")
                return
            mensagens.append("✔️ Planilhas auxiliares carregadas.")

            # Mostra tudo em uma mensagem só ao final
            messagebox.showinfo("Sucesso", "\n".join(mensagens))   

            self.abrir_execucao(planilhas, arquivos_sped, arquivo_base, mes, ano)
        except Exception as e:
            messagebox.showerror("Erro inesperado", str(e))


    def abrir_execucao(self, planilhas, arquivos_sped, arquivo_base, mes, ano):
        print("Abrindo tela de execução...")
        self.destroy()  # Fecha a tela atual (Inicio)

        from gui.execucao import Execucao
        Execucao(planilhas, arquivos_sped, arquivo_base, mes, ano).mainloop()