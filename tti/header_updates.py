"""Session-wide release information, displayed for the current mission only."""
from queue import Empty, SimpleQueue
from threading import Thread

from PySide6.QtCore import Qt, QSize, QTimer, QEvent, QObject
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from tti import mission_releases
from tti.compatibility import VERSION, version_key
from tti.update_ui import AUTO, SKIP, show_updates
from tti.welcome import MISSIONS

AUTO_MISSIONS = 'updates/checkOpenMission'


def alert():
    button = QPushButton()
    icon = QPixmap()
    icon.loadFromData(b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="48" height="48">'
                      b'<path fill="#ffc263" d="M10.25 3.6a2 2 0 0 1 3.5 0l9 16A1.65 1.65 0 0 1 21.3 22H2.7a1.65 1.65 0 0 1-1.45-2.4z"/>'
                      b'<path stroke="#2a1a06" stroke-width="2.5" stroke-linecap="round" d="M12 9v5m0 3.6v.15"/></svg>')
    button.setIcon(QIcon(icon))
    button.setIconSize(QSize(17, 17))
    button.setCursor(Qt.PointingHandCursor)
    button.setStyleSheet('QPushButton {background:#332a20; color:#ffcf83; border:1px solid #946a36;'
                         'border-radius:5px; padding:4px 7px; font-size:12px; font-weight:600; text-align:left;}'
                         'QPushButton:hover,QPushButton:focus {background:#513b22; border-color:#ffcb77; color:white;}'
                         'QPushButton:pressed {background:#6a451d;}')
    button.hide()
    return button


class HeaderUpdates(QObject):
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.app = self.mission = None
        self.app_checked = False
        self.running = False
        self.started = False
        self.events = SimpleQueue()
        self.timer = QTimer(window, interval=120)
        self.timer.timeout.connect(self.poll)
        self.generation = 0

    def version_row(self, label, kind, *, centered=False):
        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(5)
        if centered:
            row.addStretch()
        row.addWidget(label)
        check = QLabel()
        icon = QPixmap()
        icon.loadFromData(b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" width="40" height="40">'
                          b'<circle cx="10" cy="10" r="9" fill="#71e6ab"/>'
                          b'<path d="M5.6 10.1 8.6 13.1 14.4 7" fill="none" stroke="#0b2930" '
                          b'stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/></svg>')
        check.setPixmap(icon.scaled(16, 16, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        check.setFixedSize(16, 16)
        check.hide()
        row.addWidget(check)
        row.addStretch()
        if kind == 'app':
            self.app_check = check
        else:
            self.mission_check = check
        return row

    def controls(self, header):
        self.header = header
        header.installEventFilter(self)
        layout = QVBoxLayout()
        layout.setSpacing(4)
        self.mission_button = alert()
        self.app_button = alert()
        self.mission_button.clicked.connect(lambda: self.window.deck.open_link(MISSIONS))
        self.app_button.clicked.connect(lambda: show_updates(self.window, offer=self.app))
        layout.addWidget(self.mission_button)
        layout.addWidget(self.app_button)
        return layout

    def eventFilter(self, obj, event):
        if obj is self.header and event.type() == QEvent.Resize:
            self.captions()
        return False

    def captions(self):
        width = self.header.width()
        active = not (self.mission_button.isHidden() and self.app_button.isHidden())
        self.window.mission_image.setVisible(width >= 985 or not active)
        self.mission_button.setText('TTI SP update' if width >= 900 else 'TTI SP')
        self.app_button.setText('Configurator update' if width >= 900 else 'App')

    def automatic(self):
        return self.window.deck.settings.value(AUTO_MISSIONS, True, type=bool)

    def startup_choices(self):
        return self.automatic(), self.window.deck.settings.value(AUTO, True, type=bool)

    def set_auto_updates(self, enabled):
        for key in (AUTO, AUTO_MISSIONS):
            self.window.deck.settings.setValue(key, enabled)
        self.window.menu_bar.sync_auto_updates()

    def startup(self):
        self.started = True
        self.check_missions()

    def opened(self):
        self.refresh()
        model = self.window.model
        if model and model.compatibility.status == 'RELEASE':
            self.check_missions()

    def check_missions(self):
        if not self.started or not self.automatic() or self.running or self.mission:
            return
        # Fetch only a public heading. The optional Saved Games scan is manual.
        events, generation = self.events, self.generation
        def work():
            try:
                latest = mission_releases.latest()
            except Exception:
                latest = None
            events.put((generation, latest))
        self.running = True
        self.refresh()
        self.timer.start()
        Thread(target=work, daemon=True).start()

    def poll(self):
        try:
            generation, latest = self.events.get_nowait()
        except Empty:
            return
        self.running = False
        self.timer.stop()
        if generation == self.generation and self.automatic():
            self.mission_result(latest)
        else:
            self.refresh()

    def mission_result(self, latest):
        self.generation += 1
        self.mission = latest
        self.refresh()

    def app_result(self, release, *, verified=True):
        self.app_checked = verified
        self.app = release
        self.refresh()

    def refresh(self):
        info = self.window.model.compatibility if self.window.model else None
        app_current = self.app_checked and self.app is None
        mission_current = bool(info and info.status == 'RELEASE' and info.version and self.mission
                               and version_key(self.mission) == version_key(info.version))
        self.app_check.setVisible(app_current)
        self.mission_check.setVisible(mission_current)
        if app_current:
            app_tip = 'Configurator App up to date!'
        elif self.app:
            app_tip = f'Configurator {self.app.tag} is available.'
        else:
            app_tip = 'Configurator version not verified. Use Help → Check for Updates → Configurator.'
        if mission_current:
            mission_tip = 'Mission up to date!'
        elif not info or info.status != 'RELEASE' or not info.version:
            mission_tip = 'Only release missions with a version can be compared.'
        elif self.mission:
            mission_tip = f'Latest published mission is v{self.mission}.'
        elif self.running:
            mission_tip = 'Checking the latest TTI SP release…'
        else:
            mission_tip = 'Mission version not verified. Use Help → Check for Updates → TTI SP Missions.'
        for label, check, tip in ((self.window.app_version, self.app_check, app_tip),
                                  (self.window.mission_meta, self.mission_check, mission_tip)):
            label.setToolTip(tip)
            check.setToolTip(tip)
            check.setAccessibleName(tip)
        show_mission = bool(info and self.mission and info.status == 'RELEASE' and info.version
                            and version_key(self.mission) > version_key(info.version))
        self.mission_button.setVisible(show_mission)
        if show_mission:
            self.mission_button.setToolTip(f'TTI SP v{self.mission} is available. Open mission downloads. This mission is v{info.version}.')
            self.mission_button.setAccessibleName(f'Mission update v{self.mission} available. Open TTI SP downloads.')
        show_app = bool(info and self.app and self.app.url and version_key(self.app.tag) > version_key(VERSION)
                        and self.app.tag != self.window.deck.settings.value(SKIP))
        self.app_button.setVisible(show_app)
        if show_app:
            version = self.app.tag.lstrip('vV')
            self.app_button.setToolTip(f'Review the update from v{VERSION} to v{version} before installing.')
            self.app_button.setAccessibleName(f'Configurator update v{version} available. Review and confirm installation.')
        self.captions()
