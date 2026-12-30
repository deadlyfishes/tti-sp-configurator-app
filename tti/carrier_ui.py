"""Explain player deck dependencies before changing the exported mission."""
from PySide6.QtCore import Qt, QSignalBlocker
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QLabel, QMessageBox, QPushButton, QWidget, QVBoxLayout

from tti.carrier_slots import blocked_slots, disable_ships, enabled
from tti.catalog import player_info
from tti.carrier_types import SHIPS as US_SHIPS, carrier_era
from tti.dropdowns import MenuCombo


class USCarrierPicker(QWidget):
    """This is a local filter, independent of the Lua ship activation switches."""
    def __init__(self, window):
        super().__init__()
        self.window_owner = window
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(10)
        self.ship = MenuCombo()
        self.ship.setAccessibleName('US carrier type')
        self.ship.setMinimumContentsLength(26)
        self.ship.setSizeAdjustPolicy(MenuCombo.AdjustToMinimumContentsLengthWithIcon)
        self.owns = QCheckBox('I own DCS Supercarrier')
        self.owns.setToolTip('Uncheck to choose only Stennis or Forrestal. This applies to this mission only.')
        self.follow = QCheckBox('Follow mission era')
        self.follow.setToolTip('Cold War uses Forrestal. Modern restores your previous choice or Stennis. '
                               'Choosing a ship manually turns Follow off. Export a MIZ to change the ship.')
        self.reset = QPushButton('Reset Carrier')
        self.reset.setAccessibleName('Reset US carrier')
        self.note = QLabel(objectName='muted')
        self.note.setAlignment(Qt.AlignVCenter | Qt.AlignRight)
        row.addWidget(QLabel('US Carrier'))
        row.addWidget(self.ship)
        options = QVBoxLayout()
        options.setSpacing(3)
        options.addWidget(self.owns)
        options.addWidget(self.follow)
        row.addLayout(options)
        row.addWidget(self.note, 1)
        row.addWidget(self.reset)
        self.owns.toggled.connect(self.filter_ships)
        self.follow.toggled.connect(self.follow_era)
        self.ship.currentIndexChanged.connect(self.select_ship)
        # An explicit click on the already selected Forrestal also overrides Follow.
        self.ship.activated.connect(self.select_ship)
        self.reset.clicked.connect(self.restore)
        self.hide()

    def bind(self, carrier):
        self.setVisible(carrier is not None)
        if carrier is None:
            return
        with QSignalBlocker(self.owns), QSignalBlocker(self.ship), QSignalBlocker(self.follow):
            self.owns.setChecked(carrier.owns)
            era = carrier_era(self.window_owner.model)
            self.follow.setVisible(bool(era) or carrier.follow)
            self.follow.setChecked(carrier.follow)
            self.ship.clear()
            for key in carrier.choices:
                self.ship.addItem(US_SHIPS[key], key)
            self.ship.setCurrentIndex(self.ship.findData(carrier.selected))
        text = 'Export New MIZ to save' if carrier.changed else 'Original ship'
        self.note.setText('Follow paused' if carrier.follow and not era else text)
        self.reset.setEnabled(carrier.edited or not carrier.owns)
        self.reset.setToolTip('Restore ' + US_SHIPS[carrier.original] + ' and show all carriers.')
        self.ship.setToolTip('Choosing a ship turns off Follow. The exported MIZ keeps the CVN-7X '
                             'route, escorts and aircraft links.')

    def update_ship(self, carrier):
        self.window_owner.model.us_carrier = carrier
        self.bind(self.window_owner.model.us_carrier)
        self.window_owner.sync_edit_status()

    def filter_ships(self, checked):
        self.update_ship(self.window_owner.model.us_carrier.ownership(checked))

    def follow_era(self, checked):
        self.update_ship(self.window_owner.model.us_carrier.following(checked))

    def select_ship(self, index):
        if index >= 0 and self.window_owner.model:
            carrier = self.window_owner.model.us_carrier
            key = self.ship.itemData(index)
            if carrier and (carrier.follow or key != carrier.selected):
                self.update_ship(carrier.choose(key))

    def restore(self):
        self.update_ship(self.window_owner.model.us_carrier.reset())


def aircraft_names(model, ids):
    return ', '.join(dict.fromkeys(player_info(s)[0] for s in model.slots if s.group_id in ids))


def slot_checkbox(item, slot, model, blocked):
    gid = slot.group_id
    ship = blocked.get(gid)
    # An older MIZ can already have a disabled ship with a live slot. Allow
    # unchecking that slot, but never let it be turned back on without the ship.
    editable = slot.safe and (not ship or gid not in model.disabled)
    item.setFlags(Qt.ItemIsSelectable | (Qt.ItemIsEnabled | Qt.ItemIsUserCheckable if editable else Qt.NoItemFlags))
    item.setCheckState(Qt.Unchecked if gid in model.disabled else Qt.Checked)
    if not slot.safe:
        item.setToolTip('Mixed AI/client group')
    elif ship:
        item.setToolTip(f'Cannot spawn without {ship}. Enable it in Carrier Settings.')
    elif gid in model.deck_slots:
        item.setToolTip('Deck slot on ' + model.deck_slots[gid])


def saved_note(model):
    return ('\n\nThis mission uses Saved Games settings. Export the matching Lua settings too.'
            if model.use_saved else '')


def availability(parent, model, disabled):
    """Ask once per selection, before changing the model, so Undo covers both edits."""
    disabled = set(disabled)
    disabled.update(blocked_slots(model))
    decks = model.deck_slots
    removed = {gid for gid in disabled - model.disabled if gid in decks and enabled(model, decks[gid])}
    ships = sorted({decks[gid] for gid in removed})
    if ships:
        names = aircraft_names(model, removed)
        extra = {gid for gid, ship in decks.items() if ship in ships and gid not in disabled}
        heading = (f'Carrier slot disabled for {names}.' if len(removed) == 1
                   else f'Carrier slots disabled for {names}.')
        question = f'Would you also like to prevent {", ".join(ships)} from spawning in your exported MIZ?'
        effect = (f'\n\nChoosing Yes also disables the other slots on this deck ({aircraft_names(model, extra)}).'
                  if extra else '')
        message = (f'{heading}\n\n{question}{effect}\n\nTurning off a carrier leaves land slots unchanged.'
                   f'{saved_note(model)}')
        if QMessageBox.question(parent, 'Disable Carrier Spawning?', message,
                                QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes:
            model.disabled = disabled
            disable_ships(model, ships)
            return
    model.disabled = disabled


def lock_decks(parent, model):
    """Apply the ship setting to every dependent slot, including filtered-out rows."""
    blocked = blocked_slots(model)
    changed = blocked.keys() - model.disabled
    model.disabled.update(changed)
    if changed:
        lines = []
        for ship in sorted({blocked[gid] for gid in changed}):
            names = aircraft_names(model, {gid for gid in changed if blocked[gid] == ship})
            lines.append(f'{ship}: {names}')
        QMessageBox.information(parent, 'Carrier Slots Disabled',
            'These deck slots were disabled because they cannot spawn without their carrier.\n\n'
            + '\n'.join(lines) + '\n\nLand slots are unchanged. To use a deck slot again, enable its '
            'carrier in Carrier Settings, then select the slot in Player Aircraft.' + saved_note(model))
