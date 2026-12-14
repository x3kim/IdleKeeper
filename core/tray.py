import os
import threading

import pystray
from PIL import Image, ImageDraw

from core.paths import resource_path


class SystemTrayIcon:
    def __init__(self, app, window_title="IdleKeeper", loc=None):
        self.app = app
        self.title = window_title
        self.loc = loc
        self.icon = None
        self.thread = None

    def _text(self, key, fallback):
        return self.loc.get(key) if self.loc else fallback

    def _build_menu(self):
        return pystray.Menu(
            pystray.MenuItem(
                self._text("TRAY_OPEN", "Open"), self.on_open_click, default=True
            ),
            pystray.MenuItem(self._text("TRAY_EXIT", "Exit"), self.on_exit_click),
        )

    def refresh_menu(self):
        """Baut das Menü neu, z.B. nach einem Sprachwechsel."""
        if self.icon:
            self.icon.menu = self._build_menu()
            self.icon.update_menu()

    def create_image(self):
        """Lädt das Icon oder erstellt ein Ersatzbild, falls keines da ist."""
        for rel in (("assets", "app_icon.png"), ("assets", "icon.ico")):
            icon_path = resource_path(*rel)
            if os.path.exists(icon_path):
                return Image.open(icon_path)

        # Fallback: Cozy Night Purple/Pink Quadrat
        width = 64
        height = 64
        color1 = "#1B1630"
        color2 = "#A855F7"
        image = Image.new("RGB", (width, height), color1)
        dc = ImageDraw.Draw(image)
        dc.rectangle((width // 2, 0, width, height // 2), fill=color2)
        dc.rectangle((0, height // 2, width // 2, height), fill="#EC70C9")
        return image

    def on_open_click(self, icon, item):
        """Wird aufgerufen, wenn man im Tray auf 'Öffnen' klickt."""
        # Thread-sicheres Wiederherstellen des Fensters
        self.app.after(0, self.app.show_window)

    def on_exit_click(self, icon, item):
        """Wird aufgerufen, wenn man im Tray auf 'Beenden' klickt."""
        self.icon.stop()  # Tray Icon stoppen
        self.app.after(0, self.app.quit_app)  # App komplett beenden

    def run(self):
        """Startet das Icon in einem eigenen Thread."""
        image = self.create_image()
        self.icon = pystray.Icon(
            "idlekeeper", image, self.title, self._build_menu()
        )

        # Starten im Hintergrund-Thread, damit die GUI nicht einfriert
        self.thread = threading.Thread(target=self.icon.run)
        self.thread.daemon = True
        self.thread.start()

    def show_notification(self, title, message):
        """Zeigt eine Windows-Benachrichtigung an (optional)."""
        if self.icon:
            self.icon.notify(message, title)
