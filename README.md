![Through The Inferno Mission Configurator for DCS World Single Player, with an F-16C Viper over the city](docs/releases/v0.20d/hero.jpg)

# TTI Mission Configurator

**Fly a cold-start Hornet off the carrier at dawn, or take an Apache out for a short mission close to home.** This free Windows app lets you customize **Through The Inferno Single Player** missions for DCS World without editing Lua. Choose your aircraft, bring in live weather, set the opposition and export a new `.miz` while keeping your original mission intact.

**[Download the Windows launcher](https://github.com/deadlyfishes/tti-sp-configurator-app/releases/latest/download/TTI-Mission-Configurator-Launcher.exe)** · **[Portable ZIP & release notes](https://github.com/deadlyfishes/tti-sp-configurator-app/releases/latest)** · **[Download TTI missions](https://throughtheinferno.com/single-player-missions/)**

[Join Discord](https://discord.gg/throughtheinferno) · [Ko-fi (one-time support)](https://ko-fi.com/throughtheinferno) · [Patreon (monthly support)](https://www.patreon.com/throughtheinferno) · [Quick start (PDF)](Documentation/Quick%20Start%20Guide.pdf)

> **Windows SmartScreen**
>
> The launcher and configurator are currently unsigned. If Windows shows **“Windows protected your PC”** for an unrecognized app, select **More info** to check the filename. Choose **Run anyway** only if the option appears and you trust the download from [official TTI releases](https://github.com/deadlyfishes/tti-sp-configurator-app/releases/latest). If Defender identifies a specific threat, stop and leave the file quarantined.
>
> **Prefer to inspect the files first?** The [portable ZIP](#portable-zip) lets you review and scan the contents without running the launcher. It contains the same unsigned configurator, so SmartScreen may still appear.

## What’s new on main

The screenshots and guides show the latest source on `main`. The launcher and portable ZIP install the [published Windows release](https://github.com/deadlyfishes/tti-sp-configurator-app/releases/latest), which may have fewer features.

- **Find a setting** with **Ctrl+Shift+F**. Press **F1** to see requirements or **Ctrl+D** to pin a favorite.
- **Undo** a mission edit with **Ctrl+Z**. Use **Ctrl+Y** to redo it. Advanced settings remain available in the same layout.
- **Review changes** with **Ctrl+Shift+R**. Orange **Pending edits** means there are changes to export. Green **MIZ exported** means the current setup matches your exported copy. Check validation warnings separately.

[Setup and Configuration PDF](Documentation/Setup%20and%20Configuration%20Guide.pdf) · [Mission Features PDF](Documentation/TTI-SP-Mission-Features-Guide.pdf) · [Browse mission features online](docs/mission-features.md)

| Find settings and check requirements | Review edits before export |
| --- | --- |
| [![Setting finder](assets/guide/finder.jpg)](assets/guide/finder.jpg) | [![Pending mission changes](assets/guide/changes.jpg)](assets/guide/changes.jpg) |

## Choosing a theme

![Choose a theme in the Configurator](assets/guide/themes.jpg)

Select **Themes…** beside **Check for updates** in the sidebar. Click a tile to preview the welcome screen or your open mission. **Apply theme** remembers the look on this computer. **Cancel** or **Esc** restores your previous selection. Choose **Original** to return to the default. Themes leave mission data, map symbols and exported files unchanged. The launcher and simulator styles are independent interpretations using local fonts. **Art credits** lists the [artists, sources and licenses](assets/themes/CREDITS.txt) for the special editions.

The gallery includes **Red & Black** in Original. Falcon BMS 4.37, Assetto Corsa · CM, War Thunder, ARC Raiders and League of Legends include a shortcut bar when a mission is open. Reference names identify styles in the picker. The workspace uses TTI branding throughout. Gun Nut remains available under Legacy while it is your saved selection. Applying another theme retires it from your picker.

Use the category selector in **Themes…** to browse Aircraft, Games, Desktop and other styles. The F/A-18C, F-16C, F-14 and Su-27 themes display matching photographs and instrument overlays. Aircraft selection in the mission is independent of this preference.

To use your own screenshot, select a tile, click **Choose screenshot…** and choose a JPG, PNG or WebP file. **Apply theme** saves the local file path for that theme. **Reset image** restores its default background. **Cancel** discards pending image and style changes. Keep the file in place. If it moves or becomes unreadable, the default returns. **Show photos** restores backgrounds if they were hidden. The Configurator never includes your theme screenshots in a mission export.

## Moving aircraft, bases and mission objects

**Start in the Configurator.** Use **General Mission Settings → Mission map** for Blue bases, enemy air spawns, bomber targets, tanker and AWACS tracks, and supported carriers. Drag a point, select **Apply position** and repeat for each point. For a player slot, use **Player Aircraft → Move to airbase**. Save a copy with **Export new MIZ**.

**Before moving your start**, consider how the mission was designed. The mission designer places objectives, support assets and enemy spawns around the original Blue airbase. Moving a player slot can change flight times and exposure to threats. Moving the Blue reference can change which zones fall inside the mission distance bands. The objectives and support tracks stay where they were. For the intended pacing, start near the original base. After a move, check **Ground Mission Zones → Distance bands**, tanker coverage and the red enemy spawn rings. Moving the helo reference carries its linked FARP.

**Move the ATIS relay with Main Blue.** In **General Mission Settings → Mission map → Blue bases**, select **mainBlueAirbase** and a Blue field. In Dynamic ATIS missions, **Auto** prefers a free helicopter pad, then a compatible shared ramp. Pick a stand to override Auto. The purple ring previews the relay. **Apply position** and **Undo map move** affect the base and relay together. If no stand is available, free one or choose another field.

Use **Export new MIZ** and check clearance and radio reception in DCS. The reporting field and tower frequencies follow Main Blue. Moving a player slot or the helo reference leaves the relay alone. Fixed ATIS missions keep their original relay. Normandy and Mariana Islands WWII have no main ATIS.

**When to use the DCS Mission Editor.** Use it if you prefer, or when adding new slots, reshaping numbered ground zones or rebuilding convoy routes. Open a copy and save it under a new name. Reopen that MIZ in the Configurator to review your changes.

**Multiple slots of the same aircraft.** For two F-16 slots, create two separate groups in the DCS Mission Editor with one Client aircraft in each. Give each group its own name and parking spot. Reopen the MIZ in the Configurator to adjust each slot independently. If you use channel linking, link up during play.

## Mission map and aircraft profiles

Open **General Mission Settings → Mission map**. Select a layer and an object, then drag the orange target or enter coordinates. **Apply position** stages that change. **Undo map move** steps back through map edits. Use **Export new MIZ** to keep them. General presets and Saved Games Lua files omit these positions.

![All tanker legs with CAP spawns, ground zones and Main Blue](assets/guide/tankers.jpg)

* **Tankers and AWACS** show connected tracks as you drag. On the tanker map, cyan dots show ground mission zones, red rings mark enemy CAP spawns and the gold diamond marks Main Blue. Use **Tanker aircraft types** for boom or drogue assignments. Verify mod type IDs and fuel in DCS.
* **Enemy bombers** shows the possible approaches to waypoint 1. The dashed orange line links the bombing task to its target. The flight continues to waypoint 2. Only CPS selections show a dashed line home.
* **Blue bases** lets you move the main reference to a Blue airfield. Moving the helo reference carries its linked FARP offset. Select the FARP separately to fine-tune it. In Dynamic ATIS missions the main radio relay follows Main Blue.
* **Carrier tracks** appear for supported missions. Cold War Germany supports carrier operations in Hannover. Ramstein is inland and excludes them. The mission map and kneeboard use the embedded map variant. Moving the first point carries escorts and linked deck starts. Check water depth and the wind-over-deck route in DCS.

### Move a player aircraft

In **Player Aircraft**, choose an eligible single-aircraft land slot and select **Move to airbase**. Click a plane icon or choose a Blue or neutral field from the list. The selected icon turns gold. Choose a compatible free ramp stand and confirm. Red rings mark enemy spawns. Stay near Main Blue for predictable distance bands and check parking clearance in DCS.

![Airfield icons and enemy air spawns](assets/guide/airfields.jpg)

### Reuse your aircraft settings

1. Choose **Player Aircraft → Aircraft options**. Edit the available module settings, stores, radios, fuel, countermeasures or livery. **Save aircraft profile** writes a JSON file with all editable values or only your edits.
2. Open another MIZ and select the same aircraft type. Use **Load aircraft profile**. Review the differences and any skipped fields. Check callsigns, tail numbers and datalink IDs before copying them.
3. Choose **Copy selected values → Apply to aircraft**, then **Export new MIZ**. Ordinary mission presets omit these aircraft options. Select **Export number** and enter a label such as Viper for a name like `Mission_[Viper-001].miz`. Date and time, random ID and label only are also available.

**My modules** reads a local DCS installation or `autoupdate.cfg` with your permission. Check the results manually. Installed files can include trials and disabled modules and cannot verify purchases. Filtering the view leaves the roster unchanged. **Enable only checked aircraft** changes it after confirmation.

[Setup and Configuration Guide](Documentation/Setup%20and%20Configuration%20Guide.pdf) · [Mission Features Guide](Documentation/TTI-SP-Mission-Features-Guide.pdf)

## Visual Blue bullseye editor

Load a mission and choose **General Mission Settings → Blue bullseye**. Click the map to place the orange target or drag it to adjust. The yellow diamond marks the start. The distance in nautical miles and the coordinate readout update as you move.

Drag the background to pan, scroll to zoom at the pointer, or select **Reset view** to fit the start, mission zones and bullseye. For an exact location, choose a reference or type DCS X and Y in metres.

Select **Apply position** before switching sections. **Restore original** undoes the edit. **Export new MIZ** saves the point in a new mission and refreshes the second kneeboard page in **Mission settings** mode. The point stays fixed even when a carrier moves.

[![Blue bullseye on the offline map with distance and coordinates](assets/guide/bullseye.jpg)](assets/guide/bullseye.jpg)

## Also available since v0.20h

Release missions can now open with an empty revision field. Test missions still require a positive revision number.

[Download the latest launcher](https://github.com/deadlyfishes/tti-sp-configurator-app/releases/latest/download/TTI-Mission-Configurator-Launcher.exe) to get both new links, even if you already updated the app. Use **GitHub Releases** in the launcher for release notes and downloads. **Download TTI SP Missions** opens the [mission downloads](https://throughtheinferno.com/single-player-missions/). Choose a map, extract the download and open the .miz in the configurator.

Under **Air-to-Ground Missions → Automatic starts**, choose which tasks start automatically. Mission Sequence mode and its six limits are hidden. Loading an older preset skips those settings and keeps the other supported edits. Exporting preserves any legacy sequence values in the source mission.

## Wind limits

Under **Weather & Time → Wind limits**, fetched and pasted METARs use **50%** of the reported surface wind by default, then cap it at **25 kt**. An 18 kt report gives 9 kt. For unadjusted reports, set 100% and clear the Surface checkbox. A 25 kt surface wind is already strong. DCS calculates the 1,600 ft layer, which can exceed 50 kt in those conditions. The preview shows a rough estimate.

Set individual limits in knots for the surface, 2,000 m and 8,000 m. Upper limits start off. Manual speeds use m/s and skip the multiplier. **Apply limits to current winds** caps existing values. Opening a MIZ or loading a preset preserves its winds. Preferences are local and only the resulting speeds go into the mission.

## Kneeboard Workshop & mission guide

**Refresh your two kneeboard pages without changing the mission.** Load a MIZ and select **Export new MIZ**. Give the copy a new name. In the default **Mission settings** mode, even a zero-edit export updates Radio & TACAN and Weather & navigation. Open **Kneeboard Workshop** to preview either page or save the selected JPG.

Page two shows start time, clouds, temperature, visibility, QNH and three wind layers, plus the home reference and Blue bullseye in DDM, DMS, decimal degrees, MGRS, UTM and DCS X/Y. The start uses the main Blue reference or the selected carrier at mission start. Unsupported projections retain DCS X/Y.

The [Blue bullseye editor](#visual-blue-bullseye-editor) changes only the loaded mission. Presets and external Lua settings omit this map edit.

[![Weather and navigation preview](assets/guide/navigation.jpg)](assets/guide/navigation.jpg)

[![Kneeboard Workshop with the Georgian Coast radio sheet](assets/guide/kneeboard.jpg)](assets/guide/kneeboard.jpg)

- **Mission settings** reads supported radio channels, TACAN, ICLS, enabled services, mission time, era, cloud base and QNH. Tanker speeds are true airspeeds when labeled KTAS. Support may wait for a player to spawn.
- **Standard TTI reference** uses the same multi-map card in every mission. **Save JPG** also works for individual mission packages.
- **Keep original** preserves your kneeboard. Standard mode removes the generated weather page. Both generation modes leave unrelated pages untouched.
- **Saved Games** settings can change after export. Re-export the MIZ with matching settings to refresh the image.

### Three offline manuals

**Documentation → PDF guides** opens any of the three guides in your PDF viewer before or after loading a mission. The installer and portable ZIP put these files in **Documentation** beside the EXE.

- [Quick Start Guide](Documentation/Quick%20Start%20Guide.pdf) covers installation and your first flight.
- [TTI SP Mission Features Guide](Documentation/TTI-SP-Mission-Features-Guide.pdf) covers F10 menus, missions and editor tasks.
- [Setup and Configuration Guide](Documentation/Setup%20and%20Configuration%20Guide.pdf) covers optional file access, persistence, custom units, map edits and workspace settings.

### TTI SP Mission – Features Guide

**[Read the illustrated guide on GitHub](docs/mission-features.md)** or open **Documentation** before or after loading a mission. Search for **First sortie**, **JTAC**, **Troops in Contact**, **Zeus**, **Convoy1** or **CPS_HELO**. The illustrated guide walks through the F10 menus and DCS Mission Editor. Some older screenshots show earlier menu labels. [Original TTI SP tutorials](https://drive.google.com/drive/folders/177ydPq1tJsOli7tKKKAuPxybfOw2yAo5)

| Move a ground convoy | Move enemy air spawns |
| --- | --- |
| [![Convoy waypoint settings](assets/guide/06image18.jpg)](assets/guide/06image18.jpg) | [![CPS spawn areas](assets/guide/08image4.jpg)](assets/guide/08image4.jpg) |
| Edit route groups **Convoy1** through **Convoy10**. Keep their group names intact. | Move **CPS-1** through **CPS-10** for non-WWII fighters. Check **CPS_HELO** separately for WWII and helicopter starts. |

## Inside the configurator

Select a screenshot to enlarge it, or jump to [installation](#install-and-run), [your first mission](#your-first-mission) or the [workspace guide](#workspace-guide).

| Player Aircraft | Weather & Time |
| :--- | :--- |
| [![F-16C selected in the aircraft roster with start locations and cold or hot start controls](assets/guide/players.jpg)](assets/guide/players.jpg) | [![Cloud preset gallery alongside wind, temperature and mission time controls](assets/guide/weather.jpg)](assets/guide/weather.jpg) |
| Filter by aircraft type and choose which slots to fly. Set cold or hot starts at the original ramp, ground or carrier locations. | Pick a cloud preset, fetch live airport weather or paste a METAR. Set the time of day independently. |

| Ground Mission Zones | AI Aircraft Loadouts |
| :--- | :--- |
| [![Distance bands and ground mission zones around Gudauta](assets/guide/bands.jpg)](assets/guide/bands.jpg) | [![Blue F/A-18C Hornet with nine editable pylon stations](assets/guide/loadouts.jpg)](assets/guide/loadouts.jpg) |
| Drag the range limits for each mission type. Focus on one type to see which zones fall within range of your starting airfield. | Search for compatible stores by pylon or enter a custom CLSID. Changes apply to Blue and Red AI aircraft only. |

| CTLD & CSAR | Zeus Commands Workshop |
| :--- | :--- |
| [![CTLD construction menu with the M1 Abrams selected](assets/guide/construction.jpg)](assets/guide/construction.jpg) | [![Zeus unit search with a preview of an A-10A spawn command](assets/guide/zeus.jpg)](assets/guide/zeus.jpg) |
| Choose up to eight units for the construction menu. Adjust crate weight, quantity and stock, then configure rescue missions. | Find a unit and copy its spawn command. Paste it into a DCS F10 map marker and remove the marker to run it. |

## Install and run

If you received the launcher with a mission, you already have the setup file. Choose either the launcher or the portable ZIP. Both run without Python. GitHub downloads point to the latest published release, which can differ from this source version.

### Launcher

Run **TTI-Mission-Configurator-Launcher.exe**. This single file handles both setup and launch. For a fresh install it checks the latest full [GitHub release](https://github.com/deadlyfishes/tti-sp-configurator-app/releases/latest), verifies the Windows ZIP and offers two independent options to create a desktop shortcut and a Start menu entry. Reopen the launcher to start an installed copy without downloading it again.

When the launcher finds an installed copy, it shows the version and folder. Choose **Launch** to open it, **Change location** to see folder options, or **Reinstall** to refresh that copy. The launcher downloads the latest public release even if you built it from a development branch.

Use **GitHub Releases** to read release notes or browse earlier versions. **Download TTI SP Missions** opens the map downloads on the TTI website. Both links open in your browser, even if the launcher's update check fails. To run a separate copy without installing it, use **Download portable ZIP (optional)** in the footer. You can skip this download if you choose **Install**.

- **Program Files** defaults to `C:\Program Files\TTI Mission Configurator`. Allow Windows to install to this protected location. To update a protected installation, close the app and use **Reinstall** in the launcher.
- **Just for me** uses `%LOCALAPPDATA%\Programs\TTI Mission Configurator` for updates without administrator permissions.
- **Choose folder** lets you select another parent folder. The launcher remembers the installation location for your Windows account.

Choosing Desktop uses a dedicated TTI Mission Configurator subfolder. Empty app folders are reused. When another folder has the same name and contains unrelated files, setup offers a numbered folder instead. Select **Launch** for an installed copy, or **Reinstall** to replace the app after confirmation. Close the app before reinstalling. Setup downloads and verifies the package first, then moves the previous EXE, documentation and data folder to a dated TTI Backup folder inside the installation. Custom data packs and local icons carry over. Other files at the top level stay in place. Shortcuts to other copies are preserved. The portable ZIP is also available from the launcher. To remove a copy, save custom files elsewhere and remove its folder and shortcuts.

Select **Install**, approve the Windows prompt if needed, then **Launch**. Once installed, use a shortcut or reopen the launcher to start offline. Online features such as live weather and update checks need a connection.

### Portable ZIP

1. Open the [latest GitHub release](https://github.com/deadlyfishes/tti-sp-configurator-app/releases/latest). Under **Assets**, download the file ending in `-Portable.zip`. The **Source code** archives are for developers.
2. Right-click the ZIP and choose **Extract All**. Pick a new folder where you have write access. You can review the extracted files and scan the folder with your antivirus before opening the app.
3. Run **TTI-Mission-Configurator.exe** directly. Keep **Documentation** and **tti_configurator_data** beside it.

## Your first mission

1. Select **Open MIZ** or **Open mission** and choose a TTI Single Player `.miz` file. Keep it zipped. Confirm the terrain, version and compatibility in the header.
2. Pick the current mission era. In **Player Aircraft**, keep at least one playable slot. Cold and hot starts preserve the existing ramp, ground or carrier location.
3. Review **Mission Overview → Settings Recap** and **Changes**. Select **Validate mission** and read any warnings. Validation checks structure. Always test the result in DCS.
4. For a self-contained mission, leave **Use external Lua settings in DCS** off. Select **Export new MIZ**, save under a new name and open that copy in DCS via **Mission**.
5. **Save settings preset** and **Load preset** reuse settings between compatible missions. Use **Aircraft options → Save aircraft profile** to transfer options to the same aircraft type in another mission. Keep an exported MIZ for AI payloads, map edits and kneeboard choices. **Unload mission** takes you back to the welcome screen.

### Workspace guide

**[Read the illustrated guide on GitHub](docs/mission-features.md)** or open **Documentation** before or after loading a mission. Search by feature, click a screenshot to enlarge it, or select **Open workspace** with a mission loaded. Controls depend on the scripts in the mission.

| Workspace | What to change or check |
| --- | --- |
| General Mission Settings | Mission progression, support services, notifications and persistence. Search globally or show modified settings only. |
| Air-to-Air Missions | Automatic starts, group sizes, difficulty, EWRS and aircraft spawn pools. |
| Air-to-Ground Missions | Objectives, Troops in Contact, convoys, reinforcements, ground pools and Home Airfield Defenses. |
| Ground Mission Zones | Focus one band to see green dots and the count in range. Switch to Check and manage zones for numbering and repairs. |
| Random Air Traffic | Control activity and edit pools by coalition and era. |
| Carrier Settings | Configure carrier services, recovery behavior and wind over deck. |
| CTLD & CSAR | Set transport rules, construction costs, equipment and rescue encounters. |
| AI Aircraft Loadouts | Edit Blue and Red AI stores or paste a manual CLSID. Check custom combinations in DCS. |
| Aircraft Liveries | Search AI liveries or enter a custom name from description.lua or its containing folder. Install the skin separately. |
| Weather & Time | Choose cloud presets, preview live or pasted METAR, and set mission time independently. |
| Standard Mission Options | Enforce selected DCS Mission Editor settings. Leave an option unenforced to allow pilot preferences. |
| Zeus Commands Workshop | Click to copy a command. Paste it into a new F10 marker in DCS, verify the side and location, then remove the marker. |
| Kneeboard Workshop | Preview both pages, choose a fixed radio reference or preserve existing pages. |

### Saved Games and persistence

External settings are optional. **Export Lua to Saved Games** writes Lua settings to the selected profile. Check the required folder and filenames in **Documentation → Saved Games** for your loaded mission. Use the companion MIZ to read those files. Missions sharing a settings folder use the same files. Back them up first.

Only enable DCS file access for trusted missions and scripts. Read **Documentation → DCS file access** before changing anything. Saving completed zones is a separate option. Player slots, AI payloads and liveries, weather, standard options, zone geometry and embedded wind controller changes require a new MIZ.

## Community and support

![Through The Inferno since 2016, with an AH-64D Apache at sunset](docs/releases/v0.20d/community.jpg)

I started Through The Inferno in 2016 as a single-player mission and later expanded it to multiplayer servers. I built this configurator for the single-player missions so you can tailor each flight to the time you have and the aircraft you enjoy flying.

The missions, servers and community resources have been free since day one. I develop the configurator solo. Testing, feedback and optional donations all help keep it going.

**[Download TTI missions](https://throughtheinferno.com/single-player-missions/)** · **[Join Discord](https://discord.gg/throughtheinferno)** · [TTI website](https://throughtheinferno.com/) · [Ko-fi (one-time)](https://ko-fi.com/throughtheinferno) · [Patreon (monthly)](https://www.patreon.com/throughtheinferno)

For help on Discord, please include your configurator version, mission revision, steps to reproduce the problem and the exact warning.

— **deadlyfishes**

## Also available since v0.20g

- Watch the new **Dynamic Missions for DCS World** intro or press **Ctrl+O** to open a mission immediately.
- Open **Documentation** before loading a mission to read the illustrated TTI SP Mission Features Guide.
- Configure wind limits, move Blue bullseye and export radio and navigation pages from Kneeboard Workshop.

## Also available since v0.20f

- Select **TTI SP Missions** just to the right of **Support this project** to open the [single-player mission downloads](https://throughtheinferno.com/single-player-missions/). The link is available at startup and while editing a mission.
- Find the compact slideshow controls below the photo credit on the left. On narrow startup windows, **Open MIZ** moves to a separate row.

![Editor footer with slideshow controls on the left and TTI SP Missions at the far right](docs/releases/v0.20f/footer.png)

## Updating and recovery

The Windows app now checks for published releases in the background at startup. Use **Check for updates** below the version number to check manually or switch off startup checks. **Skip version** hides automatic prompts for that release. **Remind me later** checks again on the next launch. An offline check never interrupts startup.

Read the release notes before choosing **Download & install**. Save any mission and photo changes when prompted. A cancelled or failed save stops the update. Leave the app in a writable folder and close other copies before installing. For protected installations, use the launcher as described above.

The app downloads only from this project's GitHub releases over HTTPS and checks the size, GitHub SHA-256 digest, ZIP paths and embedded version. It trusts the repository and GitHub's release metadata. There is no separate publisher signing key. A helper in `tti_configurator_data` backs up the app, restarts it and rolls back if replacing files or starting the new version fails. The temporary backup is removed after startup. For power loss during replacement, look for `.tti-update-*/previous` in the app folder and keep a copy before extracting a fresh release.

User missions, presets and Saved Games stay separate. A modified bundled TTI-data.json, including imported photos, carries forward as a whole. A legacy data pack beside the EXE still takes precedence. Custom unit icons are retained. Use **Load data pack** to reopen a pack you saved under another name.

If the original v0.20 updater reports an `is_reserved` error, install a current release with the launcher or extract a fresh portable ZIP.

## Mission editing details

## CTLD buildables

Open **CTLD & CSAR → CTLD buildables** to edit the F10 menu in `CTLD and CSAR Settings.lua`. Use up to eight entries. Click a unit for a searchable list of the current MIZ's Blue ground templates. Aircraft, ships, submarines and Red units are excluded. These are database choices, and individual groups still need testing in DCS. Enter a unique menu name, crates required, kilograms per crate and the available stock. Step below zero to select Unlimited (Lua `nil`). Remove a row to free a slot, then use Move up or Move down to change menu order.

The same list is used for MIZ export, Saved Games and presets. Reset section restores the imported order and settings. Separate sections cover FARP, FOB and repair construction, CSAR settings and CSAR hostile spawn pools. Weight, rope length and smoke colors are visible without Advanced settings. The embedded CTLD implementation and built-in troop groups are left unchanged.

## Troops in Contact

Open **Air-to-Ground Missions → Troops in Contact** in TEST v3 and later. Automatic events and the F10 force-start menu work independently. Set the time between attempts, simultaneous event limit, aircraft distances, infantry counts, squad separation and smoke markers. Equal minimum and maximum values give a fixed interval, distance or count.

Select at least one spawn reference. Each event picks a reference. **PLAYER** uses an active Blue player’s current position. **POINT** uses the first Blue player’s spawn. **ZONE** ignores distance limits and requires a trigger zone such as `TroopsInContactZone-1`. Ordinary `MissionZone-#` triggers do not count. Check the zones in your mission before choosing ZONE.

The editor changes only settings present in the mission. Older missions need the corresponding TTI scripts and settings to support these features.

## Ground Mission Zones

### Distance Bands

The first tab opens a visual editor with a live map. Drag either handle or enter an exact minimum or maximum in nautical miles. Drag the colored bar to move both limits together. Each slider uses its own labeled scale. Drag the maximum to the right edge and release to expand the scale, or type a larger value. Select **Ignore distance band limits** to ignore the limits while retaining both values. **Reset** restores the imported band and its checkbox.

Counts show mission zone centers inside each range before runtime exclusions such as active or completed missions. Use **Settings table** for the original fields, or **Open full map** to see overlapping rings. Zoom to 15 NM for short ranges or fit all mission zones. Hover to measure distance and see which ranges include a location. Use the checkboxes to isolate ranges without changing the mission. Random ranges have no ring.

Click **Focus** on a range to see green dots for matching zone centers and gray dots outside the limits. Select a zone from the nearest-first list to locate it. **All bands** restores the comparison view. Choose separate starting references for fixed-wing and helicopter missions and set the carrier update interval. The preview uses starting positions. Actual carrier movement and runtime zone availability can change the result.

### Check and manage zones

Open a TTI MIZ and select **Ground Mission Zones → Check and manage zones**. Verify numbering checks for a continuous sequence starting at MissionZone-1, regardless of the order of trigger entries. Search the list or select a row to locate its center in the north-up preview. See **How to edit ground mission zones** for DCS editing instructions.

- **Add missing zones** fills gaps up to the highest existing number. Each new zone gets a unique ID and copies the nearest numbered original, preferring the lower number on ties. Review each new position in DCS for terrain, roads, other triggers and mission logic. The map shows zone centers. Click a point to select its numbered zone.
- **Delete zones** removes the requested count from the highest numbers down. **Delete all except MissionZone-1** keeps one template for a rebuild. Filters never change which numbers are removed. Check the confirmation list before proceeding.
- **Use sidebar Undo and Redo to restore staged zone edits in this session.** Each confirmed operation first exports a timestamped backup MIZ of the current state, including pending edits, to TTI Zone Backups beside the source or a folder you choose. If backup fails, nothing changes. Open that file to recover. Use Export new MIZ to save the edited layout to a new file. Presets and Saved Games Lua exports exclude zone changes.
- Keep your persistence files separate. Check old saved progress and any custom trigger references before using a different layout. No scripts or persistence files are automatically rewritten to match zone changes.

Easy, Hard and SEAD use `mainBlueAirbase`. Helicopter and Infantry use `mainBlueAirbase_helo` when available, otherwise the main reference. A nearby airfield supplies the label. If the main reference is absent, the map can use a marked player airfield estimate. Distances use DCS grid coordinates. The offline coastline is approximate and may omit small islands or inland water. Confirm terrain and placement in the DCS Mission Editor.

Map data comes from Natural Earth 1:110m public domain outlines distributed with GeoPandas 0.14.4, projected using terrain parameters from pydcs 1.0.0. Only the resulting JSON is needed at runtime.

### Standard Mission Options

**Standard Mission Options** lets you enforce 25 DCS settings in the exported MIZ. Check Enforce before changing a value. An enforced Off or zero overrides the pilot setting. Clearing Enforce removes the override. DCS players who select “No force from mission, use mine” can ignore these overrides. Presets, recap and reset include mission options. Saved Games Lua export does not carry DCS mission options.

Existing unrecognized values are preserved. The extended F10 editor and Supercarrier IMC switch are not implemented. Non-auto spotting dot values are shown by DCS number because their individual labels could not be verified.

## Local unit icons

Place local artwork in `assets/unit-icons/` in the source folder or `tti_configurator_data/assets/unit-icons/` in the extracted Windows app. Restart after replacing files. The player list, spawn pools and Zeus workshop use the same artwork. Keep the original aspect ratio. Transparent PNGs with light artwork work well against the dark UI.

Use the lowercase class names `cap`, `attacker`, `bomber`, `wwii`, `transport`, `helicopter`, `unarmed`, `armored`, `mbt`, `aaa`, `sam`, `infantry`, `ship` or `other`. The app looks for PNG, SVG, WebP, JPG and JPEG in that order. If no readable override exists, an empty file such as `bomber.hide` hides that icon. Otherwise the bundled silhouette is used.

The local override folder is ignored by Git. Windows builds include it, so remove any private preview images before distributing a build.

## Find settings and undo changes

- **Ctrl+Shift+F** opens search with Favorites and Recently changed. Select a settings row and use **F1** for details or **Ctrl+D** to pin it. Favorites are saved locally and appear when the corresponding setting exists in a mission.
- **Advanced settings** remembers your preference. A count shows hidden edits across the mission. Open Global search → Hidden edits to review them. Opening an advanced search result reveals it without changing the saved preference. Inactive controls show what must change to enable them.
- **Ctrl+Z** undoes a mission edit. **Ctrl+Y** or **Ctrl+Shift+Z** redoes it. History holds up to 60 steps for the open mission. Rapid adjustments may be grouped. Exported files, backup files, preferences and data packs are outside mission history. **Undo map move** works on map changes only.
- An amber **!** beside a workspace marks an export validation issue. Hover for details or use **Validate mission** on Mission Overview for a full check.

## Review changes before export

![Filter F-16 slots, set hot starts and review the orange pending status](docs/demos/pending-edits.gif)

Click the status above **Unload mission** or press **Ctrl+Shift+R** to see what differs from the imported mission. Press **Enter** on a linked row to edit it. Orange **Pending edits** means the current setup differs from the last MIZ export or, before the first export, the imported setup. Saving a settings preset or aircraft profile leaves that status unchanged.

The export dialog shows playable slots, kneeboard mode, settings source and changes grouped by area. A Saved Games companion requires the matching external Lua files. After exporting, green **MIZ exported** means the current setup matches that copy. The Changes tab still compares it with the imported mission.

## Running and building from source

For interface changes, see the [design principles and test checklist](docs/ui-principles.md).

On Windows with Python 3.12, use `run.bat` for source edits. You only need to rebuild for a standalone package. To run tests, install the requirements and `lupa`, then run `python -m unittest discover -s tests -v`.

Double-click `build.bat` on Windows with .NET Framework 4.8. The small `build/TTI-Mission-Configurator-Launcher.exe` always installs the latest public GitHub release. Use the ZIP to test unpublished builds. Each successful build creates and verifies **`build/TTI-Mission-Configurator-Windows.zip`**, replacing the previous ZIP. Share that file with testers. They can extract the entire folder and run `TTI-Mission-Configurator.exe` without installing Python. The ZIP contains one folder with the executable, the `Documentation` and `tti_configurator_data` folders. Keep these together. Each build replaces the generated app folder in `build/TTI-Mission-Configurator/`. GitHub Actions also builds the app on Windows and runs the tests. This is an unsigned development build.

### Publishing an update

Source data packs, the store catalogue and the version manifest live in `data/`. Build and update tools live in `scripts/`. The app uses `assets/` for runtime images. Archived screenshots live in `docs/assets/screenshots/`. Use `run.bat` or `build.bat` from the root as before. Installed data packs keep their existing paths.

1. Set the same numeric version in `tti/compatibility.py` and `data/versions.json`. Optional trailing letters are ordered, so v0.20k follows v0.20j.
2. Build with `build.bat` or download the successful Windows workflow artifact. Test the ZIP. Keep the executable, Documentation and complete data folder together.
3. [Create a GitHub release](https://github.com/deadlyfishes/tti-sp-configurator-app/releases/new) in this repository with the matching tag such as `v0.20k`. Attach the generated `TTI-Mission-Configurator-Launcher.exe` and the tested build as `TTI-Mission-Configurator-v0.20k-Portable.zip` (substitute your tag). For updaters through v0.20f, also run `python -m scripts.legacy_package TTI-Mission-Configurator-v0.20k-Portable.zip TTI-Mission-Configurator-v0.20k-Windows.zip` and attach the resulting compatibility package. Older installations use README.pdf for the quick start and keep the other two manuals under tti_configurator_data/Documentation. Both layouts support PDF guides. Both the flat workflow ZIP and the single-folder local ZIP are supported. Add release notes, mark it latest and publish as a full release.
4. Clients use only GitHub's `/releases/latest`. Commits, standalone tags, drafts, prereleases, source archives and Actions artifacts never initiate updates. The regular Windows build does not publish a release. A missing or unverified Windows asset disables installation. Do not reuse a version to replace a released build.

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

1. For each TEST build, match the revision to the filename. For the final build, set the status to `"RELEASE"` and use `tti_mission_revision = 0` or `tti_mission_revision = ""`. Set the mission version to match the release.
2. Raise the minimum only when a mission needs a newer configurator. Bump the format only for incompatible changes to how settings are read or written. Add support for a new format in the app before shipping it.
3. Update `data/versions.json` on main when publishing builds. Set `mission_test` to the latest test version and revision, or null. Set `mission_release` to the public version string once confirmed. Set `configurator` to the latest source version.
4. Mission compatibility is checked locally. The configurator updater never reads a development branch and sends no MIZ data.
