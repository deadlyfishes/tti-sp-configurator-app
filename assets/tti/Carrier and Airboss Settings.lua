--ADJUST AIRBOSS CARRIER OPS SETTINGS HERE

--CARRIER AVAILABLE SETTINGS
cv_cvn_enable = true
cv_lha_enable = true
cv_kuz_enable = true
cv_essex_enable = true

--if true above and true for these, carrier will only spawn once compatible fixed wing aircraft are occupied by player
spawn_cvn_carrier_on_cvn_player_spawn = true
spawn_kuz_carrier_on_kuz_player_spawn = true
spawn_lha_carrier_on_lha_player_spawn = true
spawn_essex_carrier_on_essex_player_spawn = true

--friendly carrier groups hold fire against enemy air
carrier_groups_hold_fire = true

--allow static deck objects to spawn on super carrier at mission start
enable_sc_cvn_deck_template_on_start = true


--AIRBOSS SETTINGS
airboss_enable = true

airboss_enable_markzones = true

airboss_enable_smokezones = true

airboss_enable_niceguy = true

airboss_enable_tanker = false
airboss_enable_rescue_helo = false

--FORCE SET AIRBOSS CASE 1/2/3
force_airboss_case = false
--only use 1/2/3, and only active if above setting is true
airboss_case_override = 1

carrier_hold_when_no_players_enable = true
carrier_hold_radius_nm = 30
carrier_hold_scan_interval = 15

--DEFINE CARRIERS & AIRBOSS SETTINGS HERE

-- DYNAMIC CARRIER WIND OVER DECK
-- Automatically adjusts carrier heading and speed
-- based on mission wind conditions.

carrier_wod_enable = true
carrier_wod_target_kts = 25
carrier_wod_max_ship_kts = 30
carrier_wod_min_ship_kts = 4
carrier_wod_leg_nm = 5