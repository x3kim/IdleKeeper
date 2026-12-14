# Changelog

All notable changes to this project will be documented in this file.
Format based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
versioning follows [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

## [3.0.0] - 2026-12-14
### Added
- **IdleKeeper Rebrand & Cozy Night Theme**: Full visual overhaul with `#100D20` / `#1B1630` Cozy Night palette, `#A855F7` purple & `#EC70C9` pink accents, and matching Cozy Dawn light mode
- **Hero Artwork Panel (`HeroTimerCard`)**: Integrated `hero_room_cat.png` with rounded corners and live glowing gradient progress ring positioned inside the circular night window
- **Vector Icon System (`ui/icons.py`)**: Crisp dynamically tinted icons (`power`, `restart`, `sleep`, `hibernate`, `gear`, `paw`, `moon`, `sparkles`) across header, action pills, cards, and buttons
- **Custom App Icon**: High-resolution multi-size `assets/icon.ico` and rounded `assets/app_icon.png` for window title bar, taskbar, and system tray
- **Seamless Autostart Migration**: Automatically migrates legacy `AutoShutdownManager` HKCU `Run` registry entries to `IdleKeeper`

### Changed
- Renamed executable output and branding to `IdleKeeper` (`IdleKeeper.exe`, `pyproject.toml`, `build.spec`, locales, tray)
- Redesigned action selector as icon + text pill buttons and modernized the 60-second `WarningDialog` with glowing gradient ring

## [2.1.0] - 2026-07-16
### Added
- **Start monitoring automatically**: monitoring begins when the app opens, no
  need to press START (requested by a user on GitHub)
- **Start with Windows**: registers the app under the current user's `Run` key
  (`HKEY_CURRENT_USER`), so no administrator rights are required and other
  accounts are unaffected
- **Start minimized**: opens without a visible window, which makes the three
  options above usable together as a background service
- Circular progress ring replacing the progress bar, drawn on a canvas since
  CustomTkinter has no such widget
- `core/paths.py` separating bundled read-only files from writable ones
- Tests for autostart, config defaults, path resolution and trigger logic
  (42 total, up from 3)

### Changed
- Settings grouped into labelled cards; action picker is now a segmented button
- Colours centralised in `ui/theme.py` and checked against CustomTkinter's window
  background. The previous values were unusable: cards sat at 1.07:1 against the
  background in light mode and 1.01:1 in dark, and the status green reached only
  1.91:1 on light
- Tray menu follows the selected language instead of showing both at once

### Fixed
- `assets/icon.ico` was looked up next to the .exe, where PyInstaller's onefile
  build never puts it. The tray icon therefore always fell back to the square
  drawn with ImageDraw, and the window icon was silently skipped
- `app.log` was written one directory above the project in development, and to
  the working directory when frozen
- The warning dialog re-opened roughly once a minute when the power action failed
  silently (common with hibernate). It now waits for user activity before arming
  again
- The countdown dialog compared against 60 seconds while starting at 60, so its
  colour threshold never applied and the ring was always red. It now turns red at
  ten seconds
- `settings.json` was tracked despite being listed in `.gitignore`, so every
  personal setting change showed up as a repository change
- Two `.gitignore` patterns carried trailing comments and therefore matched
  nothing; `#` only starts a comment at the beginning of a line

## [2.0.0] - 2026-04-01
### Added
- System tray icon with minimize-to-tray support
- Automatic EXE build and GitHub Release via CI/CD (PyInstaller + GitHub Actions)
- `requirements.txt`, `pyproject.toml`, `build.spec` for reproducible builds
- Ruff linting enforced in CI
- Automated tests with pytest
- MIT License

### Changed
- Icon generation improved (PIL ImageDraw fallback when no `icon.ico` present)
- Idle monitoring enhanced with keep-awake mode (`SetThreadExecutionState`)

### Fixed
- Ruff linting errors (indentation, unused variables, bare excepts)
- `test_get_idle_seconds`: removed invalid `ctypes.byref` side_effect

## [1.0.0] - 2026-01-29
### Added
- Core idle monitoring (`IdleMonitor`) with configurable threshold
- Shutdown, restart, hibernate, and sleep actions
- CustomTkinter UI with dark mode support
- German/English localization
- Configurable settings persistence (`settings.json`)
- Warning dialog before executing power action
