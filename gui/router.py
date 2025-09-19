class Router:
    def abrir_home(self):
        from gui.home import HomeApp
        self.window = HomeApp()
        self.window.show()

    def abrir_inicio(self):
        from gui.inicio import Inicio
        self.window = Inicio()
        self.window.show()

    def abrir_execucao(self):
        from gui.execucao import Execucao
        self.window = Execucao()
        self.window.show()