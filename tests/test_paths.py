import os
import sys
from unittest.mock import patch

from core.paths import data_path, resource_path


def test_resource_path_in_dev_uses_project_root():
    path = resource_path("assets", "icon.ico")
    assert path.endswith(os.path.join("assets", "icon.ico"))
    # Die Datei muss im Repo wirklich liegen, sonst zeigt der Pfad ins Leere
    assert os.path.exists(path)


def test_locales_exist_in_dev():
    assert os.path.exists(resource_path("locales", "de.json"))
    assert os.path.exists(resource_path("locales", "en.json"))


def test_resource_path_frozen_reads_from_meipass():
    """Gebundelte Dateien liegen im Onefile-Modus NUR in _MEIPASS."""
    with patch.object(sys, "frozen", True, create=True), patch.object(
        sys, "_MEIPASS", r"C:\Temp\_MEI123", create=True
    ):
        assert resource_path("assets", "icon.ico") == os.path.join(
            r"C:\Temp\_MEI123", "assets", "icon.ico"
        )


def test_resource_path_frozen_without_meipass_falls_back_to_exe_dir(monkeypatch):
    """Onedir-Modus kennt kein _MEIPASS, dort liegt alles neben der .exe."""
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", r"C:\Apps\IdleKeeper.exe")
    monkeypatch.delattr(sys, "_MEIPASS", raising=False)

    assert resource_path("locales") == os.path.join(r"C:\Apps", "locales")


def test_data_path_frozen_writes_next_to_exe_not_meipass():
    """settings.json im Temp-Verzeichnis waere nach dem Beenden weg."""
    with patch.object(sys, "frozen", True, create=True), patch.object(
        sys, "executable", r"C:\Apps\IdleKeeper.exe"
    ), patch.object(sys, "_MEIPASS", r"C:\Temp\_MEI123", create=True):
        result = data_path("settings.json")

    assert result == os.path.join(r"C:\Apps", "settings.json")
    assert "_MEI" not in result


def test_data_path_in_dev_stays_inside_project():
    """app.log gehoert ins Projekt, nicht eine Ebene darueber."""
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    assert data_path("app.log") == os.path.join(project_root, "app.log")


def test_resource_and_data_diverge_only_when_frozen():
    assert resource_path("x") == data_path("x")

    with patch.object(sys, "frozen", True, create=True), patch.object(
        sys, "executable", r"C:\Apps\App.exe"
    ), patch.object(sys, "_MEIPASS", r"C:\Temp\_MEI123", create=True):
        assert resource_path("x") != data_path("x")
