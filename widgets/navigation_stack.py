from PySide6.QtWidgets import QStackedWidget, QWidget
from PySide6.QtCore import Signal


class NavigationStack(QStackedWidget):
    navigationChanged = Signal(int) 
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._history = []        
        self._animation = None
    
    def push(self, widget: QWidget, animate=True):
        if self.currentIndex() >= 0:
            self._history.append(self.currentIndex())
        
        index = self.addWidget(widget)
        
        if animate:
            self._animate_transition(index, direction="forward")
        else:
            self.setCurrentIndex(index)
        
        self.navigationChanged.emit(index)
        return index
    
    def pop(self, animate=True):
        if not self._history:
            return False
        
        current_widget = self.currentWidget()
        
        previous_index = self._history.pop()
        
        if animate:
            self._animate_transition(previous_index, direction="backward")
        else:
            self.setCurrentIndex(previous_index)
        
        self.removeWidget(current_widget)
        current_widget.deleteLater()
        
        self.navigationChanged.emit(previous_index)
        return True
    
    def replace(self, widget: QWidget, animate=True):
        current_widget = self.currentWidget()
        if current_widget:
            self.removeWidget(current_widget)
            current_widget.deleteLater()
        
        index = self.addWidget(widget)
        
        if animate:
            self._animate_transition(index, direction="forward")
        else:
            self.setCurrentIndex(index)
        
        self.navigationChanged.emit(index)
        return index
    
    def push_and_clear(self, widget: QWidget, animate=True):
        self._history.clear()
        
        while self.count() > 0:
            widget_to_remove = self.widget(0)
            self.removeWidget(widget_to_remove)
            widget_to_remove.deleteLater()
        
        index = self.addWidget(widget)
        
        if animate:
            self._animate_transition(index, direction="forward")
        else:
            self.setCurrentIndex(index)
        
        self.navigationChanged.emit(index)
        return index
    
    def can_pop(self):
        return len(self._history) > 0
    
    def clear_history(self):
        self._history.clear()
    
    def _animate_transition(self, to_index, direction="forward"):
        self.setCurrentIndex(to_index)
    
    def get_history_length(self):
        return len(self._history)


class NavigationPage(QWidget):
    def __init__(self, navigator: NavigationStack, parent=None):
        super().__init__(parent)
        self._navigator = navigator
    
    def set_navigator(self, navigator: NavigationStack):
        self._navigator = navigator
    
    @property
    def navigator(self) -> NavigationStack:
        return self._navigator
    
    def push(self, widget: QWidget, animate=True):
        if self._navigator:
            return self._navigator.push(widget, animate)
    
    def pop(self, animate=True):
        if self._navigator:
            return self._navigator.pop(animate)
    
    def replace(self, widget: QWidget, animate=True):
        if self._navigator:
            return self._navigator.replace(widget, animate)
    
    def can_pop(self):
        if self._navigator:
            return self._navigator.can_pop()
        return False
