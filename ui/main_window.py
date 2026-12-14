from __future__ import annotations

import os
import sys

import customtkinter as ctk

from core import autostart
from core.config import ConfigManager
from core.localization import LocalizationManager
from core.monitor import IdleMonitor
from core.paths import resource_path
from core.tray import SystemTrayIcon
from ui import icons, theme
from ui.components.hero_timer import HeroTimerCard
from ui.warning_dialog import WarningDialog

# So lange vor dem Limit erscheint der Warndialog.
WARNING_LEAD_SECONDS = 60

# Unter diesem Idle-Wert gilt der Nutzer als gerade aktiv gewesen.
ACTIVE_THRESHOLD_SECONDS = 1.0

TIME_PRESETS = [("30 min", 30), ("1 h", 60), ("2 h", 120), ("4 h", 240)]


def evaluate_trigger(idle_sec: float, limit_sec: int, action_fired: bool):
    """Entscheidet, ob gewarnt wird und ob neu scharf geschaltet werden darf.

    Nach dem Auslösen wird erst wieder scharf geschaltet, wenn der Nutzer
    wirklich aktiv war. Ohne diese Sperre baut eine fehlgeschlagene Aktion
    -- etwa `shutdown /h` bei in Windows deaktiviertem Ruhezustand -- sofort
    den nächsten Dialog, weil die Idle-Zeit ja hoch bleibt. Das Ergebnis
    wären endlos neue Warnfenster im Minutentakt.

    Gibt (warnen, action_fired) zurück.
    """
    if idle_sec < ACTIVE_THRESHOLD_SECONDS:
        action_fired = False

    warn = idle_sec >= limit_sec - WARNING_LEAD_SECONDS and not action_fired
    return warn, action_fired


class MainWindow(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Services
        self.config = ConfigManager()
        self.monitor = IdleMonitor()
        self.loc = LocalizationManager(self.config.get("language"))

        self.appearance_mode = self.config.get("appearance_mode")
        ctk.set_appearance_mode(self.appearance_mode)

        self.is_monitoring = False
        self.warning_active = False
        self.action_fired = False
        self.is_minimized = False
        self.target_minutes = int(self.config.get("target_minutes"))
        self.minimize_to_tray_active = bool(self.config.get("minimize_to_tray"))

        self.setup_window()
        self.setup_widgets()
        self.update_ui_texts()

        # --- TRAY ICON ---
        self.tray = SystemTrayIcon(self, "IdleKeeper", self.loc)
        self.tray.run()

        # --- EVENT HANDLING ---
        # "X" Button -> Beendet die App komplett (Standard)
        self.protocol("WM_DELETE_WINDOW", self.quit_app)

        # <Unmap> feuert, wenn das Fenster unsichtbar wird (Minimieren oder
        # Desktop-Wechsel), <Map> wenn es wieder sichtbar wird.
        self.bind("<Unmap>", self.on_window_minimize)
        self.bind("<Map>", self.on_window_restore)

        self.apply_startup_behaviour()
        self.main_loop()

    def setup_window(self):
        self.title("IdleKeeper v3.0")
        self.geometry("630x815")
        self.minsize(610, 790)
        ctk.set_default_color_theme("blue")
        self.configure(fg_color=theme.WINDOW_BG)

        icon_path = resource_path("assets", "icon.ico")
        if os.path.exists(icon_path):
            self.iconbitmap(icon_path)

    # ------------------------------------------------------------------
    # Aufbau
    # ------------------------------------------------------------------

    def setup_widgets(self):
        self.grid_columnconfigure(0, weight=1)

        self._build_header()
        self._build_hero()
        self._build_action_card()
        self._build_time_card()
        self._build_automation_card()
        self._build_footer()

    def _card(self, title_key: str, icon_name: str, icon_color):
        """Erzeugt eine abgerundete Karte mit Icon-Überschrift."""
        card = ctk.CTkFrame(
            self,
            corner_radius=theme.CORNER_RADIUS,
            fg_color=theme.CARD_BG,
            border_width=1,
            border_color=theme.CARD_BORDER,
        )
        card.pack(pady=4, padx=20, fill="x")

        header_row = ctk.CTkFrame(card, fg_color="transparent")
        header_row.pack(pady=(9, 5), padx=14, fill="x")

        icon_img = icons.get_ctk_icon(icon_name, icon_color, size=15)
        lbl_icon = ctk.CTkLabel(header_row, text="", image=icon_img)
        lbl_icon.pack(side="left", padx=(0, 6))

        label = ctk.CTkLabel(
            header_row,
            text=title_key,
            font=theme.FONT_CARD_LABEL,
            text_color=theme.TEXT_MUTED,
            anchor="w",
        )
        label.pack(side="left", fill="x")
        return card, label

    def _build_header(self):
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(pady=(10, 4), padx=20, fill="x")

        # Links: App-Logo + IdleKeeper + v2.0 Badge + Untertitel
        brand_row = ctk.CTkFrame(header, fg_color="transparent")
        brand_row.pack(side="left", fill="y")

        logo_img = icons.get_app_logo(36)
        if logo_img is not None:
            logo_lbl = ctk.CTkLabel(brand_row, text="", image=logo_img)
            logo_lbl.pack(side="left", padx=(0, 10))
        else:
            paw_img = icons.get_ctk_icon("paw", theme.ACCENT_PINK, size=24)
            logo_lbl = ctk.CTkLabel(brand_row, text="", image=paw_img)
            logo_lbl.pack(side="left", padx=(0, 10))

        title_stack = ctk.CTkFrame(brand_row, fg_color="transparent")
        title_stack.pack(side="left")

        title_line = ctk.CTkFrame(title_stack, fg_color="transparent")
        title_line.pack(anchor="w")

        self.lbl_head = ctk.CTkLabel(
            title_line,
            text="IdleKeeper",
            font=theme.FONT_TITLE,
            text_color=theme.TEXT_STRONG,
            anchor="w",
        )
        self.lbl_head.pack(side="left")

        version_pill = ctk.CTkLabel(
            title_line,
            text="v3.0",
            font=theme.FONT_BADGE,
            text_color=theme.ACCENT_PINK,
            fg_color=theme.ACCENT_SOFT,
            corner_radius=6,
            padx=7,
            pady=1,
        )
        version_pill.pack(side="left", padx=(8, 0), pady=(2, 0))

        self.lbl_sub = ctk.CTkLabel(
            title_stack,
            text="SUBTITLE",
            font=theme.FONT_SUB,
            text_color=theme.TEXT_MUTED,
            anchor="w",
        )
        self.lbl_sub.pack(anchor="w")

        # Rechts: Dark-Mode Switch + Sprachauswahl
        controls = ctk.CTkFrame(header, fg_color="transparent")
        controls.pack(side="right", anchor="n", pady=(2, 0))

        self.combo_lang = ctk.CTkOptionMenu(
            controls,
            values=["Deutsch", "English"],
            command=self.change_language,
            width=104,
            height=28,
            corner_radius=8,
            font=theme.FONT_BODY,
            fg_color=theme.PILL_BG,
            text_color=theme.TEXT_STRONG,
            button_color=theme.ACCENT,
            button_hover_color=theme.ACCENT_HOVER,
            dropdown_fg_color=theme.CARD_BG,
            dropdown_text_color=theme.TEXT_STRONG,
            dropdown_hover_color=theme.SURFACE_HOVER,
        )
        self.combo_lang.set(
            "Deutsch" if self.config.get("language") == "de" else "English"
        )
        self.combo_lang.pack(side="right")

        moon_img = icons.get_ctk_icon("moon", theme.ACCENT_PINK, size=14)
        self.lbl_moon_icon = ctk.CTkLabel(controls, text="", image=moon_img)

        self.switch_dark = ctk.CTkSwitch(
            controls,
            text="Dark",
            command=self.toggle_appearance,
            font=theme.FONT_BODY,
            text_color=theme.TEXT_MUTED,
            progress_color=theme.ACCENT,
            button_color=theme.TEXT_STRONG,
            button_hover_color=theme.ACCENT_PINK,
            width=40,
        )
        if self.appearance_mode == "Dark":
            self.switch_dark.select()
        else:
            self.switch_dark.deselect()
        self.switch_dark.pack(side="right", padx=(4, 12))
        self.lbl_moon_icon.pack(side="right", padx=(0, 2))

    def _build_hero(self):
        hero_wrap = ctk.CTkFrame(self, fg_color="transparent")
        hero_wrap.pack(pady=(2, 2), padx=20)

        self.ring = HeroTimerCard(hero_wrap, width=590, height=256)
        self.ring.pack()

        # Kompakte Status-Pille direkt unter dem Hero-Panel
        self.status_pill = ctk.CTkFrame(
            self,
            corner_radius=13,
            fg_color=theme.CARD_BG,
            border_width=1,
            border_color=theme.CARD_BORDER,
        )
        self.status_pill.pack(pady=(3, 3))

        self.lbl_status_dot = ctk.CTkLabel(
            self.status_pill,
            text="●",
            font=(theme.FONT_FAMILY, 11),
            text_color=theme.TEXT_MUTED,
        )
        self.lbl_status_dot.pack(side="left", padx=(12, 5), pady=3)

        self.lbl_status = ctk.CTkLabel(
            self.status_pill,
            text="Status",
            font=theme.FONT_BODY_BOLD,
            text_color=theme.TEXT_MUTED,
        )
        self.lbl_status.pack(side="left", padx=(0, 12), pady=3)

    def _build_action_card(self):
        card, self.lbl_action = self._card("Action", "sparkles", theme.ACCENT_PINK)

        self.action_keys = ["shutdown", "restart", "sleep", "hibernate"]
        self.action_map = {
            "shutdown": "ACTION_SHUTDOWN",
            "restart": "ACTION_RESTART",
            "sleep": "ACTION_SLEEP",
            "hibernate": "ACTION_HIBERNATE",
        }
        self.action_icon_names = {
            "shutdown": "power",
            "restart": "restart",
            "sleep": "sleep",
            "hibernate": "hibernate",
        }

        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(pady=(0, 10), padx=14, fill="x")

        self.action_buttons: dict[str, ctk.CTkButton] = {}
        for idx, key in enumerate(self.action_keys):
            row.grid_columnconfigure(idx, weight=1, uniform="action")
            btn = ctk.CTkButton(
                row,
                text="",
                height=36,
                corner_radius=theme.PILL_RADIUS,
                font=theme.FONT_ACTION_BTN,
                compound="left",
                command=lambda k=key: self.select_action(k),
            )
            pad_left = 0 if idx == 0 else 3
            pad_right = 0 if idx == len(self.action_keys) - 1 else 3
            btn.grid(row=0, column=idx, padx=(pad_left, pad_right), sticky="ew")
            self.action_buttons[key] = btn

        self._refresh_action_buttons()

    def _build_time_card(self):
        card, self.lbl_time = self._card("Limit", "moon", theme.ACCENT)

        presets = ctk.CTkFrame(card, fg_color="transparent")
        presets.pack(pady=(0, 8), padx=14, fill="x")

        self.preset_buttons: list[tuple[int, ctk.CTkButton]] = []
        for i, (label, minutes) in enumerate(TIME_PRESETS):
            presets.grid_columnconfigure(i, weight=1)
            btn = ctk.CTkButton(
                presets,
                text=label,
                height=30,
                corner_radius=8,
                border_width=1,
                font=theme.FONT_BODY_BOLD,
                command=lambda m=minutes: self.set_time(m),
            )
            pad_left = 0 if i == 0 else 4
            pad_right = 0 if i == len(TIME_PRESETS) - 1 else 4
            btn.grid(row=0, column=i, padx=(pad_left, pad_right), sticky="ew")
            self.preset_buttons.append((minutes, btn))

        self._refresh_preset_buttons()

        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=14, pady=(0, 10))

        self.slider = ctk.CTkSlider(
            row,
            from_=1,
            to=480,
            number_of_steps=479,
            command=self.on_slider,
            fg_color=theme.SURFACE_SUBTLE,
            progress_color=theme.ACCENT,
            button_color=theme.ACCENT_PINK,
            button_hover_color=theme.ACCENT,
        )
        self.slider.set(self.target_minutes)
        self.slider.pack(side="left", fill="x", expand=True, padx=(0, 12))

        entry_wrap = ctk.CTkFrame(
            row,
            fg_color=theme.SURFACE_SUBTLE,
            border_width=1,
            border_color=theme.CARD_BORDER,
            corner_radius=8,
        )
        entry_wrap.pack(side="right")

        self.entry_time = ctk.CTkEntry(
            entry_wrap,
            width=48,
            height=28,
            justify="center",
            font=theme.FONT_BODY_BOLD,
            fg_color="transparent",
            border_width=0,
            text_color=theme.TEXT_STRONG,
        )
        self.entry_time.insert(0, str(self.target_minutes))
        self.entry_time.pack(side="left", padx=(4, 0), pady=2)
        self.entry_time.bind("<Return>", self.on_entry_enter)
        self.entry_time.bind("<FocusOut>", self.on_entry_enter)

        ctk.CTkLabel(
            entry_wrap,
            text="min",
            font=theme.FONT_SUB,
            text_color=theme.TEXT_MUTED,
        ).pack(side="left", padx=(0, 8))

    def _build_automation_card(self):
        card, self.lbl_automation = self._card("Automation", "gear", theme.TEXT_MUTED)

        grid = ctk.CTkFrame(card, fg_color="transparent")
        grid.pack(fill="x", padx=14, pady=(0, 10))
        grid.grid_columnconfigure(0, weight=1)
        grid.grid_columnconfigure(1, weight=1)

        def make_check(row, col, command):
            box = ctk.CTkCheckBox(
                grid,
                text="",
                command=command,
                font=theme.FONT_BODY,
                text_color=theme.TEXT_STRONG,
                fg_color=theme.ACCENT,
                hover_color=theme.ACCENT_HOVER,
                border_color=theme.CARD_BORDER,
                checkbox_width=20,
                checkbox_height=20,
                corner_radius=6,
            )
            box.grid(row=row, column=col, sticky="w", pady=4, padx=(0, 8))
            return box

        self.chk_auto_monitor = make_check(0, 0, self.toggle_auto_start_monitoring)
        self.chk_startup = make_check(0, 1, self.toggle_run_on_startup)
        self.chk_start_min = make_check(1, 0, self.toggle_start_minimized)
        self.chk_tray = make_check(1, 1, self.toggle_tray_setting)

        self._set_check(self.chk_auto_monitor, self.config.get("auto_start_monitoring"))
        self._set_check(self.chk_start_min, self.config.get("start_minimized"))
        self._set_check(self.chk_tray, self.minimize_to_tray_active)

        # Die Registry ist die Wahrheit, nicht die settings.json: der User kann
        # den Eintrag jederzeit über msconfig/Task-Manager entfernt haben.
        self.sync_startup_state()

    def _build_footer(self):
        self._icon_start = icons.get_ctk_icon("paw", theme.TEXT_ON_ACCENT, size=18)
        self._icon_stop = icons.get_ctk_icon("power", theme.TEXT_ON_ACCENT, size=18)

        self.btn_toggle = ctk.CTkButton(
            self,
            text="START",
            image=self._icon_start,
            compound="left",
            command=self.toggle_monitoring,
            height=46,
            corner_radius=12,
            font=theme.FONT_BUTTON,
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_HOVER,
            text_color=theme.TEXT_ON_ACCENT,
        )
        self.btn_toggle.pack(pady=(6, 14), padx=20, fill="x")

    @staticmethod
    def _set_check(box, value):
        if value:
            box.select()
        else:
            box.deselect()

    def _refresh_action_buttons(self):
        selected = self.config.get("action")
        for key, btn in self.action_buttons.items():
            is_selected = key == selected
            icon_name = self.action_icon_names[key]
            if is_selected:
                icon = icons.get_ctk_icon(icon_name, theme.TEXT_ON_ACCENT, size=15)
                btn.configure(
                    image=icon,
                    fg_color=theme.ACCENT,
                    hover_color=theme.ACCENT_HOVER,
                    text_color=theme.TEXT_ON_ACCENT,
                    text_color_disabled=theme.TEXT_ON_ACCENT,
                    border_width=0,
                )
            else:
                icon = icons.get_ctk_icon(icon_name, theme.TEXT_MUTED, size=15)
                btn.configure(
                    image=icon,
                    fg_color=theme.SURFACE_SUBTLE,
                    hover_color=theme.SURFACE_HOVER,
                    text_color=theme.TEXT_STRONG,
                    text_color_disabled=theme.TEXT_MUTED,
                    border_width=1,
                    border_color=theme.CARD_BORDER,
                )

    def _refresh_preset_buttons(self):
        for minutes, btn in self.preset_buttons:
            is_selected = self.target_minutes == minutes
            if is_selected:
                btn.configure(
                    fg_color=theme.ACCENT_SOFT,
                    border_color=theme.ACCENT,
                    text_color=theme.ACCENT,
                    hover_color=theme.ACCENT_SOFT,
                )
            else:
                btn.configure(
                    fg_color=theme.SURFACE_SUBTLE,
                    border_color=theme.CARD_BORDER,
                    text_color=theme.TEXT_STRONG,
                    hover_color=theme.SURFACE_HOVER,
                )

    # ------------------------------------------------------------------
    # Start-Verhalten
    # ------------------------------------------------------------------

    def sync_startup_state(self):
        """Gleicht Checkbox und settings.json mit dem echten Registry-Zustand ab."""
        autostart.migrate_legacy_entry()
        registered = autostart.is_enabled()
        self._set_check(self.chk_startup, registered)
        if bool(self.config.get("run_on_windows_startup")) != registered:
            self.config.set("run_on_windows_startup", registered)

        # Falls die .exe verschoben wurde, zeigt der alte Eintrag ins Leere.
        if registered:
            expected = autostart.get_startup_command()
            if autostart.get_registered_command() != expected:
                autostart.enable()

    def apply_startup_behaviour(self):
        """Wendet 'Überwachung automatisch starten' und 'Minimiert starten' an."""
        if self.config.get("auto_start_monitoring"):
            self.set_monitoring(True)

        if self.config.get("start_minimized"):
            if self.minimize_to_tray_active:
                self.withdraw()
            else:
                self.iconify()
            self.is_minimized = True

    # ------------------------------------------------------------------
    # Fenster-Logik
    # ------------------------------------------------------------------

    def toggle_tray_setting(self):
        self.minimize_to_tray_active = bool(self.chk_tray.get())
        self.config.set("minimize_to_tray", self.minimize_to_tray_active)

    def toggle_auto_start_monitoring(self):
        self.config.set("auto_start_monitoring", bool(self.chk_auto_monitor.get()))

    def toggle_start_minimized(self):
        self.config.set("start_minimized", bool(self.chk_start_min.get()))

    def toggle_run_on_startup(self):
        wanted = bool(self.chk_startup.get())
        if autostart.sync(wanted):
            self.config.set("run_on_windows_startup", wanted)
        else:
            # Registry-Zugriff fehlgeschlagen -> Checkbox zurücksetzen, damit
            # die UI keinen Zustand behauptet, den es nicht gibt.
            self._set_check(self.chk_startup, not wanted)
            self.show_startup_error()

    def show_startup_error(self):
        from tkinter import messagebox

        messagebox.showerror(
            self.loc.get("ERR_STARTUP_TITLE"), self.loc.get("ERR_STARTUP_MSG")
        )

    def on_window_minimize(self, event):
        """Feuert bei Fensterstatus-Änderungen (z.B. Minimieren)."""
        if event.widget == self and self.state() == "iconic":
            self.is_minimized = True
            if self.minimize_to_tray_active:
                self.withdraw()  # Aus Taskleiste entfernen
                if self.is_monitoring:
                    self.tray.show_notification(
                        self.loc.get("TRAY_BG_TITLE"), self.loc.get("TRAY_BG_MSG")
                    )

    def on_window_restore(self, event):
        if event.widget == self and self.state() == "normal":
            self.is_minimized = False

    def show_window(self):
        """Aufruf durch Tray-Icon 'Öffnen'."""
        self.deiconify()
        self.state("normal")
        self.lift()
        self.attributes("-topmost", True)
        self.attributes("-topmost", False)

    def quit_app(self):
        """X-Button oder Tray-Beenden."""
        self.monitor.set_keep_awake(False)
        # Tray-Icon stoppen, sonst läuft der Prozess weiter
        if hasattr(self, "tray") and self.tray.icon:
            self.tray.icon.stop()
        self.destroy()
        sys.exit(0)

    # ------------------------------------------------------------------
    # UI-Logik
    # ------------------------------------------------------------------

    def toggle_appearance(self):
        new_mode = "Dark" if self.switch_dark.get() == 1 else "Light"
        self.appearance_mode = new_mode
        ctk.set_appearance_mode(new_mode)
        self.config.set("appearance_mode", new_mode)

    def change_language(self, choice):
        lang_code = "de" if choice == "Deutsch" else "en"
        self.loc.set_language(lang_code)
        self.config.set("language", lang_code)
        self.update_ui_texts()

    def select_action(self, key: str):
        if self.is_monitoring:
            return
        self.config.set("action", key)
        self._refresh_action_buttons()

    def update_ui_texts(self):
        self.lbl_head.configure(text=self.loc.get("APP_TITLE"))
        self.lbl_sub.configure(text=self.loc.get("HEADER_SUB"))
        self.lbl_action.configure(text=self.loc.get("LBL_ACTION"))
        self.lbl_time.configure(text=self.loc.get("LBL_LIMIT"))
        self.lbl_automation.configure(text=self.loc.get("LBL_AUTOMATION"))
        self.switch_dark.configure(text=self.loc.get("LBL_DARKMODE"))

        self.chk_auto_monitor.configure(text=self.loc.get("LBL_AUTO_START_MONITORING"))
        self.chk_startup.configure(text=self.loc.get("LBL_RUN_ON_STARTUP"))
        self.chk_start_min.configure(text=self.loc.get("LBL_START_MINIMIZED"))
        self.chk_tray.configure(text=self.loc.get("LBL_MINIMIZE_TRAY"))

        for key, btn in self.action_buttons.items():
            btn.configure(text=self.loc.get(self.action_map[key]))
        self._refresh_action_buttons()

        if hasattr(self, "tray"):
            self.tray.refresh_menu()

        if self.is_monitoring:
            self.lbl_status_dot.configure(text_color=theme.SUCCESS)
            self.lbl_status.configure(
                text=self.loc.get("STATUS_ACTIVE"), text_color=theme.SUCCESS
            )
            self.status_pill.configure(border_color=theme.SUCCESS)
            self.btn_toggle.configure(
                text=self.loc.get("BTN_STOP"), image=self._icon_stop
            )
        else:
            self.lbl_status_dot.configure(text_color=theme.TEXT_MUTED)
            self.lbl_status.configure(
                text=self.loc.get("STATUS_INACTIVE"), text_color=theme.TEXT_MUTED
            )
            self.status_pill.configure(border_color=theme.CARD_BORDER)
            self.btn_toggle.configure(
                text=self.loc.get("BTN_START"), image=self._icon_start
            )
            self.ring.set_text("--:--", self.loc.get("RING_WAITING"))
            self.ring.reset()

    def set_time(self, minutes):
        if self.is_monitoring:
            return
        self.target_minutes = int(minutes)
        self.slider.set(self.target_minutes)
        self.entry_time.delete(0, "end")
        self.entry_time.insert(0, str(self.target_minutes))
        self.config.set("target_minutes", self.target_minutes)
        self._refresh_preset_buttons()

    def on_slider(self, value):
        val = int(value)
        self.target_minutes = val
        if self.focus_get() != self.entry_time:
            self.entry_time.delete(0, "end")
            self.entry_time.insert(0, str(val))
        self.config.set("target_minutes", self.target_minutes)
        self._refresh_preset_buttons()

    def on_entry_enter(self, event=None):
        try:
            val = int(self.entry_time.get())
            val = max(1, min(480, val))
            self.set_time(val)
            self.focus_set()
        except ValueError:
            self.set_time(self.target_minutes)

    def toggle_monitoring(self):
        self.set_monitoring(not self.is_monitoring)

    def set_monitoring(self, enabled: bool):
        self.is_monitoring = enabled
        self.monitor.set_keep_awake(enabled)

        state = "disabled" if enabled else "normal"
        self.slider.configure(state=state)
        self.entry_time.configure(state=state)
        for btn in self.action_buttons.values():
            btn.configure(state=state)
        for _, btn in self.preset_buttons:
            btn.configure(state=state)

        if enabled:
            self.btn_toggle.configure(
                fg_color=theme.DANGER, hover_color=theme.DANGER_HOVER
            )
        else:
            self.btn_toggle.configure(
                fg_color=theme.ACCENT, hover_color=theme.ACCENT_HOVER
            )
        self.update_ui_texts()

    # ------------------------------------------------------------------
    # Haupt-Loop
    # ------------------------------------------------------------------

    def main_loop(self):
        if self.is_monitoring and not self.warning_active:
            idle_sec = self.monitor.get_idle_seconds()
            limit_sec = self.target_minutes * 60

            curr_m, curr_s = divmod(int(idle_sec), 60)
            lim_m = limit_sec // 60

            self.ring.set_text(
                f"{curr_m:02d}:{curr_s:02d}",
                f"{self.loc.get('RING_IDLE_SUB')} / {lim_m:02d}:00",
            )

            if limit_sec > 0:
                progress = min(idle_sec / limit_sec, 1.0)
                color = theme.DANGER if progress > 0.9 else theme.ACCENT
                self.ring.set_progress(progress, color)

            warn, self.action_fired = evaluate_trigger(
                idle_sec, limit_sec, self.action_fired
            )

            if warn:
                self.warning_active = True
                self.deiconify()
                self.state("normal")  # Falls minimiert, hochholen
                self.lift()
                WarningDialog(self, self.monitor, self.loc, self.on_warning_action)

        self.after(1000, self.main_loop)

    def on_warning_action(self):
        action = self.config.get("action")
        self.monitor.execute_action(action)
        self.warning_active = False
        # Gesperrt bis der Nutzer wieder aktiv war, siehe evaluate_trigger()
        self.action_fired = True
