"""Verwaltet den Windows-Autostart über den Registry Run-Key des aktuellen Users.

Es wird bewusst HKEY_CURRENT_USER verwendet und nicht HKEY_LOCAL_MACHINE:
so sind keine Admin-Rechte nötig und der Eintrag gilt nur für diesen User.
"""

from __future__ import annotations

import os
import sys
import winreg

from . import logger as logger_module

# Name des Registry-Wertes unter dem Run-Key
APP_REG_NAME = "IdleKeeper"
LEGACY_APP_REG_NAME = "AutoShutdownManager"

RUN_KEY_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"


def get_startup_command() -> str:
    """Baut den Befehl, den Windows beim Login ausführen soll."""
    if getattr(sys, "frozen", False):
        # Als .exe gepackt: einfach die exe selbst starten
        return f'"{sys.executable}"'

    # Entwicklungsmodus: pythonw.exe statt python.exe, damit kein
    # schwarzes Konsolenfenster beim Login aufpoppt.
    interpreter_dir = os.path.dirname(sys.executable)
    pythonw = os.path.join(interpreter_dir, "pythonw.exe")
    interpreter = pythonw if os.path.exists(pythonw) else sys.executable

    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    main_script = os.path.join(project_root, "main.py")
    return f'"{interpreter}" "{main_script}"'


def is_enabled() -> bool:
    """Prüft, ob ein Autostart-Eintrag für diese App existiert."""
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_READ
        ) as key:
            winreg.QueryValueEx(key, APP_REG_NAME)
            return True
    except FileNotFoundError:
        return False
    except OSError as e:
        logger_module.logger.error(f"Autostart-Status konnte nicht gelesen werden: {e}")
        return False


def get_registered_command() -> str | None:
    """Liefert den aktuell eingetragenen Startbefehl, oder None."""
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_READ
        ) as key:
            value, _ = winreg.QueryValueEx(key, APP_REG_NAME)
            return value
    except FileNotFoundError:
        return None
    except OSError as e:
        logger_module.logger.error(f"Autostart-Befehl konnte nicht gelesen werden: {e}")
        return None


def enable() -> bool:
    """Trägt die App in den Autostart ein. True bei Erfolg."""
    command = get_startup_command()
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_SET_VALUE
        ) as key:
            winreg.SetValueEx(key, APP_REG_NAME, 0, winreg.REG_SZ, command)
        logger_module.logger.info(f"Autostart aktiviert: {command}")
        return True
    except OSError as e:
        logger_module.logger.error(f"Autostart konnte nicht aktiviert werden: {e}")
        return False


def disable() -> bool:
    """Entfernt den Autostart-Eintrag. True bei Erfolg (auch wenn nichts da war)."""
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_SET_VALUE
        ) as key:
            winreg.DeleteValue(key, APP_REG_NAME)
        logger_module.logger.info("Autostart deaktiviert.")
        return True
    except FileNotFoundError:
        # Kein Eintrag vorhanden -> Ziel ist bereits erreicht
        return True
    except OSError as e:
        logger_module.logger.error(f"Autostart konnte nicht deaktiviert werden: {e}")
        return False


def sync(enabled: bool) -> bool:
    """Setzt den Autostart auf den gewünschten Zustand."""
    return enable() if enabled else disable()


def migrate_legacy_entry() -> bool:
    """Übernimmt einen alten AutoShutdownManager-Autostart-Eintrag nach IdleKeeper."""
    if is_enabled():
        return False
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_READ | winreg.KEY_SET_VALUE
        ) as key:
            winreg.QueryValueEx(key, LEGACY_APP_REG_NAME)
            if enable():
                try:
                    winreg.DeleteValue(key, LEGACY_APP_REG_NAME)
                except OSError:
                    pass
                logger_module.logger.info("Legacy-Autostart-Eintrag nach IdleKeeper migriert.")
                return True
    except FileNotFoundError:
        return False
    except OSError as e:
        logger_module.logger.error(f"Legacy-Autostart konnte nicht migriert werden: {e}")
    return False
