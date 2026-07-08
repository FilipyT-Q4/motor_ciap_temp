from __future__ import annotations

from datetime import datetime
from typing import Any, Optional

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from src.config.styles import QUANTUM_CARD
from src.parte_tecnica.documentos.View.components.document_section_chat_widgets import (
    DocumentSectionChatSessionSelectorWidget,
    DocumentSectionChatComposerWidget,
    DocumentSectionChatEmptyStateWidget,
    DocumentSectionChatMessageWidget,
    apply_button_tooltip,
    chat_format_datetime_label,
    chat_message_quote_text,
    chat_preview_text,
    chat_safe_text,
    style_round_icon_button,
)
from src.widgets.quantum_button import QuantumButton
from src.widgets.quantum_quote_block import QuantumQuoteBlock
from src.widgets.quantum_scroll_area import QuantumScrollArea


def _coerce_datetime(value: Any) -> Optional[datetime]:
    if isinstance(value, datetime):
        return value
    raw_value = chat_safe_text(value)
    if not raw_value:
        return None
    normalized = raw_value.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(normalized)
    except ValueError:
        return None


def _format_datetime_label(value: Any) -> str:
    return chat_format_datetime_label(value)


def _clear_layout(layout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        child_layout = item.layout()
        widget = item.widget()
        if child_layout is not None:
            _clear_layout(child_layout)
        if widget is not None:
            widget.deleteLater()


class _ExpandableSourceExcerptBlock(QFrame):
    def __init__(self, parent: QWidget | None = None, *, text: str, limit: int = 480):
        super().__init__(parent)
        self._full_text = chat_safe_text(text)
        self._limit = max(80, int(limit or 480))
        self._expanded = False
        self._build_ui()
        self._apply_state()

    def _build_ui(self) -> None:
        self.setObjectName("expandableSourceExcerptBlock")
        self.setStyleSheet(
            """
            QFrame#expandableSourceExcerptBlock {
                background-color: #F6F8FC;
                border: 1px solid #DDE5F2;
                border-radius: 10px;
            }
            QLabel {
                background: transparent;
                border: none;
            }
            """
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(10, 8, 10, 8)
        root.setSpacing(4)

        self._text_label = QLabel("")
        self._text_label.setWordWrap(True)
        self._text_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self._text_label.setStyleSheet("font-size: 11px; color: #465A7B;")
        root.addWidget(self._text_label)

        controls_row = QHBoxLayout()
        controls_row.setContentsMargins(0, 0, 0, 0)
        controls_row.addStretch(1)
        self._btn_toggle = QuantumButton.link("Ver mais", self, disable_min_size=True, font_size="11px")
        self._btn_toggle.clicked.connect(self._toggle_expand)
        controls_row.addWidget(self._btn_toggle, 0)
        root.addLayout(controls_row)

    def _is_truncated(self) -> bool:
        return len(self._full_text) > self._limit

    def _collapsed_text(self) -> str:
        if not self._is_truncated():
            return self._full_text
        return f"{self._full_text[: max(1, self._limit - 3)].rstrip()}..."

    def _toggle_expand(self) -> None:
        self._expanded = not self._expanded
        self._apply_state()

    def _apply_state(self) -> None:
        show_toggle = self._is_truncated()
        self._btn_toggle.setVisible(show_toggle)
        if show_toggle:
            label = "Ver menos" if self._expanded else "Ver mais"
            tooltip = (
                "Ocultar trecho completo da referencia"
                if self._expanded
                else "Exibir trecho completo da referencia"
            )
            self._btn_toggle.setText(label)
            apply_button_tooltip(self._btn_toggle, tooltip, position="top")
        self._text_label.setText(self._full_text if (self._expanded and show_toggle) else self._collapsed_text())


class QuantumImprovementChatDrawer(QFrame):
    close_requested = Signal()
    expand_requested = Signal()
    new_conversation_requested = Signal()
    session_selected = Signal(str)
    send_requested = Signal(dict)
    feedback_requested = Signal(str, str)
    apply_requested = Signal(str)
    sources_requested = Signal(str)

    def __init__(self, parent: QWidget | None = None, *, min_width: int = 360):
        super().__init__(parent)
        self._min_width = max(320, int(min_width or 360))
        self._panel_min_height = 1080
        self._compact_height_breakpoint = 1080
        self._default_message_min_height = 220
        self._compact_message_min_height = 260
        self._interactive = True
        self._busy_generating = False
        self._context_title = "Melhorias da seção"
        self._section_code = ""
        self._is_focus_mode = False
        self._current_document_version_id: Optional[str] = None
        self._active_session_id: Optional[str] = None
        self._sessions: list[dict] = []
        self._messages: list[dict] = []
        self._quoted_message: Optional[dict] = None
        self._pending_exchange: Optional[dict] = None
        self._pending_cycle_index = 0
        self._pending_assistant_label: Optional[QLabel] = None
        self._pending_animation_timer = QTimer(self)
        self._pending_animation_timer.setInterval(420)
        self._pending_animation_timer.timeout.connect(self._advance_pending_animation)
        self._build_ui()
        self._render_sessions()
        self._render_messages()
        self._update_composer_controls()
        self._apply_responsive_layout()

    def _build_ui(self) -> None:
        self.setObjectName("quantumImprovementChatDrawer")
        self.setMinimumWidth(self._min_width)
        self.setMinimumHeight(self._panel_min_height)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.setStyleSheet(
            f"""
            QFrame#quantumImprovementChatDrawer {{
                background-color: {QUANTUM_CARD};
                border: 1px solid #D8E1F2;
                border-radius: 10px;
            }}
            QLabel {{
                background: transparent;
                border: none;
                color: #23355D;
                font-family: 'Montserrat', 'Segoe UI', Arial;
            }}
            """
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(10)

        header_row = QHBoxLayout()
        header_row.setContentsMargins(0, 0, 0, 0)
        header_row.setSpacing(8)

        title_col = QVBoxLayout()
        title_col.setContentsMargins(0, 0, 0, 0)
        title_col.setSpacing(2)

        self.lbl_title = QLabel(self._context_title)
        self.lbl_title.setStyleSheet("font-size: 14px; font-weight: 700;")
        title_col.addWidget(self.lbl_title)

        self.lbl_subtitle = QLabel("Nova conversa desta seção")
        self.lbl_subtitle.setStyleSheet("font-size: 11px; color: #60718F;")
        title_col.addWidget(self.lbl_subtitle)

        header_row.addLayout(title_col, 1)

        self.btn_expand = QuantumButton.icon_only_action(
            self,
            icon_name="fa5s.expand",
            icon_color="#2F457F",
            tooltip_text="Expandir painel",
            button_size=30,
            icon_size=13,
            shape="circle",
        )
        style_round_icon_button(self.btn_expand, tone="neutral")
        self.btn_expand.clicked.connect(self.expand_requested.emit)
        header_row.addWidget(self.btn_expand, 0, Qt.AlignmentFlag.AlignTop)

        self.btn_close = QuantumButton.icon_only_action(
            self,
            icon_name="fa5s.times",
            icon_color="#2F457F",
            tooltip_text="Fechar painel",
            button_size=30,
            icon_size=13,
            shape="circle",
        )
        style_round_icon_button(self.btn_close, tone="neutral")
        self.btn_close.clicked.connect(self.close_requested.emit)
        header_row.addWidget(self.btn_close, 0, Qt.AlignmentFlag.AlignTop)
        root.addLayout(header_row)
        self.set_focus_mode(False)

        self.history_section = DocumentSectionChatSessionSelectorWidget(self)
        self.history_section.new_conversation_requested.connect(self.new_conversation_requested.emit)
        self.history_section.session_selected.connect(self.session_selected.emit)
        root.addWidget(self.history_section, 0)

        self._transcript_container = QWidget(self)
        self._transcript_container.setStyleSheet("background: transparent; border: none;")
        self._transcript_container.setMinimumHeight(self._default_message_min_height)
        transcript_layout = QVBoxLayout(self._transcript_container)
        transcript_layout.setContentsMargins(0, 0, 0, 0)
        transcript_layout.setSpacing(0)

        self.messages_scroll = QuantumScrollArea(
            self._transcript_container,
            vertical_policy=Qt.ScrollBarPolicy.ScrollBarAsNeeded,
            transparent_background=True,
        )
        self.messages_scroll.setMinimumHeight(self._default_message_min_height)
        self.messages_content = QWidget()
        self.messages_content.setStyleSheet("background: transparent; border: none;")
        self.messages_layout = QVBoxLayout(self.messages_content)
        self.messages_layout.setContentsMargins(0, 8, 0, 8)
        self.messages_layout.setSpacing(10)
        self.messages_scroll.setWidget(self.messages_content)
        transcript_layout.addWidget(self.messages_scroll, 1)
        root.addWidget(self._transcript_container, 1)

        self.composer_widget = DocumentSectionChatComposerWidget(self)
        self.composer_widget.send_requested.connect(self._emit_send_requested)
        self.composer_widget.clear_quote_requested.connect(self.clear_quote)
        self.composer_widget.text_changed.connect(self._update_composer_controls)
        root.addWidget(self.composer_widget, 0)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._apply_responsive_layout()

    def _apply_responsive_layout(self) -> None:
        panel_height = int(self.height())
        if panel_height <= 0 and self.parentWidget() is not None:
            panel_height = int(self.parentWidget().height())

        is_compact = panel_height > 0 and panel_height <= self._compact_height_breakpoint
        if is_compact:
            message_min_height = self._compact_message_min_height
            self.history_section.setMaximumHeight(110)
            self.composer_widget.text_edit.setMinimumHeight(88)
            self.composer_widget.text_edit.setMaximumHeight(136)
        else:
            message_min_height = self._default_message_min_height
            self.history_section.setMaximumHeight(16777215)
            self.composer_widget.text_edit.setMinimumHeight(112)
            self.composer_widget.text_edit.setMaximumHeight(188)

        if panel_height > 0:
            dynamic_limit = max(160, panel_height - 250)
            message_min_height = min(message_min_height, dynamic_limit)

        self._transcript_container.setMinimumHeight(message_min_height)
        self.messages_scroll.setMinimumHeight(message_min_height)

    def set_context(self, *, title: str, section_code: str = "") -> None:
        self._context_title = chat_safe_text(title) or "Melhorias da seção"
        self._section_code = chat_safe_text(section_code)
        self.lbl_title.setText(self._context_title)
        self._refresh_subtitle()

    def set_chat_state(
        self,
        *,
        sessions: list[dict],
        active_session_id: Optional[str],
        messages: list[dict],
        current_document_version_id: Optional[str],
    ) -> None:
        previous_session_id = self._active_session_id
        previous_message_ids = [
            chat_safe_text(item.get("id_document_section_chat_message"))
            for item in list(self._messages or [])
        ]

        next_sessions = [dict(item or {}) for item in list(sessions or [])]
        next_active_session_id = chat_safe_text(active_session_id) or None
        next_messages = [dict(item or {}) for item in list(messages or [])]
        next_message_ids = [
            chat_safe_text(item.get("id_document_section_chat_message"))
            for item in list(next_messages or [])
        ]

        preserve_scroll = (
            bool(previous_session_id)
            and previous_session_id == next_active_session_id
            and previous_message_ids == next_message_ids
        )

        self._sessions = next_sessions
        self._active_session_id = next_active_session_id
        self._messages = next_messages
        self._current_document_version_id = chat_safe_text(current_document_version_id) or None
        self._pending_exchange = None
        self._pending_assistant_label = None
        self._pending_cycle_index = 0
        self._busy_generating = False
        self._pending_animation_timer.stop()
        self._quoted_message = None
        self.composer_widget.clear_draft()
        self._refresh_subtitle()
        self._render_sessions()
        self._render_messages(preserve_scroll=preserve_scroll)
        self._update_composer_controls()

    def set_interactive(self, enabled: bool) -> None:
        self._interactive = bool(enabled)
        self._render_sessions()
        self._render_messages(preserve_scroll=True)
        self._update_composer_controls()

    def build_send_payload(self) -> dict:
        return self.composer_widget.build_draft_payload()

    def begin_pending_generation(self, draft_payload: dict) -> None:
        self._pending_exchange = {
            "content": chat_safe_text((draft_payload or {}).get("content")),
            "quoted_message_id": chat_safe_text((draft_payload or {}).get("quoted_message_id")) or None,
            "quoted_message_content": chat_safe_text((draft_payload or {}).get("quoted_message_content")) or None,
            "temporary_context_files": list((draft_payload or {}).get("temporary_context_files") or []),
        }
        self._busy_generating = True
        self._quoted_message = None
        self.composer_widget.clear_draft()
        self._pending_cycle_index = 0
        self._pending_animation_timer.start()
        self._render_sessions()
        self._render_messages()
        self._update_composer_controls()

    def cancel_pending_generation(self, draft_payload: Optional[dict] = None) -> None:
        self._busy_generating = False
        self._pending_exchange = None
        self._pending_assistant_label = None
        self._pending_animation_timer.stop()
        self._render_sessions()
        self._render_messages()
        if draft_payload:
            self.restore_composer_draft(draft_payload)
        else:
            self._update_composer_controls()

    def restore_composer_draft(self, draft_payload: dict) -> None:
        self.composer_widget.restore_draft(draft_payload)
        self._quoted_message = self.composer_widget.quote_message()
        self._update_composer_controls()

    def clear_quote(self) -> None:
        self._quoted_message = None
        self.composer_widget.clear_quote()
        self._update_composer_controls()

    def focus_composer(self) -> None:
        self.composer_widget.focus_text()

    def _refresh_subtitle(self) -> None:
        active_session = None
        if self._active_session_id:
            for item in self._sessions:
                if chat_safe_text(item.get("id_document_section_chat_session")) == self._active_session_id:
                    active_session = item
                    break

        if active_session is None:
            base_text = "Nova conversa desta seção"
        else:
            message_count = int(active_session.get("message_count") or 0)
            last_activity = _format_datetime_label(active_session.get("last_activity_at"))
            meta_parts = [f"{message_count} mensagem(ns)"] if message_count else []
            if last_activity:
                meta_parts.append(last_activity)
            base_text = " | ".join(meta_parts) if meta_parts else "Conversa salva"

        if self._section_code:
            self.lbl_subtitle.setText(f"{base_text} | Código: {self._section_code}")
        else:
            self.lbl_subtitle.setText(base_text)

    def _emit_send_requested(self) -> None:
        if not self._interactive or self._busy_generating:
            return
        payload = self.build_send_payload()
        if not chat_safe_text(payload.get("content")):
            self.focus_composer()
            return
        self.send_requested.emit(payload)

    def _update_composer_controls(self) -> None:
        can_interact = self._interactive and not self._busy_generating
        self.btn_close.setEnabled(not self._busy_generating)
        self.composer_widget.set_interactive(interactive=self._interactive, busy=self._busy_generating)
        self.composer_widget.set_footer_hint(
            "Gerando resposta..."
            if self._busy_generating
            else (
                "O chat utilizará de contexto as conversas, os documentos anexados ao documento "
                "e até 2 arquivos temporários do SharePoint/OneDrive."
            )
        )
        self.history_section.set_sessions(
            self._sessions,
            active_session_id=self._active_session_id,
            interactive=self._interactive,
            busy=self._busy_generating,
        )

    def set_focus_mode(self, enabled: bool) -> None:
        self._is_focus_mode = bool(enabled)
        if self._is_focus_mode:
            icon_name = "fa5s.compress"
            tooltip = "Sair do modo foco"
            fallback = "<>"
        else:
            icon_name = "fa5s.expand"
            tooltip = "Expandir painel"
            fallback = "+"
        self.btn_expand.set_qtawesome_icon(
            icon_name,
            color="#2F457F",
            icon_size=13,
            fallback_text=fallback,
        )
        apply_button_tooltip(self.btn_expand, tooltip, position="top")

    def _render_sessions(self) -> None:
        self.history_section.set_sessions(
            self._sessions,
            active_session_id=self._active_session_id,
            interactive=self._interactive,
            busy=self._busy_generating,
        )

    def _render_messages(self, *, preserve_scroll: bool = False) -> None:
        scrollbar = self.messages_scroll.verticalScrollBar()
        distance_to_bottom: Optional[int] = None
        if preserve_scroll and scrollbar is not None:
            distance_to_bottom = max(0, int(scrollbar.maximum() - scrollbar.value()))

        _clear_layout(self.messages_layout)
        self._pending_assistant_label = None

        messages_by_id = {
            chat_safe_text(item.get("id_document_section_chat_message")): dict(item or {})
            for item in self._messages
        }
        rendered_any = False

        for message in self._messages:
            rendered_any = True
            quoted_message_id = chat_safe_text(message.get("quoted_message_id"))
            quoted_content = ""
            if quoted_message_id:
                quoted_content = chat_message_quote_text(messages_by_id.get(quoted_message_id, {}))
            self.messages_layout.addWidget(
                self._build_message_widget(
                    dict(message or {}),
                    quoted_content=quoted_content,
                    pending=False,
                )
            )

        if self._pending_exchange:
            rendered_any = True
            self.messages_layout.addWidget(
                self._build_message_widget(
                    {
                        "role": "user",
                        "content": chat_safe_text(self._pending_exchange.get("content")),
                        "quoted_message_id": self._pending_exchange.get("quoted_message_id"),
                        "context_files": list(self._pending_exchange.get("temporary_context_files") or []),
                        "criado_em": None,
                    },
                    quoted_content=chat_safe_text(self._pending_exchange.get("quoted_message_content")),
                    pending=False,
                )
            )
            self.messages_layout.addWidget(
                self._build_message_widget(
                    {
                        "role": "assistant",
                        "content": "Gerando resposta.",
                    },
                    quoted_content="",
                    pending=True,
                )
            )

        if not rendered_any and not self._sessions:
            self.messages_layout.addWidget(DocumentSectionChatEmptyStateWidget(self.messages_content))

        self.messages_layout.addStretch(1)
        if preserve_scroll and distance_to_bottom is not None:
            QTimer.singleShot(0, lambda d=distance_to_bottom: self._restore_scroll_distance_to_bottom(d))
        else:
            QTimer.singleShot(0, self._scroll_messages_to_bottom)

    def _scroll_messages_to_bottom(self) -> None:
        scrollbar = self.messages_scroll.verticalScrollBar()
        if scrollbar is None:
            return
        scrollbar.setValue(scrollbar.maximum())

    def _restore_scroll_distance_to_bottom(self, distance_to_bottom: int) -> None:
        scrollbar = self.messages_scroll.verticalScrollBar()
        if scrollbar is None:
            return
        target = max(scrollbar.minimum(), int(scrollbar.maximum() - max(0, distance_to_bottom)))
        scrollbar.setValue(target)

    def _build_message_widget(self, message: dict, *, quoted_content: str, pending: bool) -> QWidget:
        widget = DocumentSectionChatMessageWidget(
            message=message,
            quoted_content=quoted_content,
            interactive=self._interactive,
            busy=self._busy_generating,
            current_document_version_id=self._current_document_version_id,
            pending=pending,
            parent=self.messages_content,
        )
        widget.sources_requested.connect(self.sources_requested.emit)
        widget.edit_requested.connect(self._quote_message_for_edit)
        widget.apply_requested.connect(self.apply_requested.emit)
        widget.feedback_requested.connect(self.feedback_requested.emit)
        if pending:
            self._pending_assistant_label = widget.content_label
        return widget

    def _quote_message_for_edit(self, message: dict) -> None:
        if not self._interactive or self._busy_generating:
            return
        self._quoted_message = {
            "id_document_section_chat_message": chat_safe_text(message.get("id_document_section_chat_message")) or None,
            "content": chat_message_quote_text(message),
        }
        self.composer_widget.set_quote_message(self._quoted_message)
        self._update_composer_controls()
        self.focus_composer()

    def _advance_pending_animation(self) -> None:
        if self._pending_assistant_label is None:
            return
        states = [
            "Gerando resposta.",
            "Gerando resposta..",
            "Gerando resposta...",
        ]
        self._pending_assistant_label.setText(states[self._pending_cycle_index % len(states)])
        self._pending_cycle_index += 1


class QuantumImprovementSourcesPanel(QFrame):
    back_requested = Signal()
    close_requested = Signal()

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        min_width: int = 360,
        show_excerpts: bool = True,
    ):
        super().__init__(parent)
        self._min_width = max(320, int(min_width or 360))
        self._show_excerpts = bool(show_excerpts)
        self._section_title = "Fontes utilizadas"
        self._message: dict = {}
        self._build_ui()
        self.clear_sources()

    def _build_ui(self) -> None:
        self.setObjectName("quantumImprovementSourcesPanel")
        self.setMinimumWidth(self._min_width)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.setStyleSheet(
            f"""
            QFrame#quantumImprovementSourcesPanel {{
                background-color: {QUANTUM_CARD};
                border: 1px solid #D8E1F2;
                border-radius: 10px;
            }}
            QLabel {{
                background: transparent;
                border: none;
                color: #23355D;
                font-family: 'Montserrat', 'Segoe UI', Arial;
            }}
            """
        )

        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(10)

        header_row = QHBoxLayout()
        header_row.setContentsMargins(0, 0, 0, 0)
        header_row.setSpacing(8)

        self.btn_back = QuantumButton.link("Voltar ao chat", self, disable_min_size=True, font_size="11px")
        apply_button_tooltip(self.btn_back, "Voltar para a conversa desta seção")
        self.btn_back.clicked.connect(self.back_requested.emit)
        header_row.addWidget(self.btn_back, 0)
        header_row.addStretch(1)

        self.btn_close = QuantumButton.icon_only_action(
            self,
            icon_name="fa5s.times",
            icon_color="#2F457F",
            tooltip_text="Fechar painel",
            button_size=30,
            icon_size=13,
            shape="circle",
        )
        style_round_icon_button(self.btn_close, tone="neutral")
        self.btn_close.clicked.connect(self.close_requested.emit)
        header_row.addWidget(self.btn_close, 0)
        root.addLayout(header_row)

        self.lbl_title = QLabel("Fontes e trechos" if self._show_excerpts else "Fontes")
        self.lbl_title.setStyleSheet("font-size: 14px; font-weight: 700;")
        root.addWidget(self.lbl_title)

        self.lbl_subtitle = QLabel("")
        self.lbl_subtitle.setWordWrap(True)
        self.lbl_subtitle.setStyleSheet("font-size: 11px; color: #61718F;")
        root.addWidget(self.lbl_subtitle)

        self.response_preview = QuantumQuoteBlock(self, title="Resposta analisada", text="")
        root.addWidget(self.response_preview, 0)

        self.sources_scroll = QuantumScrollArea(
            self,
            vertical_policy=Qt.ScrollBarPolicy.ScrollBarAsNeeded,
            transparent_background=True,
        )
        self.sources_content = QWidget()
        self.sources_layout = QVBoxLayout(self.sources_content)
        self.sources_layout.setContentsMargins(0, 0, 0, 0)
        self.sources_layout.setSpacing(8)
        self.sources_scroll.setWidget(self.sources_content)
        root.addWidget(self.sources_scroll, 1)

    def clear_sources(self) -> None:
        self._message = {}
        self._section_title = "Fontes utilizadas"
        self.lbl_subtitle.setText("Nenhuma mensagem selecionada.")
        empty_hint = (
            "Selecione uma resposta para inspecionar os anexos e trechos usados."
            if self._show_excerpts
            else "Selecione uma resposta para inspecionar as fontes utilizadas."
        )
        self.response_preview.set_text(empty_hint)
        self._render_sources()

    def load_message_sources(self, *, section_title: str, message: dict) -> None:
        self._section_title = chat_safe_text(section_title) or "Fontes utilizadas"
        self._message = dict(message or {})
        timestamp = _format_datetime_label(self._message.get("criado_em"))
        subtitle_parts = [self._section_title]
        if timestamp:
            subtitle_parts.append(timestamp)
        self.lbl_subtitle.setText(" | ".join(subtitle_parts))
        self.response_preview.set_text(chat_preview_text(self._message.get("content"), limit=260))
        self._render_sources()

    def _render_sources(self) -> None:
        _clear_layout(self.sources_layout)
        references = list(self._message.get("references") or [])
        if not references:
            empty = QFrame(self.sources_content)
            empty.setStyleSheet(
                """
                QFrame {
                    background-color: #F6F8FC;
                    border: 1px dashed #CBD6E7;
                    border-radius: 12px;
                }
                """
            )
            empty_layout = QVBoxLayout(empty)
            empty_layout.setContentsMargins(12, 12, 12, 12)
            empty_layout.setSpacing(4)

            title = QLabel("Nenhuma fonte registrada")
            title.setStyleSheet("font-size: 12px; font-weight: 700; color: #23355D;")
            empty_layout.addWidget(title)

            empty_message = (
                "Esta resposta não retornou arquivos ou trechos rastreáveis no histórico da geração."
                if self._show_excerpts
                else "Esta resposta não retornou fontes rastreáveis no histórico da geração."
            )
            subtitle = QLabel(empty_message)
            subtitle.setWordWrap(True)
            subtitle.setStyleSheet("font-size: 11px; color: #66758F;")
            empty_layout.addWidget(subtitle)
            self.sources_layout.addWidget(empty)
            self.sources_layout.addStretch(1)
            return

        for reference in references:
            self.sources_layout.addWidget(self._build_reference_card(dict(reference or {})))
        self.sources_layout.addStretch(1)

    def _build_reference_card(self, reference: dict) -> QWidget:
        card = QFrame(self.sources_content)
        card.setStyleSheet(
            """
            QFrame {
                background-color: #FFFFFF;
                border: 1px solid #D8E1F2;
                border-radius: 12px;
            }
            QLabel {
                background: transparent;
                border: none;
            }
            """
        )
        layout = QVBoxLayout(card)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(6)

        title = QLabel(
            chat_safe_text(reference.get("filename") or reference.get("title") or reference.get("web_url"))
            or "Arquivo"
        )
        title.setWordWrap(True)
        title.setStyleSheet("font-size: 12px; font-weight: 700; color: #23355D;")
        layout.addWidget(title)

        meta_parts = []
        material_group = chat_safe_text(reference.get("material_group"))
        classification = chat_safe_text(reference.get("classification_label"))
        if material_group:
            meta_parts.append(material_group)
        if classification:
            meta_parts.append(classification)
        web_url = chat_safe_text(reference.get("web_url"))
        if web_url:
            meta_parts.append("Link disponível")
        if meta_parts:
            meta = QLabel(" | ".join(meta_parts))
            meta.setWordWrap(True)
            meta.setStyleSheet("font-size: 11px; color: #5E6D88;")
            layout.addWidget(meta)

        if web_url:
            url_label = QLabel(web_url)
            url_label.setWordWrap(True)
            url_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            url_label.setStyleSheet("font-size: 11px; color: #2F457F;")
            layout.addWidget(url_label)

        excerpts = [
            item
            for item in list(reference.get("excerpts") or [])
            if self._show_excerpts and chat_safe_text(item)
        ]
        if excerpts:
            excerpts_title = QLabel("Trechos utilizados")
            excerpts_title.setStyleSheet("font-size: 11px; font-weight: 700; color: #2F457F;")
            layout.addWidget(excerpts_title)

            for excerpt in excerpts:
                layout.addWidget(_ExpandableSourceExcerptBlock(card, text=chat_safe_text(excerpt), limit=480))
        elif self._show_excerpts:
            empty_excerpt = QLabel("Nenhum trecho resumido foi retornado para este arquivo.")
            empty_excerpt.setWordWrap(True)
            empty_excerpt.setStyleSheet("font-size: 11px; color: #6A7893;")
            layout.addWidget(empty_excerpt)
        return card


__all__ = ["QuantumImprovementChatDrawer", "QuantumImprovementSourcesPanel"]
