# TTI Mission Configurator v0.20b

## Install on Windows

Run **TTI-Mission-Configurator-Launcher.exe**. This single file handles both setup and launch. For a fresh install it checks the latest full [GitHub release](https://github.com/deadlyfishes/tti-sp-configurator-app/releases/latest), verifies the Windows ZIP and offers two independent options to create a desktop shortcut and a Start menu entry. Reopen the launcher to start an installed copy without downloading it again.

- **Program Files** defaults to `C:\Program Files\TTI Mission Configurator`. Allow Windows to install to this protected location. For v0.20b updates there, start the installed configurator as administrator when updating.
- **Just for me** uses `%LOCALAPPDATA%\Programs\TTI Mission Configurator` for updates without administrator permissions.
- **Choose folder** lets you select another parent folder. The launcher remembers the installation location for your Windows account.

Choosing Desktop uses a dedicated TTI Mission Configurator subfolder. Empty app folders are reused. When another folder has the same name and contains unrelated files, setup offers a numbered folder instead. Select **Launch** for an installed copy, or **Reinstall** to replace the app after confirmation. Close the app before reinstalling. Setup downloads and verifies the package first, then moves the previous EXE, PDF and data folder to a dated TTI Backup folder inside the installation. Custom data packs and local icons carry over. Other files at the top level stay in place. Shortcuts to other copies are preserved. The portable ZIP is also available from the launcher. To remove a copy, save custom files elsewhere and remove its folder and shortcuts.

## What's new in v0.20b

The lightweight installer accompanies the portable ZIP. The download omits unused Qt rendering and virtual keyboard libraries while keeping aircraft images, documentation and offline catalogues.

The Windows updater can check ZIP filenames on newer Python builds that removed `PureWindowsPath.is_reserved()`. Reserved device names, unsafe paths and duplicate entries remain blocked.

If your existing updater reports an `is_reserved` error, close the app and extract the full v0.20b Windows ZIP into a new folder. Start `TTI-Mission-Configurator.exe` there. Keep your old folder until you have transferred any custom data pack, photos and icons. Future downloads still come from published releases only.

## What's new in v0.20a

- Ground Mission Zones Settings shows how many zones are in range on each distance band and on the focused map.
- Select a CTLD buildable to see its role, origin, era and template ID. Compare alternatives in the Blue ground unit picker before applying a change.
- Unit previews use the unit type icon when a photo is unavailable.

## CTLD buildables

Open **CTLD & CSAR → CTLD buildables** to edit the F10 menu in `CTLD and CSAR Settings.lua`. Use up to eight entries. Click a unit for a searchable list of the current MIZ's Blue ground templates. Aircraft, ships, submarines and Red units are excluded. These are database choices, and individual groups still need testing in DCS. Enter a unique menu name, crates required, kilograms per crate and the available stock. Step below zero to select Unlimited (Lua `nil`). Remove a row to free a slot, then use Move up or Move down to change menu order.

The same list is used for MIZ export, Saved Games and presets. Reset section restores the imported order and settings. Separate sections cover FARP, FOB and repair construction, CSAR settings and CSAR hostile spawn pools. Weight, rope length and smoke colors are visible without Advanced settings. The embedded CTLD implementation and built-in troop groups are left unchanged.

## What's new in v0.20

The portable Windows app now checks for published releases in the background at startup. Use **Check for updates** below the version number to check manually or switch off startup checks. **Skip version** hides automatic prompts for that release. **Remind me later** checks again on the next launch. An offline check never interrupts startup.

Read the release notes before choosing **Download & install**. Save any mission and photo changes when prompted. A cancelled or failed save stops the update. Leave the app in a writable folder and close other copies before installing. No administrator privileges or Python installation are required.

The app downloads only from this project's GitHub releases over HTTPS and checks the size, GitHub SHA-256 digest, ZIP paths and embedded version. It trusts the repository and GitHub's release metadata. There is no separate publisher signing key. A helper in `tti_configurator_data` backs up the app, restarts it and rolls back if replacing files or starting the new version fails. The temporary backup is removed after startup. For power loss during replacement, look for `.tti-update-*/previous` in the app folder and keep a copy before extracting a fresh release.

User missions, presets and Saved Games stay separate. A modified bundled TTI-data.json, including imported photos, carries forward as a whole. A legacy data pack beside the EXE still takes precedence. Custom unit icons are retained. Use **Load data pack** to reopen a pack you saved under another name.

### Publishing an update

1. Set the same numeric version in `tti/compatibility.py` and `versions.json`. Optional trailing letters are ordered, so v0.20a follows v0.20.
2. Build with `build.bat` or download the successful Windows workflow artifact. Test the ZIP. Keep the executable, README and complete data folder together.
3. [Create a GitHub release](https://github.com/deadlyfishes/tti-sp-configurator-app/releases/new) in this repository with the matching tag such as `v0.20a`. Attach the generated `TTI-Mission-Configurator-Launcher.exe` and **one** Windows ZIP named `TTI-Mission-Configurator-Windows.zip` or `TTI-Mission-Configurator-v0.20a-Windows.zip` (substitute your tag). Both the flat workflow ZIP and the single-folder local ZIP are supported. Add release notes, mark it latest and publish as a full release.
4. Clients use only GitHub's `/releases/latest`. Commits, standalone tags, drafts, prereleases, source archives and Actions artifacts never initiate updates. The workflow cannot publish a release. A missing or unverified Windows asset disables installation. Do not reuse a version to replace a released build.

v0.19d and older need one manual upgrade to v0.20 or newer.

## What's new in v0.19d

Use the mouse wheel anywhere over a settings list to scroll, including over a dropdown, time field or number. To change a value, click a dropdown or use the keyboard or spinner arrows. Open dropdown lists still scroll and the zone map still zooms.

Settings rows adjust to the available width. The desktop theme uses uniform selection highlights and solid scrollbar tracks on Windows.

## What's new in v0.19c

**Distance Bands** now lists A2G Easy (green), A2G Hard (orange), A2G Helo (purple), A2G Infantry Assault (yellow) and A2G SEAD (light brown). Choose **Focus** to highlight one band and **All bands** to compare them.

**Ground Mission Zones Settings** combines Distance Bands and Zone Validator & Editor directly below Air-to-Ground Missions. Distance Bands opens first. Drag any map to pan, scroll to zoom around the pointer and double-click or use **Reset view** to restore the framing. The map controls only change your view.

**Air-to-Ground Missions → Home Airfield Defenses** opens a searchable, sortable Blue unit pool. Pick an era, select a unit and click **Assign to 1** or **Assign to 2**. The switches apply across eras. **Restore** reverts one assignment, and **Settings table** shows all eight choices together. Aircraft lists use the Bomber icon for the B-17G and Attacker for the Su-24MR.

## What's new in v0.19

Open **Documentation** before or after loading a mission. Start with TTI Overview, search by feature or file, and click a screenshot to enlarge it. **Open workspace** takes you to the relevant controls. **Developer mode** reveals the audit and catalogue snapshots for this session.

**Unload mission** returns to the welcome screen without closing the configurator. Export first to keep your edits. The original MIZ and earlier exports stay on disk.

Player Aircraft now shows **Fighter**, **Helicopter** and **WWII**. AI roles, data pack keys and Lua identifiers stay the same.

## Player Aircraft

Check one or more types above the list to show their combined slots. **All types** clears the type filter. Each count includes all slots of that type in the mission, including disabled slots. Search and **Modified only** narrow the list further.

Click the **Type** header for A–Z, click again for Z–A, then click a third time for mission order. Filtering and sorting only change the view. The availability and start buttons affect visible slots. Clear filters and search to apply those actions to the whole list.

## Georgian Coast v2.8.2a TEST v5

Use **Mission Overview → Validate mission** to check for active roster entries with missing templates, repeated air group indices, conflicting TEST revisions and known settings overrides in older scripts. Notices leave the original mission intact. Install the audited mission scripts in the MIZ to get the runtime fixes. Rebuilding the editor alone cannot update scripts inside existing missions.

Under **Air-to-Ground Missions → Home Airfield Defenses**, enable each position separately and choose Blue defense templates for Modern, Cold War, Korean War and WWII. The mission era determines which choice TTI uses. Hover over a selection to see the exact Lua identifier.

AI Aircraft Loadouts uses the group name even when multiple groups share a unit name. The TEST v5 database includes the Red La-7 and Blue Mirage F1BD. The original payload fields determine which edits are available. Disabled AH-64A references can stay in older pools, but a preset cannot enable a template absent from the mission.

## Earlier appearance updates

Fighter, WWII and attacker icons now use the selected PNG artwork in `assets/classes/`. The OH-58D Kiowa Warrior lists the United States. Multi-country origins display one country per line. Keep using slashes in the data pack editor, for example `China / Pakistan`.

Tooltips now use black text on white. The desktop theme adds workspace icons, clearer focus and selection indicators, and subtle shadows on the mission header and primary actions. Inter Regular and Bold ship with the app under the [SIL Open Font License](assets/fonts/OFL.txt). No font installation is needed.

## Local unit icons

Place local artwork in `assets/unit-icons/` in the source folder or `tti_configurator_data/assets/unit-icons/` in the extracted Windows app. Restart after replacing files. The player list, spawn pools and Zeus workshop use the same artwork. Keep the original aspect ratio. Transparent PNGs with light artwork work well against the dark UI.

Use the lowercase class names `cap`, `attacker`, `bomber`, `wwii`, `transport`, `helicopter`, `unarmed`, `armored`, `mbt`, `aaa`, `sam`, `infantry`, `ship` or `other`. The app looks for PNG, SVG, WebP, JPG and JPEG in that order. If no readable override exists, an empty file such as `bomber.hide` hides that icon. Otherwise the bundled silhouette is used.

The local override folder is ignored by Git. Windows builds include it, so remove any private preview images before distributing a build.

## Unit silhouettes

v0.18e introduces new unit icons and separates large bombers, WWII combat aircraft and main battle tanks. The supplied data pack carries the updated classifications. Existing custom packs remain readable. For older custom packs, use Edit / export data pack to choose the new classes where desired. Aircraft and vehicle role and era filters do not change mission eligibility. Check `assets/ATTRIBUTION.txt` for sources. Confirm rights to the preview artwork before distributing a build.

## Troops in Contact

Open **Air-to-Ground Missions → Troops in Contact** in TEST v3 and later. Automatic events and the F10 force-start menu work independently. Set the time between attempts, simultaneous event limit, aircraft distances, infantry counts, squad separation and smoke markers. Equal minimum and maximum values give a fixed interval, distance or count.

Select at least one spawn reference. Each event picks a reference. **PLAYER** uses an active Blue player’s current position. **POINT** uses the first Blue player’s spawn. **ZONE** ignores distance limits and requires a trigger zone such as `TroopsInContactZone-1`. Ordinary `MissionZone-#` triggers do not count. The supplied Georgian Coast TEST v3 mission defaults to PLAYER and has no TIC zones.

The editor changes only settings present in the mission. Older missions need the corresponding TTI scripts and settings to support these features.

## Mission compatibility

Hover over the compatibility line to see which MIZ is open and where the declaration was checked. A version in the filename alone cannot verify compatibility. The header compares the loaded MIZ with this configurator offline. Older missions without a declaration show **Unverified** and still undergo normal checks. Invalid declarations, an unsupported settings format or a higher minimum configurator version stop import. The first configurator that performs this check is v0.18a. Older builds cannot enforce a requirement added later.

Keep the following block at the end of the embedded `l10n/DEFAULT/Mission Settings.lua`. Appending it preserves existing line numbers for presets. Leave it out of the editable settings list. The app reads it from the mission even when Saved Games loading is enabled.

```lua
-- TTI Mission Configurator compatibility (maintainer only)
tti_mission_version = "2.8.2a"
tti_mission_status = "TEST"
tti_mission_revision = 5
tti_configurator_min_version = "0.18"
tti_configurator_format = 1
```

1. For each TEST build, match the revision to the filename. Use RELEASE and revision 0 for the final build. Keep the version at 2.8.2a for this cycle.
2. Raise the minimum only when a mission needs a newer configurator. Bump the format only for incompatible changes to how settings are read or written. Add support for a new format in the app before shipping it.
3. Update `versions.json` on main when publishing builds. Set `mission_test` to the latest test version and revision, or null. Set `mission_release` to the public version string once confirmed. Set `configurator` to the latest source version.
4. Mission compatibility is checked locally. The configurator updater never reads a development branch and sends no MIZ data.


## Ground Mission Zones Settings

### Distance Bands

The first tab opens a visual editor with a live map. Drag either handle or enter an exact minimum or maximum in nautical miles. Drag the colored bar to move both limits together. Each slider uses its own labeled scale. Drag the maximum to the right edge and release to expand the scale, or type a larger value. Select **Ignore distance band limits** to ignore the limits while retaining both values. **Reset** restores the imported band and its checkbox.

Counts show mission zone centers inside each range before runtime exclusions such as active or completed missions. Use **Settings table** for the original fields, or **Open full map** to see overlapping rings. Zoom to 15 NM for short ranges or fit all mission zones. Hover to measure distance and see which ranges include a location. Use the checkboxes to isolate ranges without changing the mission. Random ranges have no ring.

Click **Focus** on a range to see green dots for matching zone centers and gray dots outside the limits. Select a zone from the nearest-first list to locate it. **All bands** restores the comparison view. Choose separate starting references for fixed-wing and helicopter missions and set the carrier update interval. The preview uses starting positions. Actual carrier movement and runtime zone availability can change the result.

### Zone Validator & Editor

Open a TTI MIZ and select **Ground Mission Zones Settings → Zone Validator & Editor**. Verify numbering checks for a continuous sequence starting at MissionZone-1, regardless of the order of trigger entries. Search the list or select a row to locate its center in the north-up preview. See **How to edit ground mission zones** for DCS editing instructions.

- **Add missing zones** fills gaps up to the highest existing number. Each new zone gets a unique ID and copies the nearest numbered original, preferring the lower number on ties. Review each new position in DCS for terrain, roads, other triggers and mission logic. The map shows zone centers. Click a point to select its numbered zone.
- **Delete zones** removes the requested count from the highest numbers down. **Delete all except MissionZone-1** keeps one template for a rebuild. Filters never change which numbers are removed. Check the confirmation list before proceeding.
- **Map edits cannot be undone individually.** Each confirmed operation first exports a timestamped backup MIZ of the current state, including pending edits, to TTI Zone Backups beside the source or a folder you choose. If backup fails, nothing changes. Open that file to recover. Use Export MIZ to save the edited layout to a new file. Presets and Saved Games Lua exports exclude zone changes.
- Keep your persistence files separate. Check old saved progress and any custom trigger references before using a different layout. No scripts or persistence files are automatically rewritten to match zone changes.


**Standard Mission Options** lets you enforce 25 DCS settings in the exported MIZ. Check Enforce before changing a value. An enforced Off or zero overrides the pilot setting. Clearing Enforce removes the override. DCS players who select “No force from mission, use mine” can ignore these overrides. Presets, recap and reset include mission options. Saved Games Lua export does not carry DCS mission options.

Existing unrecognized values are preserved. The extended F10 editor and Supercarrier IMC switch are not implemented. Non-auto spotting dot values are shown by DCS number because their individual labels could not be verified.

Easy, Hard and SEAD use `mainBlueAirbase`. Helicopter and Infantry use `mainBlueAirbase_helo` when available, otherwise the main reference. A nearby airfield supplies the label. If the main reference is absent, the map can use a marked player airfield estimate. Distances use DCS grid coordinates. The offline coastline is approximate and may omit small islands or inland water. Confirm terrain and placement in the DCS Mission Editor.

Map data comes from Natural Earth 1:110m public domain outlines distributed with GeoPandas 0.14.4, projected using terrain parameters from pydcs 1.0.0. Only the resulting JSON is needed at runtime.

The photo controls are on the left of the footer. **Support this project** offers [Ko-fi](https://ko-fi.com/throughtheinferno) and [Patreon](https://www.patreon.com/throughtheinferno).

**Zeus Commands Workshop** is a separate clipboard workspace. Open your TTI SP MIZ, search for a unit such as `F-16` or `red Su-27 CAP`, then click the desired row. Paste into a new F10 map marker in DCS and remove the marker to run the command. See [Zeus Commands](reference/Zeus-Commands.txt) for filters and availability.


Native desktop editor for Through The Inferno Single Player. Tested against the supplied Georgian Coast v2.8.2a test mission. No Lua execution is performed by the application.

## Player aircraft photos in v0.15a

The Player Aircraft detail panel uses 52 offline images for 64 simulator IDs. Custom photo imports and other data pack selections take priority. The Huey keeps its original image. See [photo sources](reference/Player-aircraft-photos.txt) for links and licensing notes.

## New in v0.15

Open **Weather & Time** for cloud thumbnails, manual weather, editable mission time and live or pasted METAR previews. Open **Aircraft Liveries** to choose a Blue or Red AI skin from the combined CJTF catalogue or type a custom ID. Use **Export MIZ** to save embedded changes. See the [workspace guide](reference/Weather%20and%20Liveries%20v0.15.txt) for coverage, limitations and data credits.

Long dropdown choices wrap across lines. Section and spawn pool selectors also expand the selected label. Player Aircraft draws each start label once while keeping its text available for sorting and search.

## Windows quick start
1. Install Python 3.12 (64-bit) with the Python launcher.
2. Extract this project ZIP. Double-click run.bat to install dependencies and launch.
3. Open a .miz (the original test fixture is included in tests/fixtures).
4. Browse settings by category, search by exact variable or pool, edit values and toggle checkboxes.
5. Save JSON presets if desired. Validate. Export MIZ to a **new filename**.
6. Open the exported mission in DCS Mission Editor and test it before distributing.

## Build a standalone Windows executable
Double-click `build.bat` on Windows with .NET Framework 4.8. The small `build/TTI-Mission-Configurator-Launcher.exe` always installs the latest public GitHub release. Use the ZIP to test unpublished builds. Each successful build creates and verifies **`build/TTI-Mission-Configurator-Windows.zip`**, replacing the previous ZIP. Share that file with testers. They can extract the entire folder and run `TTI-Mission-Configurator.exe` without installing Python. The ZIP contains one folder with the executable, a one-page `README.pdf` and the `tti_configurator_data` folder. Keep these together. Each build replaces the generated app folder in `build/TTI-Mission-Configurator/`. GitHub Actions also builds the app on Windows and runs the tests. This is an unsigned development build.

## Saved Games

Choose **Load mission settings from Saved Games** on Mission Overview or General Mission Settings. The checkbox controls the exported MIZ. Both the v2.8.2a_v2 Lua resources and older paired DO SCRIPT triggers are supported.

With the checkbox on, use **Export Saved Games**. The 13 scripts must be directly inside `%USERPROFILE%\Saved Games\DCS\TTI SP Mission Settings\` or the equivalent folder in your active DCS profile. The default loader requires persistence-style file access for `lfs.writedir()` and `dofile()`. Saving completed mission zones remains optional. Only load trusted Lua files. See [Saved Games setup](reference/01%20-%20Saved%20Games%20setup.txt).

## Scope
- Reads the 13 actual embedded scripts, validates matching Mission Editor/runtime copies and preserves unchanged source. Includes all supplied settings and docs as references. Imported mission is authoritative: the CTLD/CSAR max enemy group value differs (15 embedded vs 5 external).
- Discovers supported simple Lua booleans, numbers, strings, and individual literal-string table rows, including commented entries. Complex records such as CTLD BuildablesCtldList and arbitrary expressions are preserved but not editable.
- Search is per category. Check values for enabled/disabled units; free-text values are editable by double-clicking. Documented enumerations have dropdowns; numeric values have editable spin boxes; mission distance bounds use nautical miles. Passenger-facing names are editable in reference/setting_labels.csv. The application keeps the original Lua identifiers internally.
- Supports removing existing complete client groups with conservative direct-name and ID reference checks; no new slots, move/clone, loadout editing, or automatic era-based aircraft filtering. Removing groups may still affect scripts that reference names dynamically; test in DCS. Remaining original group/unit IDs, coordinates and loadouts are retained and group's numeric array indices compacted.
- Validation covers scalar syntax, common Min/Max pairs, selected enums, newly emptied pools and locked slots. It is not a full DCS database/module/dependency validator. No dynamic runtime or asset-pack validation.
- Presets are schema/line/identifier-bound; later mission releases can require preset recreation. The app rejects incompatible or inconsistent trigger layouts instead of guessing.
- Only mission archive entry is rewritten; other entries are copied without changing their uncompressed bytes. Original MIZ is never overwritten. Existing external settings folder is not overwritten.
- Original generic vector icons only; no third-party photos were bundled. No network requests or photo cache are needed.
- Does not edit DCS installation files, mission persistence saves, or external game configuration.
- Linux offscreen Qt smoke test and round-trip tests passed; Windows packaging and actual DCS gameplay have not been tested.

## Tests
Install optional Lua syntax validator: python -m pip install lupa
Run: python -m unittest discover -s tests -v
The included test mission is used automatically. TTI_TEST_MIZ can override it.
The syntax test compiles Lua 5.1 chunks without executing them.

See reference/AUDIT.txt, test-results.txt and screenshots for verification.

## v0.3 roster editor
Choose ground/air, era and individual pool. The left list shows active templates, the right list shows eligible additions parsed from the four embedded database scripts. Multi-select and use Add/Remove. Existing commented lines are toggled; genuinely new entries are inserted into the selected table and saved in presets. Candidates are restricted to the appropriate coalition, domain and template families already represented in that pool. Database types are shown with exact template IDs to distinguish loadouts. The era selector chooses a settings file; candidate lists are not a historical-era or paid asset-pack compatibility guarantee. Existing units not recognized by the conservative database parser remain visible and removable, but cannot be re-added until recognized. No database script is rewritten.

Duration settings identified as seconds are shown as minute and second inputs, retaining seconds in Lua. Spin buttons use high-contrast plus/minus artwork.

### v0.4
Bulk aircraft selection affects all editable slots (including filtered-out rows); required slots remain enabled. Roster labels use database aircraft/unit types, role and origin metadata where available, and recommended eras from the bundled original TTI spawn lists, not historical restrictions. Aircraft without a database match use an explicitly labeled general estimate. Generic original icons are used offline; no third-party photos are bundled. Origin metadata is partial. Windows and GUI testing remain pending for this revision.

### v0.5
Reads actual group-level names and constituent DCS unit types, including literal multi-unit groups and ground-unit aliases. Missing/commented-out template references are labeled unavailable; original settings are preserved and these references cannot be added as new roster entries. Offline family reference photographs with author/license/source information are shown in player slots and roster thumbnails and selection panels. Unphotographed types retain a clearly labeled generic icon. See Documentation > Photo credits and Catalogue coverage, plus CSV reports in reference. Country and role metadata remain partial; DCS in-game runtime verification and Windows executable build remain untested.

### v0.6 — editable presentation data
Open a mission and choose **Edit / export data pack**. Settings names and descriptions and unit names, roles, countries, optional era overrides and existing photo associations can be edited. Stable IDs are read-only. Export JSON to share with the maintainer; Apply to app changes the current session only. Use **Load data pack** to reload an exported file. To load it automatically on startup, name it TTI-data.json and place it beside app.py (source) or in `tti_configurator_data` (Windows build). An existing custom pack beside the executable still takes priority. TTI-data.example.json is an editable example generated from the supplied mission. The data pack never changes mission values, group IDs, eligibility, triggers or Lua; those are still read from the MIZ. Empty era uses default recommendations. New IDs not present in the pack fall back to discovery. Photos are the existing 39 verified Wikimedia Commons assets, not new downloads. Adding new photo files or updating the image manifest still requires an asset update. The data pack is presentation-only; changes to the mission schema may still require an application update.

### v0.7 — player aircraft availability

All 70 client aircraft in the supplied Georgian Coast mission are individually selectable, including three previously reference-locked aircraft. Select None clears every slot; the editor displays a warning and validation prevents export until at least one is enabled. Export removes deselected complete player groups, preserving all other archive members. Mixed AI/client groups in other missions remain protected from whole-group deletion. References in scripts or triggers are not rewritten; the mission author is responsible for any dependencies. Expanded metadata for additional aircraft, armor, radar, infantry and ships; ambiguous generic units remain uncatalogued and editable via the data pack.

### v0.8 — mission-specific navigation and image customization
General Mission Settings includes era and shared controls. Air-to-Air Missions contains A2A settings, AI skill, EWR and aircraft spawn pools. Air-to-Ground Missions contains ground settings, objectives and ground spawn pools. Random Air Traffic retains settings and pools; Carrier Settings includes moving-carrier reference controls. CTLD & CSAR includes logistics controls and era-specific hostile rosters. No settings values or template names are altered by navigation.

Select a player aircraft or any roster unit, then click **Change photo…** and choose a local JPEG, PNG, WebP or BMP. The image is resized and stored as JPEG inside the data pack. Save data pack (default TTI-data.json in tti_configurator_data or beside app.py) to persist and share your photos; Load data pack imports them. In the data pack editor, select a row on Units and click Import photo for selected unit, or choose Automatic / default to return to the built-in photo. Only choose images you have rights to redistribute. Imported photos are marked as user-supplied. JSON has no executable or mission content. Existing schema-1 packs are accepted. No internet is required at runtime.
Additional individually licensed Wikimedia and public-domain DVIDS imagery is bundled. See Photo credits in Documentation. Catalogue coverage is under Developer mode.

### v0.9 — mission workflow and QoL
- The bundled TTI-data.json comes from the user's uploaded schema-1 pack: all 401 unit records and 353 setting names are unchanged; all 353 descriptions were revised. The separate data pack is identical to the bundled file. Back up your existing data pack before replacing it. No photos or era overrides were replaced.
- Automatic starts appear first in Air-to-Air and Air-to-Ground. Distance Bands opens first under Ground Mission Zones Settings. Air missions do not have a separate distance-band setting in the fixture. General settings separate support/notifications.
- Convoy settings & rosters combines the two enemy convoy quantity controls, map markers, autostart and the matching era roster. The quantity applies across eras, not per template. Friendly ground convoy has a roster but no exposed configurable quantity. Reinforcement quantity and related settings are in Reinforcement settings; the actual reinforcement roster is hardcoded in Ground Missions.lua, outside the 13 settings files. It is not rewritten.
- Basic mode hides selected technical controls; Advanced reveals every discovered scalar. Search locally or use Global search to find scalar settings across all pages (including advanced settings). Double-click a result to navigate. Modified only shows differences from imported values (including removed/added roster entries and disabled slots). Collapse/expand remembers the subsection while the app is open. Reset selected restores a scalar, slot or selected templates. Section reset restores the current scalar section or current pool, including its associated convoy settings. It does not reset other eras or the data pack.
- Dependent controls are disabled when a verified parent setting makes them inapplicable. Their values are preserved; no automatic changes are made. Dependencies are partial, not a complete runtime rules engine.
- Overview shows era, configured persistence flag, active slots, modified entries, new templates and structural validation. These are configuration indicators, not runtime guarantees. The original mission has a later persistence assignment to true, so the checkbox may be overridden in DCS. See Documentation > Persistence setup (v0.9) for steps and security implications. The linked original Google document was inaccessible; instructions were derived from the actual supplied mission script.
- Original MIZ export core, scripts, template identifiers and source reference files remain unchanged. The Windows build script and workflow bundle the data pack in tti_configurator_data. App source and tests are bundled; no compiled Windows executable is included because the authoring environment is Linux.

### v0.10 — mission identity and compact units

- The persistent header reads the actual theatre from the imported mission and the version from the filename (e.g. v2.8.2a, excluding _test). The mission name comes from the filename before that version. Missing or unrecognized metadata is labeled Unknown.
- The cover is resolved from DCS's briefing image resource keys and mapResource, without extracting archive paths or executing mission Lua. The supplied Georgian Coast mission resolves to Caucasus and l10n/DEFAULT/TTI-GCR-Image-Cover.jpg. A user-assigned image takes precedence; otherwise original illustrative terrain artwork is used when no readable briefing image exists. The overview displays a larger version. Use Change mission image / Restore default image and Save data pack to retain a custom image. The override is keyed by mission name and terrain, not by version, so later releases with the same name and terrain can reuse it. It never modifies the MIZ.
- The header era selector edits the actual mission_era Lua field, updates the settings page and switches the default era in the roster browsers. The separate roster era selector remains available for browsing another era without changing the mission. No aircraft or roster edits are performed by changing era. Preset load and resets resynchronize the header.
- Lists use compact original SVG silhouettes rather than photographic thumbnails. Selected units retain full detail photos and existing photo credits and customization. Classifications include CAP, Attacker, Bomber, WWII, Transport, Helicopter, Infantry, Unarmed, Armored, MBT, SAM, AAA, Ship and Other. They are display-only; some mixed-role and uncommon units require manual review. Use the classification filter or edit the optional classification field in the data pack editor. Unknown origins have no flag; multiple identified origins can display up to three flags. The locally drawn small flag icons are simplified origin markers, not exact historical flag specifications or coalition indicators.
- The data pack preserves all 353 v0.9 settings records and all 401 original unit metadata records. Optional classification and mission_images fields are supported; v0.9 data packs can still be imported. Older app versions may reject the added fields, so retain a v0.9 backup.
- The original archive fixture, core export engine, source settings, all photo assets and attribution are unchanged. Tests cover identity, image resource resolution, classifications, era changes, filtering, photo overrides, Lua compilation and round-trip MIZ exports. Windows executable packaging and DCS gameplay remain untested on this Linux authoring environment.

### v0.11 — mission settings recap
- Mission Overview now has Overview, Settings Recap and Changes tabs. Recap is regenerated from the imported mission and pending edits when opened, and includes all discovered settings, five distance bands, aircraft slots and all era-specific pools (including inactive-era pools). Expand sections and select an entry to read its details; double-click a row to navigate to its editor. Copy or export a UTF-8 report.
- Changes compares imported settings/slots/pool membership with pending changes, not the most recent saved file or a stock TTI preset. A roster replacement with the same count still registers as a change.
- The recap displays configured values and known UI dependencies, not runtime state. TTI scripts may override settings; DCS and mission execution were not tested. Performance notices come from the supplied mission settings comments and performance guide.
- MB-339 is Attacker (advanced trainer/light attack), plus targeted classification corrections. Generic fortifications remain Other and reconnaissance aircraft can be Other. All 401 records and 353 setting metadata records are retained. User-customized images/eras were preserved; the separate data pack is presentation-only.
- Six additional individually verified Wikimedia photographs were bundled (see reference/Photo research v0.11.txt). The broad search was rate-limited; not all gaps are filled. Existing custom photo editor remains supported.
- Core export implementation and fixture unchanged; Linux offscreen Qt tests and supplied MIZ round-trip checked. Windows executable not built or tested here; use the existing Windows build script or workflow.


### v0.12 preview — AI aircraft payload editor
The new AI Aircraft Loadouts page reads literal shared payload tables from the two embedded Blue/Red AI database scripts. Search, coalition filtering, quantities, reset, same-type copy and standalone database export are available. MIZ exports replace only changed AI script entries, retaining the original archive and player aircraft.
This is a preview: options are limited to store IDs already observed for the exact aircraft/station in the imported templates, not a complete Quaggles compatibility catalogue. The catalogue, friendly weapon names, preset persistence, new station insertion and runtime testing are pending. Empty removes the entry; restore imported defaults before re-adding it. Complex or nonliteral payload definitions are not supported. No Windows binary is included.

### v0.12 layout update
Pylon table receives remaining vertical space; auxiliary aircraft settings are collapsed by default and arranged in a compact grid. Aircraft list width is adjustable and action buttons share one row. No export or data logic changes.

### v0.12b partial preview
Searchable station-specific store selection, insertion/removal of observed stations, and exact CLSID export. The bundled store-catalog.json is derived from the fixture (not a complete DCS catalogue). Unknown GUIDs are explicitly identified; no guessed names are assigned. Quaggles reference: https://github.com/Quaggles/dcs-lua-datamine . Repository download was blocked by DNS in the build environment. GUI tests require PySide6, unavailable in that environment. See test-results.txt.

### Empty station display update
Missing entries display **Empty**. The literal simulator identifier `<CLEAN>` displays **Empty (explicit CLEAN)** and remains distinct in exports. No new compatibility mappings have been added.

### F-104G metadata update
Adds Lockheed F-104G Starfighter display information and searchable friendly names in the AI template panel. The supplied Blue/Red Lua templates were checked for exact type registration; no mission payload or compatibility data was changed. Generic aircraft illustration remains until a photo is supplied.

### v0.12c — manual simulator identifier entry
In AI Loadouts, select Manual CLSID Entry… directly below Empty on any discovered station. Paste a simulator identifier and confirm. Unknown identifiers appear as Unverified and are not added to the built-in compatibility catalogue. Cancel keeps the existing selection. Empty removes the station entry; explicit CLEAN stays distinct. Player aircraft are untouched. Ground labels, F-104 Starfighter naming, and hidden A2A initialization templates are retained.

## v0.13 aircraft backgrounds
The desktop rotates four U.S. Navy and Air Force photographs and five DCS World screenshots by deadlyfishes every 45 seconds. Use Previous and Next to browse, Pause to keep a favorite, or Hide photos for a solid background. The preference is saved locally, separate from MIZ files and presets. Editor pages use extra dimming. Mission image still controls your mission artwork independently.

The public-domain photographs are distributed as resized JPEGs. See [Photo credits](reference/Photo%20credits.txt) for the original Wikimedia Commons links and licensing details.

* F/A-18 Hornet, USN, PH3 Jayme Pastoric
* F-14A Tomcat, USN, Cdr. David Baranek
* F-16 Fighting Falcon, USAF, MSgt Benjamin Bloker
* F-15 Eagle, USAF, SSgt Jeffrey Allen

The appearance of U.S. Department of Defense visual information does not imply or constitute DoD endorsement.

## v0.13b
In AI Aircraft Loadouts, open CLSID reference to search across aircraft. Select a row and press Ctrl+C, double-click, or use Copy CLSID. Paste into Manual CLSID Entry. Copying leaves the mission unchanged. Reopen to refresh manual IDs. Mission marks imported AI payload IDs, Catalogue marks other bundled entries, and Manual marks additional current edits. The reference combines TTI data with a pydcs snapshot (assets/reference/NOTICE.txt). It cannot guarantee coverage of every DCS release or mod. Manual entries bypass compatibility checks.

Join Discord and TTI Website open your default browser from the permanent bottom bar.

## v0.13c
Click Player Aircraft headers to sort, reverse, then restore mission order. Available groups enabled slots first. Settings tables support the same cycle for Setting, Category and Description. Sort choices are kept per section during the session. AI Aircraft Loadouts and spawn rosters have alphabetical order menus. Sorting only changes the display. Station numbers and the mission's internal order stay unchanged.

## v0.13d
Five original DCS World screenshots by **deadlyfishes** join the four public-domain photos. These screenshots are credited separately and are bundled with permission. Click Previous from the first photo to see the Kabul screenshot.

## v0.13e
The aircraft detail panels now include supplied La-7 and XF-104 images. The XF-104 illustrates the Starfighter family for F-104G. Custom photos still take priority. Image authorship and redistribution terms were not supplied.

## v0.13f
Player Aircraft uses TTI recommendations for 64 DCS aircraft types. See Player Aircraft in Documentation. A custom data pack can override these labels. Unlisted types retain the previous fallback. The recommendations do not restrict slots or modify AI spawn pools.

## v0.14
See [Operations guide](reference/Operations-v0.14.txt) for RAT filters, wind over deck, Blue and Red AI liveries, and hot or cold player starts.
