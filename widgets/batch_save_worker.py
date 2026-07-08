from typing import List, Dict, Any, Callable, Optional
from PySide6.QtCore import QThread, Signal


class BatchSaveWorker(QThread):
    progress = Signal(int, int)  # current, total
    finished = Signal(bool, object)  # success, result
    error = Signal(str)
    
    def __init__(
        self,
        dados: List[Dict[str, Any]],
        save_func: Callable[[Dict[str, Any]], bool],
        parent=None
    ):
        super().__init__(parent)
        self._dados = dados
        self._save_func = save_func
        self._should_stop = False
    
    def run(self):
        total = len(self._dados)
        salvos = 0
        erros = []
        
        try:
            for i, item in enumerate(self._dados, 1):
                if self._should_stop:
                    break
                
                try:
                    sucesso = self._save_func(item)
                    if sucesso:
                        salvos += 1
                    else:
                        erros.append({
                            "index": i,
                            "item": item,
                            "erro": "Falha ao salvar"
                        })
                except Exception as e:
                    erros.append({
                        "index": i,
                        "item": item,
                        "erro": str(e)
                    })
                
                self.progress.emit(i, total)
            
            resultado = {
                "total": total,
                "salvos": salvos,
                "erros": len(erros),
                "detalhes_erros": erros[:20]  # Limita detalhes
            }
            
            self.finished.emit(salvos > 0, resultado)
            
        except Exception as e:
            self.error.emit(str(e))
    
    def stop(self):
        self._should_stop = True


class BatchSaveWorkerWithAPI(QThread):
    progress = Signal(int, int)
    finished = Signal(bool, object)
    error = Signal(str)
    
    def __init__(
        self,
        dados: List[Dict[str, Any]],
        api_instance,
        max_workers: Optional[int] = None,
        parent=None
    ):
        super().__init__(parent)
        self._dados = dados
        self._api = api_instance


    @staticmethod
    def _preparar_item(item: Dict[str, Any]) -> tuple[Optional[str], Optional[str], Dict[str, Any]]:
        item_copia = item.copy()

        cliente_id = item_copia.pop("id_cliente", None)
        produto_id = item_copia.pop("id_produto", None)

        item_copia.pop("status_validacao", None)
        item_copia.pop("motivo_validacao", None)
        item_copia.pop("fora_de_data", None)
        item_copia.pop("nf_rateada", None)
        item_copia.pop("status_categoria", None)

        return cliente_id, produto_id, item_copia

    def run(self):
        total = len(self._dados)

        try:
            if total == 0:
                self.finished.emit(False, {
                    "total": 0,
                    "salvos": 0,
                    "erros": 0,
                    "detalhes_erros": []
                })
                return

            self.progress.emit(1, 3)

            primeiro_cliente_id, primeiro_produto_id, _ = self._preparar_item(self._dados[0])
            dados_limpos = []
            for item in self._dados:
                cliente_id, produto_id, item_copia = self._preparar_item(item)
                if cliente_id != primeiro_cliente_id or produto_id != primeiro_produto_id:
                    raise ValueError("Todos os registros do lote devem pertencer ao mesmo cliente e produto.")
                dados_limpos.append(item_copia)

            self.progress.emit(2, 3)

            response = self._api.criar_lote(
                cliente_id=primeiro_cliente_id,
                lista_dados=dados_limpos,
                produto_id=primeiro_produto_id,
                return_items=False
            )

            if not response.success:
                self.finished.emit(False, {
                    "total": total,
                    "salvos": 0,
                    "erros": total,
                    "detalhes_erros": [{"index": 1, "erro": response.message}]
                })
                return

            salvos = int((response.data or {}).get("total", total))
            self.progress.emit(3, 3)

            resultado = {
                "total": total,
                "salvos": salvos,
                "erros": max(0, total - salvos),
                "detalhes_erros": []
            }

            self.finished.emit(salvos > 0, resultado)

        except Exception as e:
            self.error.emit(str(e))


__all__ = ['BatchSaveWorker', 'BatchSaveWorkerWithAPI']
