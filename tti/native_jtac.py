"""Native DCS radio controller. No dependency on the separate AFAC drones."""
from decimal import Decimal, InvalidOperation

ENABLE = 'enable_native_jtac'
FREQUENCY = 'native_jtac_frequency'
MODULATION = 'native_jtac_modulation'
RADIO = (FREQUENCY, MODULATION)
KEYS = (ENABLE, *RADIO)
GROUP = 'Native DCS JTAC'
ERAS = ('"modern"', '"cold_war"')
ERA_NOTE = 'Available in Modern and Cold War only.'
MODES = ('FM', 'AM')


def channel_error(values):
    """Validate the actual Lua literals, without rounding a mistuned channel."""
    mode = values.get(MODULATION, '"FM"')
    if mode not in ('"FM"', '"AM"'):
        return 'Choose FM or AM for JTAC modulation.'
    if FREQUENCY not in values:
        return ''
    try:
        mhz = Decimal(values[FREQUENCY])
    except (InvalidOperation, TypeError):
        return 'Enter a numeric JTAC frequency in MHz.'
    fm = mode == '"FM"'
    if not mhz.is_finite() or not (30 <= mhz <= 76 if fm else 1 <= mhz < 400):
        return ('Set JTAC to 30.000–76.000 MHz FM in 0.025 MHz steps.'
                if fm else 'Set JTAC to 1.000–399.999 MHz AM in 0.001 MHz steps.')
    khz = int(mhz * 1000)
    if mhz != Decimal(khz) / 1000:
        return 'Enter the JTAC frequency to the nearest 0.001 MHz.'
    if fm and khz % 25:
        return 'Choose a JTAC FM channel in 0.025 MHz steps, such as 38.000 or 38.025.'
    return ''


def preset_frequency(value):
    """Format an older numeric preset without rounding away an invalid edit."""
    if not isinstance(value, str):
        raise ValueError('Enter a numeric JTAC frequency in MHz.')
    try:
        mhz = Decimal(value)
    except InvalidOperation:
        return value
    if mhz.is_finite() and 1 <= mhz < 400 and mhz == round(mhz, 3):
        return f'{mhz:.3f}'
    return value


def frequency(value):
    return f'{float(value):.3f} MHz'


def status(values):
    """Describe only radio settings present in this mission, including inactive choices."""
    fixed = any(key in values for key in RADIO)
    parts = ['AXEMAN 1-1' if fixed else 'Native DCS JTAC']
    channel = []
    if FREQUENCY in values:
        channel.append(frequency(values[FREQUENCY]))
    if MODULATION in values:
        channel.append(values[MODULATION].strip('"'))
    if channel:
        parts.append(' '.join(channel))
    if values.get(ENABLE) == 'false':
        parts.append('Disabled')
    if 'mission_era' in values and values['mission_era'] not in ERAS:
        parts.append(ERA_NOTE)
    elif values.get(ENABLE) == 'true':
        parts.append('One assignment at a time' if fixed else 'Check the callsign and frequency in F10')
    return ' · '.join(parts)
