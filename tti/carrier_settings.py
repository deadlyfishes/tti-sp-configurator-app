"""Carrier settings shared by the Lua editor, the settings table and Wind over Deck."""

NOTIFICATIONS = 'carrier_control_notifications_enable'
# These keys are exact Lua literals. Only the deck-specific mode is a string.
AUDIENCES = {
    'true': 'Everyone',
    '"carrier_aircraft_only"': 'Carrier aircraft only',
    'false': 'Off',
}

EXTRA_TARGETS = {
    'carrier_wod_lha_target_kts': 'LHA wind over deck (kt)',
    'carrier_wod_kuz_target_kts': 'Kuznetsov wind over deck (kt)',
    'carrier_wod_essex_target_kts': 'Essex wind over deck (kt)',
}
WIND_LABELS = {
    'carrier_wod_enable': 'Dynamic wind over deck',
    'carrier_wod_target_kts': 'CVN wind over deck (kt)',
    **EXTRA_TARGETS,
    'carrier_wod_min_ship_kts': 'Minimum ship speed (kt)',
    'carrier_wod_max_ship_kts': 'Maximum ship speed (kt)',
    'carrier_wod_leg_nm': 'Travel leg (NM)',
}
# Detect older native controllers using only their original five keys.
WIND = {key: label for key, label in WIND_LABELS.items() if key not in EXTRA_TARGETS}
LABELS = {NOTIFICATIONS: 'Carrier movement notifications', **WIND_LABELS}
DESCRIPTIONS = {
    NOTIFICATIONS: 'Choose who sees movement messages. “Carrier aircraft only” limits them to Blue pilots '
                   'flying an aircraft type assigned to that deck. Audio and ship behavior stay the same.',
    'carrier_wod_enable': 'Adjust course and speed for local wind during carrier operations.',
    'carrier_wod_target_kts': 'Target airflow over the CVN flight deck. AIRBOSS also uses this value for recovery.',
    'carrier_wod_lha_target_kts': 'Target airflow over the Tarawa flight deck.',
    'carrier_wod_kuz_target_kts': 'Target airflow over the Kuznetsov flight deck. A headwind can bring it above the ship’s speed limit.',
    'carrier_wod_essex_target_kts': 'Target airflow over the Essex flight deck.',
    'carrier_wod_min_ship_kts': 'Lower speed limit for the ship during wind adjustments.',
    'carrier_wod_max_ship_kts': 'Upper speed limit for the ship. DCS also limits each hull’s speed.',
    'carrier_wod_leg_nm': 'Distance to travel on each wind-adjusted leg, in nautical miles.',
}
