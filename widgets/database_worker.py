from PySide6.QtCore import QObject, Signal, Slot, QRunnable, QThreadPool
import traceback


class WorkerSignals(QObject):
    finished = Signal(bool, object)
    error = Signal(str)
    progress = Signal(int, int, str)


class DatabaseWorker(QRunnable):
    
    def __init__(self, operation_func, *args, **kwargs):
        super().__init__()
        self.operation_func = operation_func
        self.args = args
        self.kwargs = kwargs
        self.signals = WorkerSignals()
        self.setAutoDelete(True)

    def emit_progress(self, current: int, total: int, message: str = "") -> None:
        self.signals.progress.emit(
            int(current or 0),
            int(total or 0),
            str(message or ""),
        )
    
    @Slot()
    def run(self):
        try:
            sucesso, resultado = self.operation_func(*self.args, **self.kwargs)
            self.signals.finished.emit(sucesso, resultado)
        except Exception as e:
            error_msg = f"{str(e)}\n{traceback.format_exc()}"
            self.signals.error.emit(error_msg)


class AsyncOperationAdapter:    
    def __init__(self, operation_func, *args, **kwargs):
        self.operation_func = operation_func
        self.args = args
        self.kwargs = kwargs
    
    def execute(self) -> tuple[bool, str]:
        try:
            resultado = self.operation_func(*self.args, **self.kwargs)
            
            if resultado is None:
                mensagem = "Operação concluída com sucesso!"
            else:
                mensagem = str(resultado)
            
            return (True, mensagem)
            
        except Exception as e:
            erro_msg = f"{str(e)}\n{traceback.format_exc()}"
            return (False, erro_msg)


__all__ = ['DatabaseWorker', 'WorkerSignals', 'AsyncOperationAdapter']
