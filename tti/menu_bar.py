"""Commands shared by the welcome screen and every mission workspace."""
from PySide6.QtWidgets import QMenuBar

from tti.appearance import settings_icon
from tti.core import ROOT
from tti.update_ui import AUTO_LABEL, AUTO_TIP


class WorkspaceMenus(QMenuBar):
    def __init__(self, window):
        super().__init__(window.screens)
        self.setNativeMenuBar(False)
        self.setAccessibleName('Configurator menus')
        self.mission_actions = []

        def command(menu, text, callback, *shortcuts, mission=False, tip=''):
            action = menu.addAction(text)
            action.triggered.connect(lambda checked=False: callback())
            if shortcuts:
                action.setShortcuts(list(shortcuts))
            if tip:
                action.setToolTip(tip)
            if mission:
                self.mission_actions.append(action)
                action.setEnabled(False)
            return action

        self.file = self.addMenu('&File')
        self.file.setToolTipsVisible(True)
        command(self.file, 'Open Mission…', window.welcome.choose_mission, 'Ctrl+O')
        self.unload = command(self.file, 'Unload Mission', window.unload_mission, mission=True,
                              tip='Close this mission and return to the welcome screen.')
        self.file.addSeparator()
        command(self.file, 'Add Mod Aircraft…', window.add_mod_aircraft, mission=True,
                tip='Use a mod package or reference MIZ to add a player slot and optional Blue and Red spawn pool candidates.')
        command(self.file, 'Load Preset…', window.load, mission=True,
                tip='Apply a compatible JSON preset. Load aircraft profiles from Player Aircraft → Aircraft Options.')
        command(self.file, 'Save Settings Preset…', window.save, mission=True,
                tip='Save reusable settings, slot availability and start types. Map edits, AI loadouts and kneeboard choices are excluded.')
        self.file.addSeparator()
        self.export = command(self.file, 'Export New MIZ…', window.export, mission=True,
                              tip='Create a new mission copy with your edits. The original stays intact. External settings require matching Lua files.')
        command(self.file, 'Export Lua to Saved Games…', window.saved, mission=True,
                tip='Write external Lua settings for DCS and optionally create a companion MIZ. Lua files alone exclude aircraft and map edits.')
        self.file.addSeparator()
        command(self.file, 'Exit', window.close)

        self.edit = self.addMenu('&Edit')
        self.edit.aboutToShow.connect(window.capture_edits)
        self.undo = command(self.edit, 'Undo', window.step_history, 'Ctrl+Z')
        self.redo = command(self.edit, 'Redo', lambda: window.step_history(True), 'Ctrl+Y', 'Ctrl+Shift+Z')
        self.undo.setEnabled(False)
        self.redo.setEnabled(False)
        self.edit.addSeparator()
        command(self.edit, 'Global Search…', window.global_search, 'Ctrl+Shift+F', mission=True)
        self.review = command(self.edit, 'Review Changes', window.review_changes, 'Ctrl+Shift+R', mission=True)
        self.reset_all = command(self.edit, 'Reset All Edits', window.reset, mission=True)
        self.edit.addSeparator()
        self.settings = command(self.edit, 'App Settings…', window.app_settings, 'Ctrl+,')
        self.settings.setIcon(settings_icon())

        self.view = self.addMenu('&View')
        command(self.view, 'Mission Overview', window.show_overview, mission=True)
        command(self.view, 'Mission Map Editor', window.open_mission_map, mission=True)
        command(self.view, 'Favorites and Recent…', window.browse_settings, mission=True)
        self.view.addSeparator()
        self.visual = self.view.addMenu('Visual Settings')
        command(self.visual, 'Themes…', lambda: window.app_settings('themes'))
        command(self.visual, 'Font and Text Size…', lambda: window.app_settings('font'))
        command(self.visual, 'Map and Photo Backgrounds…', lambda: window.app_settings('backgrounds'))

        self.help = self.addMenu('&Help')
        command(self.help, 'Documentation', lambda: window.nav.setCurrentRow(1))
        command(self.help, 'DCS File Access…', window.file_access)
        self.help.addSeparator()
        self.updates = self.help.addMenu('Check for Updates')
        command(self.updates, 'Configurator', window.updates)
        command(self.updates, 'TTI SP Missions', window.mission_updates)
        self.updates.addSeparator()
        self.auto_updates = self.updates.addAction(AUTO_LABEL)
        self.auto_updates.setCheckable(True)
        self.auto_updates.setToolTip(AUTO_TIP)
        self.updates.setToolTipsVisible(True)
        self.auto_updates.triggered.connect(window.header_updates.set_auto_updates)
        self.updates.aboutToShow.connect(self.sync_auto_updates)
        self.sync_auto_updates()

        # The stack raises the incoming workspace over its siblings when switching.
        window.screens.currentChanged.connect(self.raise_)

    def sync_auto_updates(self):
        mission, app = self.window().header_updates.startup_choices()
        self.auto_updates.setChecked(mission and app)
        suffix = '' if mission == app else (' (mission only)' if mission else ' (app only)')
        self.auto_updates.setText(AUTO_LABEL + suffix)

    def mission_opened(self):
        for action in self.mission_actions:
            action.setEnabled(True)

    def apply_theme(self, theme, pad):
        # Keep the caption draggable beyond the last menu, including with larger fonts.
        self.setStyleSheet(f"""
            QMenuBar {{background:transparent; border:none; spacing:2px; color:#dfebf6; font-weight:500;}}
            QMenuBar::item {{background:transparent; padding:3px 10px; border-radius:5px;}}
            QMenuBar::item:selected, QMenu::item:selected {{background:{theme.panel}; color:white;}}
            QMenuBar::item:pressed {{background:{theme.panel}; color:{theme.accent};}}
            QMenu {{background:{theme.base}; color:#e4edf6; padding:5px; border:1px solid {theme.panel};}}
            QMenu::item {{padding:7px 32px 7px 16px; border-radius:4px;}}
            QMenu::item:disabled {{color:#8291a3;}}
            QMenu::indicator:non-exclusive {{
                width:14px; height:14px; margin-left:5px; border:1px solid #7791a8;
                border-radius:3px; background:#182535;
            }}
            QMenu::indicator:non-exclusive:checked {{
                background:#65caff; border-color:#ace7ff; image:url("{(ROOT/'assets'/'check.svg').as_posix()}");
            }}
            QMenu::separator {{height:1px; margin:4px 9px; background:{theme.panel};}}
        """)
        hint = self.sizeHint()
        self.setGeometry(max(0, pad - 10), 2, hint.width() + 4, max(24, hint.height()))
        self.raise_()
