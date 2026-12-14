import winsound

import customtkinter as ctk

from core import logger as logger_module
from core.localization import LocalizationManager
from core.monitor import IdleMonitor
from ui import icons, theme
from ui.components.progress_ring import ProgressRing

# Ab hier wird der Countdown rot und der Warnton wiederholt.
CRITICAL_SECONDS = 10
BEEP_AT = (30, 10, 5, 4, 3, 2, 1)


class WarningDialog(ctk.CTkToplevel):
    def __init__(
        self,
        parent,
        idle_monitor: IdleMonitor,
        loc: LocalizationManager,
        action_callback,
    ):
        super().__init__(parent)

        self.idle_monitor = idle_monitor
        self.loc = loc
        self.action_callback = action_callback
        self.parent = parent

        self.total_seconds = 60.0
        self.remaining_seconds = 60

        self._setup_window()
        self._build_widgets()

        self.play_sound()
        self.check_loop()

    def _setup_window(self):
        width, height = 430, 420
        self.title(self.loc.get("WARN_TITLE"))
        self.resizable(False, False)
        self.attributes("-topmost", True)
        self.overrideredirect(True)

        x = (self.winfo_screenwidth() // 2) - (width // 2)
        y = (self.winfo_screenheight() // 2) - (height // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

        self.configure(fg_color=theme.WINDOW_BG)
        self.grab_set()

    def _build_widgets(self):
        self.card = ctk.CTkFrame(
            self,
            corner_radius=16,
            fg_color=theme.CARD_BG,
            border_width=2,
            border_color=theme.ACCENT,
        )
        self.card.pack(fill="both", expand=True, padx=4, pady=4)

        badge = ctk.CTkFrame(
            self.card,
            corner_radius=999,
            fg_color=theme.ACCENT_SOFT,
        )
        badge.pack(pady=(18, 8))

        paw_icon = icons.get_ctk_icon("paw", theme.ACCENT_PINK, size=14)
        ctk.CTkLabel(badge, text="", image=paw_icon).pack(
            side="left", padx=(10, 5), pady=4
        )
        ctk.CTkLabel(
            badge,
            text=self.loc.get("APP_TITLE"),
            font=theme.FONT_BADGE,
            text_color=theme.ACCENT_PINK,
        ).pack(side="left", padx=(0, 10), pady=4)

        self.lbl_title = ctk.CTkLabel(
            self.card,
            text=self.loc.get("WARN_TITLE"),
            font=(theme.FONT_FAMILY, 19, "bold"),
            text_color=theme.TEXT_STRONG,
            wraplength=380,
        )
        self.lbl_title.pack(pady=(2, 4))

        self.lbl_info = ctk.CTkLabel(
            self.card,
            text=self.loc.get("WARN_INFO"),
            font=theme.FONT_BODY,
            text_color=theme.TEXT_MUTED,
        )
        self.lbl_info.pack(pady=(0, 12))

        self.ring = ProgressRing(self.card, size=176, thickness=11)
        self.ring.pack()
        self.ring.set_text(str(self.remaining_seconds), "s")
        self.ring.set_progress(1.0, theme.ACCENT)

        cancel_icon = icons.get_ctk_icon("power", theme.TEXT_ON_ACCENT, size=16)
        self.btn_cancel = ctk.CTkButton(
            self.card,
            text=self.loc.get("WARN_CANCEL"),
            image=cancel_icon,
            compound="left",
            font=theme.FONT_BUTTON,
            height=44,
            corner_radius=12,
            fg_color=theme.ACCENT,
            hover_color=theme.ACCENT_HOVER,
            text_color=theme.TEXT_ON_ACCENT,
            command=self.close_dialog,
        )
        self.btn_cancel.pack(pady=(16, 20), padx=32, fill="x")

    def play_sound(self):
        try:
            winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
        except RuntimeError as e:
            logger_module.logger.debug(f"Warnton konnte nicht abgespielt werden: {e}")

    def check_loop(self):
        # 1. User wieder aktiv -> Abbruch
        if self.idle_monitor.get_idle_seconds() < 1.0:
            self.close_dialog()
            return

        # 2. Zeit abgelaufen -> Aktion ausführen
        if self.remaining_seconds <= 0:
            self.action_callback()
            self.destroy()
            return

        if self.remaining_seconds in BEEP_AT:
            self.play_sound()

        is_critical = self.remaining_seconds <= CRITICAL_SECONDS
        color = theme.DANGER if is_critical else theme.ACCENT
        self.card.configure(border_color=theme.DANGER if is_critical else theme.ACCENT)
        if is_critical:
            self.lbl_title.configure(text_color=theme.DANGER)

        self.ring.set_text(str(self.remaining_seconds), "s")
        self.ring.set_progress(self.remaining_seconds / self.total_seconds, color)

        self.remaining_seconds -= 1
        self.after(1000, self.check_loop)

    def close_dialog(self):
        self.parent.warning_active = False
        self.destroy()
