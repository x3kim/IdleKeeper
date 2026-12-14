from __future__ import annotations

import json
import os
from typing import Any, ClassVar

from core.paths import data_path


class ConfigManager:
    DEFAULT_SETTINGS: ClassVar[dict[str, Any]] = {
        "language": "de",
        "target_minutes": 60,
        "action": "shutdown",
        "appearance_mode": "Dark",
        "minimize_to_tray": False,  # <--- NEU: Standard ist "Aus" (Taskleiste)
        "auto_start_monitoring": False,  # Überwachung sofort beim App-Start
        "run_on_windows_startup": False,  # App mit Windows starten (Registry)
        "start_minimized": False,  # App ohne sichtbares Fenster starten
    }

    def __init__(self):
        # settings.json muss neben der .exe liegen, nicht im Temp-Verzeichnis
        self.config_path = data_path("settings.json")
        self.settings = self.DEFAULT_SETTINGS.copy()
        self.load()

    def load(self):
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.settings.update(data)
            except (OSError, json.JSONDecodeError, TypeError, ValueError) as e:
                from . import logger as logger_module

                logger_module.logger.error(f"Fehler beim Laden der Config: {e}")

    def save(self):
        try:
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(self.settings, f, indent=4)
        except (OSError, TypeError, ValueError) as e:
            from . import logger as logger_module

            logger_module.logger.error(f"Fehler beim Speichern der Config: {e}")

    def get(self, key):
        return self.settings.get(key, self.DEFAULT_SETTINGS.get(key))

    def set(self, key, value):
        self.settings[key] = value
        self.save()
