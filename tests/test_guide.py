import os
import unittest
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PySide6.QtCore import Qt, QEvent
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton
from app import Window, ROOT
from tti.guide import SHOTS, Screenshot
from tti.guide_content import chapters


class GuideTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.fixture = next((ROOT / 'tests/fixtures').glob('*.miz'))

    def setUp(self):
        self.w = Window()
        self.w.resize(1280, 760)
        self.w.show()
        self.app.processEvents()

    def tearDown(self):
        self.w.close()
        self.w.deleteLater()
        self.app.sendPostedEvents(None, QEvent.DeferredDelete)

    def test_literal_ampersands_in_guide_buttons(self):
        self.w.nav.setCurrentRow(1)
        guide = self.w.doc
        row = next(i for i in range(guide.index.count())
                   if guide.index.item(i).text() == 'Weather & Time')
        guide.index.setCurrentRow(row - 1)
        button = next(b for b in guide.scroll.widget().findChildren(QPushButton)
                      if b.text().startswith('Weather'))
        self.assertEqual(button.text(), 'Weather && Time  →')
        self.assertTrue(button.shortcut().isEmpty())
        button.click()
        self.assertEqual(guide.active, 'Weather & Time')

        url = 'https://example.org/?a=1&b=2'
        link = guide.link_button('Setup & configuration', url)
        self.assertEqual(link.text(), 'Setup && configuration')
        with patch.object(self.w.deck, 'open_link') as open_link:
            link.click()
            open_link.assert_called_once_with(url)

    def test_data_pack_requires_developer_mode(self):
        w = self.w
        self.assertTrue(w.data_pack_button.isHidden())
        w.nav.setCurrentRow(1)
        w.doc.dev.click()
        self.assertTrue(w.data_pack_button.isVisible())
        self.assertIn('Load Data Pack', [a.text() for a in w.data_pack_button.menu().actions()])
        w.import_path(self.fixture)
        w.nav.setCurrentRow(3)
        self.assertTrue(w.data_pack_button.isVisible())
        w.nav.setCurrentRow(1)
        w.doc.dev.click()
        self.assertTrue(w.data_pack_button.isHidden())
        self.assertFalse(w.has_pending_edits())

    def test_offline_guide_and_reports(self):
        w = self.w
        w.nav.setCurrentRow(1)
        guide = w.doc
        self.assertFalse(w.menu_bar.unload.isEnabled())
        self.assertEqual(guide.active, 'TTI Overview')
        guide.search.setText('audit')
        self.assertIsNone(guide.active)
        guide.dev.click()
        self.assertEqual(guide.active, 'Audit')
        guide.search.setText('catalogue coverage')
        self.assertEqual(guide.active, 'Catalogue coverage')
        guide.dev.click()
        self.assertIsNone(guide.active)
        guide.search.setText('lfs.writedir')
        self.assertEqual(guide.active, 'DCS File Access')
        self.assertFalse(any('briefing' in topic.title.lower() for _, topic in guide.entries))

    def test_download_and_fly_before_opening_a_mission(self):
        from PySide6.QtWidgets import QPushButton, QLabel
        self.w.nav.setCurrentRow(1)
        guide = self.w.doc
        guide.search.setText('My Missions')
        self.app.processEvents()
        self.assertEqual(guide.active, 'Download & Fly in DCS')
        panel = guide.scroll.widget()
        body = ' '.join(x.text() for x in panel.findChildren(QLabel))
        for term in (r'%USERPROFILE%\Saved Games\DCS\Missions', 'Extract All',
                     'Export New MIZ', 'My Missions', 'pilot slot', 'Fly Mission'):
            self.assertIn(term, body)
        shots = panel.findChildren(Screenshot)
        self.assertEqual(len(shots), 3)
        self.assertTrue(all(not shot.image.isNull() for shot in shots))
        self.assertIn('Las Vegas', shots[1].title)
        self.assertNotIn('Georgian Coast', shots[1].title)
        button = next(x for x in panel.findChildren(QPushButton) if x.text() == 'TTI SP Missions')
        with patch.object(self.w.deck, 'open_link') as opened:
            button.click()
            opened.assert_called_once_with('https://throughtheinferno.com/single-player-missions/')

    def test_guide_covers_workspaces(self):
        w = self.w
        w.import_path(self.fixture)
        pages = set()
        for _, topic in chapters(w.model):
            if topic.page is not None:
                pages.add(topic.page)
            if topic.shot:
                self.assertFalse(QPixmap(str(SHOTS / (topic.shot + '.jpg'))).isNull(), topic.title)
            if topic.title == 'Saved Games' and not w.model.source.issue:
                self.assertIn(w.model.source.directory, ' '.join(value for _, value in topic.steps))
                for name in w.model.scripts:
                    self.assertIn(name, ' '.join(value for _, value in topic.steps))
        self.assertEqual(pages, set(range(w.nav.count())) - {1})
        w.nav.setCurrentRow(1)
        guide = w.doc
        guide.search.setText('nautical miles')
        self.app.processEvents()
        self.assertIsNotNone(guide.scroll.widget().findChild(Screenshot))
        guide.open_page(guide.index.currentItem().data(Qt.UserRole))
        self.assertEqual((w.nav.currentRow(), w.section.currentText()), (13, 'Distance Bands'))
        self.assertIs(w.stack.currentWidget(), w.band_editor)
        for _, topic in chapters(w.model):
            if topic.shot in ('loadouts', 'liveries', 'bullseye', 'mission-map'):
                w.nav.setCurrentRow(1)
                guide.open_page(topic)
                if topic.page == 9:
                    self.assertIs(w.stack.currentWidget(), w.livery_panel if topic.shot=='liveries' else w.ai_panel)
                else:
                    self.assertIs(w.stack.currentWidget(), w.map_panel)
                    self.assertEqual(w.map_panel.layer.currentText(),topic.section)
            if topic.shot in ('zones','defenses'):
                w.nav.setCurrentRow(1)
                guide.open_page(topic)
                if topic.shot=='zones':
                    self.assertIs(w.stack.currentWidget(), w.zone_panel)
                else:
                    self.assertEqual((w.nav.currentRow(), w.section.currentText()), (5, 'Home Airfield Defenses'))


    def test_cancel_discard_and_reopen(self):
        w = self.w
        w.import_path(self.fixture)
        model = w.model
        w.nav.setCurrentRow(2)
        w.player_types.boxes['Helicopter'].click()
        w.bulk_temperature('Hot')
        self.assertGreater(model.edit_count(), 0)
        w.modified.setChecked(True)
        w.nav.setCurrentRow(1)
        w.doc.dev.click()
        w.doc.search.setText('Audit')
        self.assertTrue(w.menu_bar.unload.isEnabled())
        from PySide6.QtCore import QTimer
        def cancel():
            box = self.app.activeModalWidget()
            self.assertEqual(box.defaultButton(), box.button(QMessageBox.Cancel))
            box.reject()
        QTimer.singleShot(0, cancel)
        w.menu_bar.unload.trigger()
        self.assertIs(w.model, model)
        self.assertTrue(w.model.start_changes)
        QTimer.singleShot(0, lambda: next(b for b in self.app.activeModalWidget().buttons()
                                        if b.text() == 'Discard Changes').click())
        w.menu_bar.unload.trigger()
        self.app.sendPostedEvents(None, QEvent.DeferredDelete)
        self.assertIsNone(w.model)
        self.assertEqual(w.nav.currentRow(), 0)
        self.assertFalse(w.header.isVisible())
        self.assertFalse(w.modified.isChecked())
        self.assertFalse(w.doc.dev.isChecked())
        self.assertFalse(w.doc.search.text())
        w.import_path(self.fixture)
        w.nav.setCurrentRow(2)
        self.assertFalse(w.player_types.selected())
        self.assertEqual(w.model.edit_count(), 0)

    def test_clean_unload_resets_views(self):
        w = self.w
        w.import_path(self.fixture)
        w.nav.setCurrentRow(6)
        w.section.setCurrentText('Traffic Spawn Pools')
        w.nav.setCurrentRow(0)
        w.overview_tabs.setCurrentIndex(1)
        with patch.object(QMessageBox, 'question') as ask:
            w.unload_mission()
            ask.assert_not_called()
        self.assertIsNone(w.model)
        self.assertEqual(w.overview_tabs.currentIndex(), 0)
        self.assertFalse(hasattr(w, 'roster_source'))
        self.assertFalse(w.menu_bar.unload.isEnabled())

    def test_downloads_support_and_overview_controls(self):
        from PySide6.QtWidgets import QPushButton
        w = self.w
        w.nav.setCurrentRow(1)
        with patch.object(w.deck, 'open_link') as opened:
            for query, endpoint in [('launcher', 'Launcher.exe'), ('Ko-fi', 'ko-fi.com/throughtheinferno')]:
                w.doc.search.setText(query)
                button = next(x for x in w.doc.scroll.widget().findChildren(QPushButton)
                              if x.toolTip().endswith(endpoint))
                button.click()
                opened.assert_called_with(button.toolTip())
        w.import_path(self.fixture)
        w.nav.setCurrentRow(0)
        buttons = {b.text() for b in w.findChildren(QPushButton)}
        self.assertNotIn('Performance preset', buttons)
        self.assertIn('Validate Mission', buttons)
        presets = {'Load Preset…', 'Save Settings Preset…'}
        self.assertTrue(presets.isdisjoint(buttons))
        self.assertTrue(presets <= {a.text() for a in w.menu_bar.file.actions() if a.isEnabled()})
