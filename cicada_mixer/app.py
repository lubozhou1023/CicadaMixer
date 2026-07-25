from __future__ import annotations

import logging
import sys
from pathlib import Path

from PySide6.QtCore import QStandardPaths
from PySide6.QtWidgets import QApplication, QMessageBox

from .audio import MixerEngine
from .config import ConfigError, load_config
from .ui import MainWindow


def configure_logging() -> None:
    log_dir_text = QStandardPaths.writableLocation(
        QStandardPaths.StandardLocation.AppLocalDataLocation
    )
    log_dir = Path(log_dir_text) if log_dir_text else Path.cwd()
    log_dir.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(log_dir / "cicada_mixer.log", encoding="utf-8")
        ],
    )


def application_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[1]


def main(config_path: Path | None = None) -> int:
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("CicadaMixer")
    app.setOrganizationName("CicadaMixer")
    configure_logging()

    if config_path is None:
        config_path = application_root() / "config.toml"
    try:
        result = load_config(config_path)
    except ConfigError as exc:
        logging.getLogger(__name__).exception("Configuration failed")
        QMessageBox.critical(None, "CicadaMixer 无法启动", str(exc))
        return 1

    window = MainWindow(
        config=result.config,
        audio=MixerEngine(),
        warnings=result.warnings,
    )
    window.show()
    return app.exec()
