import sys
from PySide6.QtWidgets import QApplication, QMainWindow

from gui.execucao_pyside import ExecucaoFrame


class JanelaTeste(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Teste - Tela de Execução")
        self.resize(628, 423)

        self.tela_execucao = ExecucaoFrame(self, controller=self)

        self.setCentralWidget(self.tela_execucao)

        # Teste de processando/Começo
        #self.tela_execucao.processando()

        # Teste de sucesso:
        #self.tela_execucao.sucesso()

        # Teste de erro
        #self.tela_execucao.erro([
        #"Erro ao encontrar o período do arquivo Fator CIAP.xlsx",
        #     "Erro ao carregar o arquivo Base de Dados Reg 0190.xlsx"
        #])
        
        #Teste de barra de progresso
        self.tela_execucao.testar_barra_progresso()

    def show_frame(self, nome_tela):
        print(f"Simulando troca para: {nome_tela}")


if __name__ == "__main__":
    app = QApplication(sys.argv)

    janela = JanelaTeste()
    janela.show()

    sys.exit(app.exec())