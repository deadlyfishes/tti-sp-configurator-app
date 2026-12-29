"""Fixed numeric menus in the DCS Mission Editor (2.9.34.31370).

Module choices use AddPropAircraft values[].id, never the animation value or
the row number. Payload ammunition is a one-based list. Datalink settings
use zero-based indices from the individual module's Datalinks scripts.
Only offer choices for properties already present in the selected slot.
"""


def _rows(*labels, start=0):
    return dict(enumerate(labels, start))


def _crew(second):
    # The UH-1H and Mi-8MT entries are also documented in Quaggles'
    # dcs-lua-datamine under _G/db/Units/Helicopters/Helicopter/.
    return 'Aircraft Control Priority', {0: 'Pilot', 1: second, -1: 'Ask Always', -2: 'Equally Responsible'}


_IFF = 'IFF Mode', _rows('Auto', 'Simple', 'Label Only', 'Realistic')
_JHMCS = 'Helmet Mounted Device', _rows('Not installed', 'JHMCS', 'NVG')
_SINGLE = _rows('Single', 'Ripple')
_BAND = 'TACAN Band', _rows('X', 'Y')
_TANK = 'MW / Fuel Tank Contents', _rows('Empty', 'MW50 Mix', 'B-4 Gasoline')
_FLARE = 'Flare Gun Port', _rows('None', 'Flare Gun')
_WATER = 'Water Tank Contents', _rows('Empty', 'Water')
_TRAINER = {'NetCrewControlPriority': _crew('Instructor')}
_COPILOT = {'NetCrewControlPriority': _crew('Copilot')}
_LANGUAGE = _rows('User', 'Russian (Native)', 'English')
_INSTALL = _rows('By global option', 'Force installed', 'Force not installed', start=1)
_TOMCAT = {
    'M61BURST': ('M61 Burst Mode', _rows('Burst 200', 'Burst 100', 'Burst 50', 'Manual')),
    'TacanBand': _BAND,
}
_ALE = {i: f'{60 - 10*i} Flares / {10*i} Chaff' for i in range(7)}
_CORSAIR = {
    f'F4U_GunsConvergence_{side}': (side + ' Guns Convergence', _rows('300', '400', '500', '600', '700', '800'))
    for side in ('Inner', 'Mid', 'Outer')
}
_MIRAGE = {
    'RadarCoverSettings': ('Radar Cover State', _INSTALL),
    'MissSimplLock': ('Simplified Missile Locking', {1: 'No', 2: 'Yes'}),
    'ChaffMultiNumber': ('Chaff Burst Count', _rows('1', '2', '3', '4', '6', '8', start=1)),
    'ChaffMultiTime': ('Chaff Burst Interval', _rows('0.1 s', '0.2 s', '0.3 s', '0.4 s', start=1)),
    'ChaffProgramNumber': ('Chaff Salvo Count', _rows('1', '2', '4', '8', 'Continuous', start=1)),
    'ChaffProgramTime': ('Chaff Salvo Interval', _rows('1 s', '2 s', '3 s', '4 s', '5 s', '8 s', 'Random', start=1)),
    'FlareMultiNumber': ('Flare Burst Count', _rows('1', '2', '4', '8', 'Continuous', start=1)),
    'FlareMultiTime': ('Flare Burst Interval', _rows('3 s', '4 s', '6 s', '8 s', '10 s', start=1)),
    'GunBurstSettings': ('Gun Burst', _rows('Off', 'Burst', '0.5 s', '1 s')),
    'RocketBurstF1': ('F1 Rocket Burst Count', _rows('6', '12', '18', start=1)),
    'RocketBurstF4': ('F4/JL100 Rocket Burst Count', _rows('1', '3', '6', '18', start=1)),
    'INSStartMode': ('Always Correct INS Start Position', {1: 'Yes', 2: 'No'}),
    'IFFMode4Disabled': ('IFF Mode 4 Transponder', _INSTALL),
}

# The JF-17 DTC EW target selector uses the index in EW_Database.
_EW = _rows(
    'Unselect', 'SA-10 30N6 - Flap Lid', 'SA-10 30N6E - Flap Lid', 'SA-10 64N6E - Big Bird',
    'SA-10 5N66M - Clam Shell', 'SA-10 19J6 - Tin Shield', 'SA-11 Gadfly - Fire Dome',
    'SA-11 Gadfly - Snow Drift', 'SA-15 M1', 'SA-15 M2', 'SA-22 Greyhound', 'SA-19 Grison',
    'SA-6 Gainful', 'SA-8 9A33', 'Patriot - MPQ-53', 'SA-2 Guideline - Fan Song',
    'SA-2 Guideline - RD-75', 'SA-3 Goa - Low Blow', 'SA-2/3/5 - Flat Face', 'Hawk - MPQ-46',
    'Hawk - MPQ-50', 'Hawk - MPQ-55', 'SA-13 Gopher', 'SA-5 Gammon - Square Pair',
    'SA-5 - Tin Shield', 'HQ-7', 'HQ-7 - ACU', 'NASAMS - MPQ-64', 'IRIS-T - TRML-4D',
    'MCC Sborka - Dog Ear', 'EWR 1L13', 'EWR 55G6', 'EWR AN/FPS-117', 'Rapier - Blindfire',
    'Rapier', 'Roland - EWR', 'Roland ADS', 'LPWS C-RAM', 'SPAAA Gepard',
    'SPAAA ZSU-23-4 - Gun Dish', 'SPAAA Vulcan', 'AAA SON-9 - Fire Can', start=1,
)

_MODULES = {
    'A-10C_2': {
        'PilotGender': ('Pilot Gender', _rows('Male', 'Female')),
        'HelmetMountedDevice': ('Helmet Mounted Device', _rows('Not installed', 'HMCS', 'HMCS + NVG')),
    },
    'AH-64D_BLK_II': {
        'OverrideIFF': _IFF,
        'NetCrewControlPriority': _crew('CPG'),
        'FlareBurstCount': ('Flare Burst Count', _rows('1', '2', '3', '4', '6', '8')),
        'FlareBurstInterval': ('Flare Burst Interval', _rows('0.1 s', '0.2 s', '0.3 s', '0.4 s')),
        'FlareSalvoCount': ('Flare Salvo Count', _rows('1', '2', '4', '8', 'Continuous')),
        'FlareSalvoInterval': ('Flare Salvo Interval', _rows('1 s', '2 s', '3 s', '4 s', '5 s', '8 s', 'Random')),
        'FlareProgramDelay': ('Flare Program Delay', _rows('1 s', '2 s', '3 s', '4 s')),
    },
    'AJS37': {
        'Rb04GroupTarget': ('Rb 04 Group Target', _rows('First and third', 'First and second', 'Second and third', 'Random')),
        'Rb04VinkelHopp': ('Rb 04 Angle Jump', _rows('None', 'Left', 'Right', 'Both')),
        'WeapSafeHeight': ('Weapon Safety Height', _rows('Low Alt', 'Medium Alt', 'High Alt')),
        'MissionGeneratorSetting': ('Cartridge Restrictions', {
            0: 'Allow all', 2: 'Allow non-generated', 3: 'Disallow cartridge switching'}),
    },
    'AV8BNA': {
        'ClockTime': ('Cockpit Clock', {1: 'Zulu Time', 2: 'Local Time'}),
        'RocketBurst': ('FF Rocket Fire Mode', {1: 'Single Fire', 2: 'Ripple Fire'}),
        **{'EWDispenser' + loc: ('EW Dispenser, ' + name, {1: '30 Chaff', 2: '30 Flares'})
           for loc, name in (('TFL', 'Top Front Left'), ('TFR', 'Top Front Right'),
                             ('TBL', 'Top Rear Left'), ('TBR', 'Top Rear Right'),
                             ('BL', 'Bottom Left'), ('BR', 'Bottom Right'))},
    },
    'Bf-109K-4': {'MW50TankContents': _TANK, 'Flare_Gun': _FLARE},
    'C-101CC': {**_TRAINER, 'NS430allow': ('NS430 Setup', _rows('Not installed', 'Forward seat', 'Rear seat'))},
    'C-130J-30': _COPILOT,
    'CH-47Fbl1': {'NetCrewControlPriority': _crew('Co-Pilot')},
    'F-100D': {
        'PROBE_OPTION': ('Refueling Probe', _rows('Standard', 'Alternate', 'Removed')),
        'BURNER_OPTION': ('Afterburner Type', _rows('J57-21', 'J57-23')),
        'SWITCH_OPTION': ('Switch Configuration', _rows(
            'None', 'Rockets', 'Bombs', 'Missiles', 'Guns', 'Takeoff', 'Landing', 'Refueling', 'Dispensers')),
    },
    'F-14A-135-GR': {
        **_TOMCAT, 'ALE39Loadout': ('AN/ALE-39 Loadout', _ALE),
        'TCS': ('TCS', _rows('Historic (based on livery)', 'On', 'Off (Historic Variant)',
                             'Off (Bulletcover Variant)', 'Off (Chinpod Variant)')),
    },
    'F-14B': {**_TOMCAT, 'ALE39Loadout': ('AN/ALE-39 Loadout', _ALE)},
    'F-14BU': {**_TOMCAT, 'ALE39Loadout': ('AN/ALE-47 Loadout', _ALE)},
    'F-15ESE': {'NetCrewControlPriority': _crew('WSO')},
    'F-16C_50': {'HelmetMountedDevice': _JHMCS, 'LAU3ROF': ('LAU-3 Rate of Fire', _SINGLE)},
    'F-4E-45MC': {
        'UseReferenceAircraft': ('Aircraft Type on Spawn', _rows('Default', 'Reference', 'Persistent')),
        'CombatTreeSpoofable': ('Combat Tree Spoofable', _rows('All', 'Historical', 'None')),
        'TacanBand': _BAND,
        'VORILSFrequencyDecimalMHZ': ('VOR/ILS Fractional MHz', {i: f'.{5*i:02}' for i in range(20)}),
    },
    'F-5E-3': {
        'LAU3ROF': ('LAU-3 Rate of Fire', _rows('Single', 'Ripple, 17 ms', 'Ripple, 20 ms', 'Ripple, 60 ms')),
        'LAU68ROF': ('LAU-68 Rate of Fire', _rows('Single', 'Ripple, 60 ms')),
        'ChaffBurst': ('Chaff Burst Count', _rows('1', '2', '3', '4', '6', '8')),
        'ChaffSalvo': ('Chaff Salvo Count', _rows('1', '2', '4', '8', 'Continuous')),
        'ChaffBurstInt': ('Chaff Burst Interval', _rows('0.1 s', '0.2 s', '0.3 s', '0.4 s')),
        'ChaffSalvoInt': ('Chaff Salvo Interval', _rows('1 s', '2 s', '3 s', '4 s', '5 s', '8 s', 'Random')),
        'FlareBurst': ('Flare Burst Count', _rows('1', '2', '4', '8', 'Continuous')),
        'FlareBurstInt': ('Flare Burst Interval', _rows('3 s', '4 s', '6 s', '8 s', '10 s')),
    },
    'F4U-1D': _CORSAIR,
    'F4U-1D_CW': {
        **_CORSAIR,
        **{f'F4U_CW_number_{i}': (f'CW Number, Digit {i}', {d: str(d) for d in range(10)}) for i in (1, 2, 3)},
    },
    'FA-18C_hornet': {
        'HelmetMountedDevice': _JHMCS,
        'InnerBoard': ('Inboard Rockets', _SINGLE),
        'OuterBoard': ('Outboard Rockets', _SINGLE),
    },
    'FW-190A8': {'FW_MW50TankContents': ('MW / Fuel Tank Contents', {0: 'Empty', 2: 'Additional fuel'})},
    'FW-190D9': {'FW_MW50TankContents': _TANK},
    'JF-17': {f'EW_Database_Target{i}': (f'EW Target (PP{i})', _EW) for i in range(1, 5)},
    'Ka-50_3': {
        'Helmet-mounted device': ('Helmet Mounted Device', _rows('Auto', 'HMS', 'NVG Ka-50')),
        'Realistic INS': ('INS Realism', {0: 'No alignment or fix taking required',
                                          2: 'Fix taking only', 1: 'Fully realistic'}),
        'IMU alignment type': ('Hot Start IMU Alignment', _rows('Fast', 'Normal', 'Normal with Gyro', start=1)),
    },
    'L-39C': _TRAINER,
    'L-39ZA': _TRAINER,
    'MB-339A': {
        **_TRAINER,
        'PilotEquipment': ('Pilot Equipment', {1: 'HGU-55P + Secumar', 2: 'HGU-33 + Aerazur'}),
        'AircraftVariant': ('Aircraft Variant', {1: 'Pre-MLU', 2: 'MLU'}),
        'DEFA_553_Burst': ('DEFA 553 Burst', {0.5: '0.5 s', 1: '1 s'}),
        'RocketRippleTiming': ('Rocket Launcher Timing', {i: f'{i} ms' for i in (33, 40, 62, 95)}),
        'BombsRippleTiming': ('14-3-M2 Rack Timing', {i: f'{i} ms' for i in (300, 450, 600, 750, 900, 1200, 1500)}),
    },
    'Mi-24P': {'OverrideIFF': _IFF, 'NetCrewControlPriority': _crew('Copilot-gunner')},
    'Mi-8MT': _COPILOT,
    'MiG-19P': {'ADF_Selected_Frequency': ('ADF Selected Preset', {1: 'FAR', 2: 'NEAR'})},
    'MiG-29 Fulcrum': {
        'HUDLanguage': ('HUD/HDD Language', _LANGUAGE),
        'AvionicsLanguage': ('Avionics Language', _LANGUAGE),
        'AvionicsUnits': ('Avionics Units', _rows('User', 'Metric (Native)', 'Imperial')),
        'Realistic INS': ('INS Realism', _rows('No alignment or fix taking required', 'Fully realistic')),
        'IMU alignment type': ('Hot Start IMU Alignment', _rows('Fast', 'Normal')),
        'SPOMode': ('SPO-15LM Threat Program', _rows('Stock WP', 'Automatic')),
        'HelmetMountedDevice': ('Helmet Mounted Device', _rows('Not installed', 'HMS')),
    },
    'Mirage-F1CE': _MIRAGE,
    'Mirage-F1EE': _MIRAGE,
    'MosquitoFBMkVI': {
        'Flare_Gun': _FLARE,
        'ResinLights': ('Resin Lights Filter', {0.15: 'Red', 0.25: 'Orange', 0.35: 'Yellow', 0.45: 'Green',
                                                0.55: 'Sky', 0.65: 'Blue', 0.75: 'Violet', 0.05: 'White'}),
    },
    'OH58D': _COPILOT,
    'P-47D-30': {'WaterTankContents': _WATER},
    'P-47D-40': {'WaterTankContents': _WATER},
    'UH-1H': _COPILOT,
}

_GAU8 = ('CM Combat Mix', 'HEI High Explosive Incendiary', 'TP Target Practice')
_M61 = ('HEI-T High Explosive Incendiary Tracer', 'HEI High Explosive Incendiary', 'AP Armor Piercing',
        'TP Target Practice Tracer', 'SAPHEI High Explosive Armor Piercing PGU', 'TP Target Practice Tracer PGU')
_20MM = ('20 mm HEI', '20 mm API', '20 mm AP & HE', '20 mm TP')
_LUFTWAFFE = ('CM Combat Mix', 'HE Anti-Bomber', 'AG Ground Attack', 'CS No Tracers', 'TP Target Practice')
_USAAF = ("API-T '44 - M8 API, M1 I, M8 API, M1 T", "API-T '44 Strafing - M8 API x 4, M20 API-T",
          "API '44 - M8 API, M1 I", "AP '43 - M2 AP x 2, M1 I x 2", "AP-T '43 - M2 AP x 2, M1 I x 2, M1 T")
_CORSAIR_AMMO = ('CM Combat Mix', 'CML Combat Mix Late', 'AG Ground Attack', 'CS No Tracers')
_SPITFIRE = ('APIT AP/De Wilde (Tracer) - 20 mm HEI/SAPI', 'BaIT Ball/De Wilde (Tracer) - 20 mm HEI/SAPI',
             'API AP/De Wilde (No Tracer) - 20 mm HEI/SAP', 'BaI Ball/De Wilde (No Tracer) - 20 mm HEI/SAPI',
             'TP Target Practice')
_AMMO = {
    'A-10A': _GAU8, 'A-10C': _GAU8, 'A-10C_2': _GAU8,
    'AH-64D_BLK_II': ('M789 HEDP', 'M788 TP'),
    'Bf-109K-4': _LUFTWAFFE, 'FW-190A8': _LUFTWAFFE, 'FW-190D9': _LUFTWAFFE,
    'F-100D': tuple(f'{kind} - {tracer}' for tracer in ('Tracer', 'No Tracer')
                    for kind in ('HEI High Explosive Incendiary', 'CM Combat Mix',
                                 'API Armor Piercing Incendiary', 'TP Target Practice')),
    'F-104G': _M61, 'F-16C_50': _M61, 'FA-18C_hornet': _M61,
    'F-14A-135-GR': _20MM, 'F-14B': _20MM, 'F-4E-45MC': _20MM,
    'F-14BU': _20MM + ('20 mm SAPHEI PGU', '20 mm TP PGU'),
    'F-15ESE': ('PGU-28/B SAPHEI', 'M56 HEI'),
    'F-5E-3': ('HEI High Explosive Incendiary', 'CM Combat Mix', 'AP Armor Piercing', 'TP Target Practice'),
    'F4U-1D': _CORSAIR_AMMO, 'F4U-1D_CW': _CORSAIR_AMMO,
    'M-2000C': ('30 mm AP', '30 mm AP Tracers'),
    'Mi-24P': ('Combat Mix', 'Combat Mix More Tracers', 'Combat Mix No Tracers', '30 mm HE', '30 mm AP'),
    'MiG-19P': ('AP-T, APHE, HEI-T, HEI-T, HEI-T', 'OFZT 30x155 HEI-T', 'BT 30x155 AP-T', 'BR 30x155 APHE'),
    'MiG-21Bis': ('General gun shells mix', 'A-G gun shells mix', 'A-A gun shells mix'),
    'MiG-29 Fulcrum': ('HEI-T High Explosive Incendiary Tracer',),
    'MosquitoFBMkVI': (
        'APIT AP/De Wilde (Tracer) - 20 mm HEI/SAPI/APT', 'BaIT Ball/De Wilde (Tracer) - 20 mm HEI/SAPI/APT',
        'API AP/De Wilde (No Tracer) - 20 mm HEI/SAPI', 'BaI Ball/De Wilde (No Tracer) - 20 mm HEI/SAPI',
        'CM Combat Mix', 'HE Anti-Bomber', 'AG Ground Attack', 'CS No Tracers', 'NO Night Time Tracers',
        'TP Target Practice'),
    'P-47D-30': _USAAF, 'P-47D-40': _USAAF, 'P-51D': _USAAF, 'P-51D-30-NA': _USAAF,
    'SA342Minigun': ('Day Tracer', 'Night Tracer'),
    'SpitfireLFMkIX': _SPITFIRE, 'SpitfireLFMkIXCW': _SPITFIRE,
}
_LINK16 = {
    'F-16C_50': _rows('None', 'Low', 'Medium', 'High'),
    'FA-18C_hornet': _rows('NORM', 'MED', 'LO', 'MIXED', 'OFF'),
}
_IDM = {
    'primaryFreq': ('Primary Frequency', _rows('None', 'VHF SC', 'UHF SC', 'FM1 SC', 'FM2 SC')),
    'NoAcknowledgmentRetries': ('No Ack Retries', _rows('0', '1', '2')),
}


def numeric_menu(aircraft, path, key):
    """Return a field title and DCS IDs for a known path relative to the unit."""
    if path == ('AddPropAircraft',):
        return _MODULES.get(aircraft, {}).get(key)
    if path == ('payload',) and key == 'ammo_type' and aircraft in _AMMO:
        return 'Ammunition Type', _rows(*_AMMO[aircraft], start=1)
    if path == ('datalinks', 'Link16', 'settings') and key == 'transmitPower' and aircraft in _LINK16:
        return 'Link 16 / Transmit Power', _LINK16[aircraft]
    if (aircraft == 'AH-64D_BLK_II' and len(path) == 5 and path[:4] == ('datalinks', 'IDM', 'settings', 'presets')
            and path[4].isdigit() and key in _IDM):
        name, choices = _IDM[key]
        return f'IDM {path[4]} / {name}', choices
    return None
