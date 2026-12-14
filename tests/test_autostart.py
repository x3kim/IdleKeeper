import sys
from unittest.mock import MagicMock, patch

import pytest

from core import autostart


# --- get_startup_command ---


def test_startup_command_frozen_uses_exe_path():
    with patch.object(sys, "frozen", True, create=True), patch.object(
        sys, "executable", r"C:\Apps\IdleKeeper.exe"
    ):
        assert autostart.get_startup_command() == r'"C:\Apps\IdleKeeper.exe"'


def test_startup_command_dev_prefers_pythonw():
    """pythonw.exe statt python.exe, sonst poppt beim Login eine Konsole auf."""
    with patch.object(sys, "executable", r"C:\Python314\python.exe"), patch(
        "os.path.exists", return_value=True
    ):
        command = autostart.get_startup_command()

    assert "pythonw.exe" in command
    assert command.endswith('main.py"')


def test_startup_command_dev_falls_back_when_no_pythonw():
    with patch.object(sys, "executable", r"C:\Python314\python.exe"), patch(
        "os.path.exists", return_value=False
    ):
        command = autostart.get_startup_command()

    assert "pythonw.exe" not in command
    assert "python.exe" in command


# --- is_enabled ---


def test_is_enabled_true_when_value_exists():
    with patch("winreg.OpenKey"), patch("winreg.QueryValueEx", return_value=("cmd", 1)):
        assert autostart.is_enabled() is True


def test_is_enabled_false_when_value_missing():
    with patch("winreg.OpenKey"), patch(
        "winreg.QueryValueEx", side_effect=FileNotFoundError
    ):
        assert autostart.is_enabled() is False


def test_is_enabled_false_when_key_missing():
    with patch("winreg.OpenKey", side_effect=FileNotFoundError):
        assert autostart.is_enabled() is False


def test_is_enabled_false_on_permission_error():
    with patch("winreg.OpenKey", side_effect=PermissionError("denied")), patch(
        "core.logger.logger"
    ) as mock_logger:
        assert autostart.is_enabled() is False
        mock_logger.error.assert_called()


# --- enable / disable ---


def test_enable_writes_expected_value():
    with patch("winreg.OpenKey"), patch("winreg.SetValueEx") as mock_set, patch(
        "core.logger.logger"
    ), patch.object(autostart, "get_startup_command", return_value='"C:\\app.exe"'):
        assert autostart.enable() is True

    args = mock_set.call_args[0]
    assert args[1] == autostart.APP_REG_NAME
    assert args[4] == '"C:\\app.exe"'


def test_enable_returns_false_on_oserror():
    with patch("winreg.OpenKey", side_effect=PermissionError("denied")), patch(
        "core.logger.logger"
    ) as mock_logger:
        assert autostart.enable() is False
        mock_logger.error.assert_called()


def test_disable_deletes_value():
    with patch("winreg.OpenKey"), patch("winreg.DeleteValue") as mock_del, patch(
        "core.logger.logger"
    ):
        assert autostart.disable() is True
        assert mock_del.call_args[0][1] == autostart.APP_REG_NAME


def test_disable_is_idempotent_when_nothing_registered():
    """Kein Eintrag vorhanden -> Ziel bereits erreicht, kein Fehler."""
    with patch("winreg.OpenKey"), patch(
        "winreg.DeleteValue", side_effect=FileNotFoundError
    ):
        assert autostart.disable() is True


def test_disable_returns_false_on_oserror():
    with patch("winreg.OpenKey", side_effect=PermissionError("denied")), patch(
        "core.logger.logger"
    ):
        assert autostart.disable() is False


# --- sync ---


@pytest.mark.parametrize("wanted,expected_call", [(True, "enable"), (False, "disable")])
def test_sync_dispatches_correctly(wanted, expected_call):
    with patch.object(autostart, expected_call, return_value=True) as mock_fn:
        assert autostart.sync(wanted) is True
        mock_fn.assert_called_once()


# --- get_registered_command ---


def test_get_registered_command_returns_value():
    with patch("winreg.OpenKey"), patch(
        "winreg.QueryValueEx", return_value=('"C:\\app.exe"', 1)
    ):
        assert autostart.get_registered_command() == '"C:\\app.exe"'


def test_get_registered_command_none_when_missing():
    with patch("winreg.OpenKey"), patch(
        "winreg.QueryValueEx", side_effect=FileNotFoundError
    ):
        assert autostart.get_registered_command() is None


# --- Registry-Konstanten (Schutz vor versehentlicher Änderung) ---


def test_uses_current_user_run_key_not_local_machine():
    """HKCU statt HKLM: kein Admin nötig, Eintrag gilt nur für diesen User."""
    import winreg as real_winreg

    captured = {}

    def fake_open(hive, path, *a, **kw):
        captured["hive"] = hive
        captured["path"] = path
        return MagicMock(__enter__=MagicMock(), __exit__=MagicMock())

    with patch("winreg.OpenKey", side_effect=fake_open), patch("winreg.QueryValueEx"):
        autostart.is_enabled()

    assert captured["hive"] == real_winreg.HKEY_CURRENT_USER
    assert captured["path"] == r"Software\Microsoft\Windows\CurrentVersion\Run"


def test_migrate_legacy_entry_skips_if_already_enabled():
    with patch.object(autostart, "is_enabled", return_value=True):
        assert autostart.migrate_legacy_entry() is False


def test_migrate_legacy_entry_migrates_old_key():
    with patch.object(autostart, "is_enabled", return_value=False), patch(
        "winreg.OpenKey"
    ), patch("winreg.QueryValueEx", return_value=(r'"C:\Old.exe"', 1)), patch.object(
        autostart, "enable", return_value=True
    ) as mock_enable, patch("winreg.DeleteValue") as mock_del, patch(
        "core.logger.logger"
    ):
        assert autostart.migrate_legacy_entry() is True
        mock_enable.assert_called_once()
        assert mock_del.call_args[0][1] == autostart.LEGACY_APP_REG_NAME
