"""Explain player deck dependencies before changing the exported mission."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox

from tti.carrier_slots import blocked_slots, disable_ships, enabled
from tti.catalog import player_info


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
