from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import QObject, QTime, Qt, QTimer, Signal
from PySide6.QtGui import QCloseEvent, QFont
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)

from .audio import MixerEngine, PlaybackResult
from .domain import AppConfig, Cicada
from .scheduler import (
    next_refresh_boundary,
    select_current_month_period,
    select_realtime,
    select_season,
    select_season_period,
)


MODE_MANUAL = "manual"
MODE_AUTO = "auto"
SEASON_REALTIME = "realtime"
SEASON_LABELS = {
    SEASON_REALTIME: "当前月份",
    "spring": "春（3–5 月）",
    "summer": "夏（6–8 月）",
    "autumn": "秋（9–11 月）",
    "winter": "冬（12–2 月）",
}
DAY_REALTIME = "realtime"
DAY_CUSTOM = "custom"


class AudioSignals(QObject):
    ready = Signal(object)
    error = Signal(str)


class MainWindow(QMainWindow):
    def __init__(
        self,
        config: AppConfig,
        audio: MixerEngine,
        warnings: tuple[str, ...] = (),
    ) -> None:
        super().__init__()
        self.config = config
        self.audio = audio
        self.warnings = warnings
        self.checkboxes: dict[str, QCheckBox] = {}
        self.manual_selection: set[str] = set()
        self.playing_ids: frozenset[str] = frozenset()
        self.auto_session_active = False
        self.next_refresh_at: datetime | None = None
        self.auto_refresh_timer = QTimer(self)
        self.auto_refresh_timer.setSingleShot(True)
        self.auto_refresh_timer.timeout.connect(self._on_auto_refresh)
        self.audio_signals = AudioSignals()
        self.audio_signals.ready.connect(self._on_audio_ready)
        self.audio_signals.error.connect(self._on_audio_error)

        self.setWindowTitle("CicadaMixer · 夏日蝉鸣")
        self.setMinimumSize(720, 600)
        self.resize(820, 680)
        self._build_ui()
        self._apply_style()
        self._on_mode_changed()
        if warnings:
            QTimer.singleShot(0, self._show_config_warnings)

    def _build_ui(self) -> None:
        root = QWidget()
        layout = QVBoxLayout(root)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(16)

        title = QLabel("夏日蝉鸣")
        title.setObjectName("title")
        title.setFont(QFont("", 22, QFont.Weight.DemiBold))
        subtitle = QLabel("选择一种或多种蝉，或让当前时节替你组合。")
        subtitle.setObjectName("subtitle")
        layout.addWidget(title)
        layout.addWidget(subtitle)

        controls = QFrame()
        controls.setObjectName("panel")
        controls_layout = QGridLayout(controls)
        controls_layout.setContentsMargins(18, 16, 18, 16)
        controls_layout.setHorizontalSpacing(14)
        controls_layout.setVerticalSpacing(12)
        controls_layout.addWidget(QLabel("播放模式"), 0, 0)
        self.mode_combo = QComboBox()
        self.mode_combo.addItem("手动混音", MODE_MANUAL)
        self.mode_combo.addItem("时节自动", MODE_AUTO)
        self.mode_combo.currentIndexChanged.connect(self._on_mode_changed)
        controls_layout.addWidget(self.mode_combo, 0, 1)
        controls_layout.addWidget(QLabel("时节"), 1, 0)
        self.season_combo = QComboBox()
        for key, label in SEASON_LABELS.items():
            self.season_combo.addItem(label, key)
        self.season_combo.currentIndexChanged.connect(self._preview_auto)
        controls_layout.addWidget(self.season_combo, 1, 1)
        controls_layout.addWidget(QLabel("每日时段"), 2, 0)
        day_controls = QHBoxLayout()
        day_controls.setContentsMargins(0, 0, 0, 0)
        self.day_period_combo = QComboBox()
        self.day_period_combo.addItem("实时（当前时间）", DAY_REALTIME)
        for period in self.config.day_periods:
            self.day_period_combo.addItem(period.label_zh, period.id)
        self.day_period_combo.addItem("自定义时间", DAY_CUSTOM)
        self.day_period_combo.currentIndexChanged.connect(
            self._on_day_period_changed
        )
        day_controls.addWidget(self.day_period_combo, 1)
        self.custom_time_edit = QTimeEdit(QTime.currentTime())
        self.custom_time_edit.setDisplayFormat("HH:mm")
        self.custom_time_edit.setToolTip("选择用于自动筛选的具体时间")
        self.custom_time_edit.timeChanged.connect(self._preview_auto)
        self.custom_time_edit.setVisible(False)
        day_controls.addWidget(self.custom_time_edit)
        controls_layout.addLayout(day_controls, 2, 1)
        self.auto_refresh_checkbox = QCheckBox(
            f"每 {self.config.auto_refresh_minutes} 分钟自动更新（仅实时）"
        )
        self.auto_refresh_checkbox.setChecked(True)
        self.auto_refresh_checkbox.setToolTip(
            "播放后在整点/半点重新计算当前应该鸣叫的蝉种"
        )
        self.auto_refresh_checkbox.toggled.connect(
            self._on_auto_refresh_toggled
        )
        controls_layout.addWidget(self.auto_refresh_checkbox, 3, 1)
        controls_layout.setColumnStretch(1, 1)
        layout.addWidget(controls)

        species_header = QHBoxLayout()
        species_header.addWidget(QLabel("蝉的种类"))
        species_header.addStretch(1)
        self.selection_hint = QLabel()
        self.selection_hint.setObjectName("hint")
        species_header.addWidget(self.selection_hint)
        layout.addLayout(species_header)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll_content = QWidget()
        species_layout = QGridLayout(scroll_content)
        species_layout.setContentsMargins(4, 4, 12, 4)
        species_layout.setHorizontalSpacing(22)
        species_layout.setVerticalSpacing(10)
        enabled_cicadas = [
            item for item in self.config.cicadas if item.enabled
        ]
        split = (len(enabled_cicadas) + 1) // 2
        for index, cicada in enumerate(enabled_cicadas):
            checkbox = QCheckBox(cicada.display_name)
            checkbox.setToolTip(
                f"{cicada.evidence_note}\n媒体：{cicada.media.name}"
            )
            checkbox.toggled.connect(self._manual_selection_changed)
            self.checkboxes[cicada.id] = checkbox
            row = index if index < split else index - split
            column = 0 if index < split else 1
            species_layout.addWidget(checkbox, row, column)
        species_layout.setColumnStretch(0, 1)
        species_layout.setColumnStretch(1, 1)
        species_layout.setRowStretch(split, 1)
        scroll.setWidget(scroll_content)
        layout.addWidget(scroll, 1)

        self.status_label = QLabel("已停止")
        self.status_label.setObjectName("status")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        buttons = QHBoxLayout()
        buttons.addStretch(1)
        self.stop_button = QPushButton("停止")
        self.stop_button.clicked.connect(self._stop)
        self.play_button = QPushButton("播放")
        self.play_button.setObjectName("primary")
        self.play_button.setDefault(True)
        self.play_button.clicked.connect(self._play)
        buttons.addWidget(self.stop_button)
        buttons.addWidget(self.play_button)
        layout.addLayout(buttons)

        self.setCentralWidget(root)

    def _apply_style(self) -> None:
        self.setStyleSheet(
            """
            QMainWindow, QWidget {
                background: #f5f1e7;
                color: #263127;
                font-size: 14px;
            }
            QLabel#title { color: #264b35; }
            QLabel#subtitle, QLabel#hint { color: #657064; }
            QFrame#panel {
                background: #ebe5d8;
                border: 1px solid #d9d0bf;
                border-radius: 10px;
            }
            QComboBox {
                background: #fffdf7;
                border: 1px solid #c9c1b1;
                border-radius: 6px;
                padding: 7px 10px;
                min-height: 22px;
            }
            QCheckBox { spacing: 8px; padding: 4px 2px; }
            QCheckBox::indicator { width: 18px; height: 18px; }
            QLabel#status {
                background: #e8efe8;
                border-radius: 7px;
                color: #34503b;
                padding: 10px 12px;
            }
            QPushButton {
                min-width: 92px;
                padding: 9px 18px;
                border-radius: 7px;
                border: 1px solid #b9b2a5;
                background: #fffdf7;
            }
            QPushButton:hover { background: #f2ecdf; }
            QPushButton#primary {
                color: white;
                border-color: #315f42;
                background: #315f42;
            }
            QPushButton#primary:hover { background: #274f36; }
            QPushButton:disabled { color: #99958c; background: #e7e1d6; }
            """
        )

    def _on_mode_changed(self) -> None:
        manual = self.mode_combo.currentData() == MODE_MANUAL
        if manual:
            self._cancel_auto_session()
        if not manual:
            self._remember_manual_selection()
        self.season_combo.setEnabled(not manual)
        self.day_period_combo.setEnabled(not manual)
        self._update_auto_refresh_control()
        for checkbox in self.checkboxes.values():
            checkbox.blockSignals(True)
            checkbox.setEnabled(manual)
            checkbox.blockSignals(False)
        self._on_day_period_changed()
        if manual:
            self._restore_manual_selection()
            self.selection_hint.setText("可多选")
            self.status_label.setText("手动选择蝉种后点击播放。")
        else:
            self.selection_hint.setText("由月份与时段自动选择")
            self._preview_auto()

    def _on_day_period_changed(self) -> None:
        custom = self.day_period_combo.currentData() == DAY_CUSTOM
        if self.day_period_combo.currentData() != DAY_REALTIME:
            self._cancel_auto_session()
        self.custom_time_edit.setVisible(custom)
        self.custom_time_edit.setEnabled(
            custom and self.mode_combo.currentData() == MODE_AUTO
        )
        self._update_auto_refresh_control()
        self._preview_auto()

    def _on_auto_refresh_toggled(self, checked: bool) -> None:
        if not checked:
            self._cancel_auto_session()
        self._preview_auto()

    def _update_auto_refresh_control(self) -> None:
        self.auto_refresh_checkbox.setEnabled(
            self.mode_combo.currentData() == MODE_AUTO
            and self.day_period_combo.currentData() == DAY_REALTIME
        )

    def _remember_manual_selection(self) -> None:
        self.manual_selection = {
            item_id
            for item_id, checkbox in self.checkboxes.items()
            if checkbox.isChecked()
        }

    def _restore_manual_selection(self) -> None:
        for item_id, checkbox in self.checkboxes.items():
            checkbox.blockSignals(True)
            checkbox.setChecked(item_id in self.manual_selection)
            checkbox.blockSignals(False)

    def _manual_selection_changed(self) -> None:
        if self.mode_combo.currentData() == MODE_MANUAL:
            self._remember_manual_selection()

    def _automatic_selection(self, moment: datetime) -> tuple[Cicada, ...]:
        season = self.season_combo.currentData()
        day_period = self.day_period_combo.currentData()
        if day_period == DAY_CUSTOM:
            selected_time = self.custom_time_edit.time()
            moment = moment.replace(
                hour=selected_time.hour(),
                minute=selected_time.minute(),
                second=0,
                microsecond=0,
            )
            day_period = DAY_REALTIME
        if day_period == DAY_REALTIME:
            if season == SEASON_REALTIME:
                return select_realtime(self.config, moment)
            return select_season(self.config, season, moment)
        if season == SEASON_REALTIME:
            return select_current_month_period(
                self.config, moment, day_period
            )
        return select_season_period(self.config, season, day_period)

    def _day_period_description(self, moment: datetime) -> str:
        day_period = self.day_period_combo.currentData()
        if day_period == DAY_REALTIME:
            return f"实时 {moment:%H:%M}"
        if day_period == DAY_CUSTOM:
            return f"自定义 {self.custom_time_edit.time().toString('HH:mm')}"
        return self.day_period_combo.currentText()

    def _preview_auto(self) -> None:
        if self.mode_combo.currentData() != MODE_AUTO:
            return
        moment = self._now()
        selected = self._automatic_selection(moment)
        self._show_automatic_selection(selected)
        source = self.season_combo.currentText()
        day_description = self._day_period_description(moment)
        if selected:
            self.status_label.setText(
                f"{source} · {day_description}：匹配 {len(selected)} 种。"
            )
        else:
            self.status_label.setText(
                f"{source} · {day_description}：没有匹配的蝉种。"
            )

    def _show_automatic_selection(
        self, selected: tuple[Cicada, ...]
    ) -> None:
        selected_ids = {item.id for item in selected}
        for item_id, checkbox in self.checkboxes.items():
            checkbox.blockSignals(True)
            checkbox.setChecked(item_id in selected_ids)
            checkbox.blockSignals(False)

    def _play(self) -> None:
        if self.mode_combo.currentData() == MODE_MANUAL:
            self._cancel_auto_session()
            self._remember_manual_selection()
            selected = tuple(
                item
                for item in self.config.cicadas
                if item.id in self.manual_selection and item.enabled
            )
        else:
            self.auto_session_active = self._auto_refresh_eligible()
            self.auto_refresh_timer.stop()
            self.next_refresh_at = None
            moment = self._now()
            selected = self._automatic_selection(moment)
            self._show_automatic_selection(selected)

        if not selected:
            self.audio.stop()
            self.playing_ids = frozenset()
            if self.auto_session_active:
                self._schedule_auto_refresh()
                self.status_label.setText(
                    "当前没有匹配的蝉种，声音已停止"
                    + self._refresh_status_suffix()
                )
            else:
                self.status_label.setText(
                    "没有可播放的蝉种，请调整选择或时节。"
                )
            return
        self._start_playback(selected)

    def _start_playback(self, selected: tuple[Cicada, ...]) -> None:
        self.auto_refresh_timer.stop()
        self.next_refresh_at = None
        self.playing_ids = frozenset()
        self.play_button.setEnabled(False)
        self.status_label.setText(f"正在准备 {len(selected)} 条音轨…")
        self.audio.play_async(
            selected,
            on_ready=self.audio_signals.ready.emit,
            on_error=self.audio_signals.error.emit,
        )

    def _stop(self) -> None:
        self._cancel_auto_session()
        self.audio.stop()
        self.playing_ids = frozenset()
        self.play_button.setEnabled(True)
        self.status_label.setText("已停止")

    def _on_audio_ready(self, result: PlaybackResult) -> None:
        self.play_button.setEnabled(True)
        self.playing_ids = frozenset(
            item.id for item in result.playing
        )
        if self.auto_session_active:
            self._schedule_auto_refresh()
        message = f"正在播放 {len(result.playing)} 种蝉"
        if result.failures:
            message += f"；{len(result.failures)} 条失败：" + "；".join(
                result.failures
            )
        self.status_label.setText(message + self._refresh_status_suffix())

    def _on_audio_error(self, message: str) -> None:
        self.play_button.setEnabled(True)
        self.playing_ids = frozenset()
        if self.auto_session_active:
            self._schedule_auto_refresh()
        self.status_label.setText(message + self._refresh_status_suffix())

    def _auto_refresh_eligible(self) -> bool:
        return (
            self.mode_combo.currentData() == MODE_AUTO
            and self.day_period_combo.currentData() == DAY_REALTIME
            and self.auto_refresh_checkbox.isChecked()
        )

    def _schedule_auto_refresh(self) -> None:
        if not self.auto_session_active or not self._auto_refresh_eligible():
            self._cancel_auto_session()
            return
        now = self._now()
        self.next_refresh_at = next_refresh_boundary(
            now, self.config.auto_refresh_minutes
        )
        milliseconds = max(
            1_000,
            int((self.next_refresh_at - now).total_seconds() * 1_000),
        )
        self.auto_refresh_timer.start(milliseconds)

    def _on_auto_refresh(self) -> None:
        if not self.auto_session_active or not self._auto_refresh_eligible():
            self._cancel_auto_session()
            return
        moment = self._now()
        selected = self._automatic_selection(moment)
        self._show_automatic_selection(selected)
        selected_ids = frozenset(item.id for item in selected)
        if selected_ids == self.playing_ids:
            self._schedule_auto_refresh()
            if selected:
                self.status_label.setText(
                    f"正在播放 {len(selected)} 种蝉"
                    + self._refresh_status_suffix()
                )
            else:
                self.status_label.setText(
                    "当前没有匹配的蝉种"
                    + self._refresh_status_suffix()
                )
            return
        if not selected:
            self.audio.stop()
            self.playing_ids = frozenset()
            self._schedule_auto_refresh()
            self.status_label.setText(
                "当前没有匹配的蝉种，声音已停止"
                + self._refresh_status_suffix()
            )
            return
        self._start_playback(selected)

    def _cancel_auto_session(self) -> None:
        self.auto_session_active = False
        self.next_refresh_at = None
        self.auto_refresh_timer.stop()

    def _refresh_status_suffix(self) -> str:
        if not self.auto_session_active or self.next_refresh_at is None:
            return ""
        return f"；下次自动更新 {self.next_refresh_at:%H:%M}"

    def _now(self) -> datetime:
        return datetime.now().astimezone()

    def _show_config_warnings(self) -> None:
        QMessageBox.warning(
            self,
            "配置警告",
            "部分配置未加载：\n\n" + "\n".join(self.warnings),
        )

    def closeEvent(self, event: QCloseEvent) -> None:  # noqa: N802
        self._cancel_auto_session()
        self.audio.close()
        event.accept()
