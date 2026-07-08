from PySide6.QtWidgets import QMainWindow, QWidget, QVBoxLayout
from src.widgets.navigation_stack import NavigationStack


class AppContainer(QMainWindow):
   
    def __init__(self):
        super().__init__()
        
        self.setWindowTitle("Sistema Quantum Lei do Bem")
        self.setMinimumSize(1000, 600)
        
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        
        self.navigator = NavigationStack()
        layout.addWidget(self.navigator)
    
    def push_page(self, page_widget, animate=True):
        if hasattr(page_widget, 'set_navigator'):
            page_widget.set_navigator(self.navigator)
        
        return self.navigator.push(page_widget, animate)
    
    def pop_page(self, animate=True):
        return self.navigator.pop(animate)
    
    def replace_page(self, page_widget, animate=True):
        if hasattr(page_widget, 'set_navigator'):
            page_widget.set_navigator(self.navigator)
        
        return self.navigator.replace(page_widget, animate)
    
    def can_go_back(self):
        return self.navigator.can_pop()
    
    def closeEvent(self, event):
        event.accept()
