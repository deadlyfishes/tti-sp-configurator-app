# Configurator Reference

[Home](../README.md) · [First Mission](#your-first-mission) · [Workspace Guide](#workspace-guide) · [Mission Map Editor](#moving-aircraft-bases-and-mission-objects) · [Export](#review-changes-before-export)

## Install and Run

If you received the launcher with a mission, you already have the setup file. Choose either the launcher or the portable ZIP. Both run without Python. GitHub downloads point to the latest published release, which can differ from this source version.

> **Windows SmartScreen**
>
> The launcher and configurator are currently unsigned. If Windows shows **“Windows protected your PC”** for an unrecognized app, select **More info** to check the filename. Choose **Run anyway** only if the option appears and you trust the download from [official TTI releases](https://github.com/deadlyfishes/tti-sp-configurator-app/releases/latest). If Defender identifies a specific threat, stop and leave the file quarantined.
>
> **Prefer to inspect the files first?** The [portable ZIP](#portable-zip) lets you review and scan the contents without running the launcher. It contains the same unsigned configurator, so SmartScreen may still appear.

### Launcher

Run **TTI-Mission-Configurator-Launcher.exe**. This single file handles both setup and launch. For a fresh install it checks the latest full [GitHub release](https://github.com/deadlyfishes/tti-sp-configurator-app/releases/latest), verifies the Windows ZIP and offers two independent options to create a desktop shortcut and a Start menu entry. Reopen the launcher to start an installed copy without downloading it again.

When the launcher finds an installed copy, it shows the version and folder. Choose **Launch** to open it, **Change location** to see folder options, or **Reinstall** to refresh that copy. The launcher downloads the latest public release even if you built it from a development branch.

Use **GitHub Releases** to read release notes. **Download TTI SP Missions** opens the map downloads on the TTI website. Both links open in your browser, even if the launcher's update check fails. To run a separate copy without installing it, use **Download portable ZIP (optional)** in the footer. You can skip this download if you choose **Install**.

- **Program Files** defaults to `C:\Program Files\TTI Mission Configurator`. Allow Windows to install to this protected location. To update a protected installation, close the app and use **Reinstall** in the launcher.
- **Just for me** uses `%LOCALAPPDATA%\Programs\TTI Mission Configurator` for updates without administrator permissions.
- **Choose folder** lets you select another parent folder. The launcher remembers the installation location for your Windows account.

Choosing Desktop uses a dedicated TTI Mission Configurator subfolder. Empty app folders are reused. When another folder has the same name and contains unrelated files, setup offers a numbered folder instead. Select **Launch** for an installed copy, or **Reinstall** to replace the app after confirmation. Close the app before reinstalling. Setup downloads and verifies the package first, then moves the previous EXE, documentation and data folder to a dated TTI Backup folder inside the installation. Custom data packs and local icons carry over. Other files at the top level stay in place. Shortcuts to other copies are preserved. The portable ZIP is also available from the launcher. To remove a copy, save custom files elsewhere and remove its folder and shortcuts.

Select **Install**, approve the Windows prompt if needed, then **Launch**. Once installed, use a shortcut or reopen the launcher to start offline. Online features such as live weather and update checks need a connection.

### Launch DCS and Check TTI SP Missions

Both options are in the Configurator, including the portable version. The launcher bundled with a mission only handles setup and opening the Configurator.

Select **Launch DCS** near the bottom of the sidebar. The first time, choose your DCS World installation folder or the bin folder containing DCS.exe. To change or forget the path, open **Edit → App Settings → General → DCS World**. In DCS, open your exported mission from **My Missions**.

At startup the Windows app checks the published Configurator release and the public TTI changelog. As you open a release mission, the app compares its built-in version with that result. A green check beside the app or mission version confirms it is current. Hover over the version or its check for details. **TTI SP update** in the mission header opens the terrain download page. **Configurator update** shows the release notes and asks before downloading and restarting. Skipped app versions stay hidden. Under **Help → Check for Updates**, use **Check for mission and Configurator updates at startup** to change both checks together. Use **Edit → App Settings → General → Startup** to control them separately.

Choose **Help → Check for Updates → TTI SP Missions** to compare the open mission and the .miz files in Saved Games against the [TTI SP changelog](https://throughtheinferno.com/tti-sp-changelog/). The folder scan runs only on request. It searches Saved Games\DCS\Missions and Saved Games\DCS.openbeta\Missions, including subfolders. **Choose Folder** remembers a custom location. **Saved Games** restores the default search.

The Configurator reads the release inside the .miz, so you can rename your exports. Test builds and older missions with only a filename label are listed separately. You can read local labels offline. No mission files or paths are uploaded. **Download Missions** opens the terrain downloads in your browser. Keep your custom missions and export your settings before moving to a fresh copy.

### Portable ZIP

1. Open the [latest GitHub release](https://github.com/deadlyfishes/tti-sp-configurator-app/releases/latest). Under **Assets**, download the file ending in `-Portable.zip`. The **Source code** archives are for developers.
2. Right-click the ZIP and choose **Extract All**. Pick a new folder where you have write access. You can review the extracted files and scan the folder with your antivirus before opening the app.
3. Run **TTI-Mission-Configurator.exe** directly. Keep **Documentation** and **tti_configurator_data** beside it.

## Your First Mission

1. Select **Open Mission** or press **Ctrl+O** and choose a TTI Single Player `.miz` file. Keep it zipped. Confirm the terrain, version and compatibility in the header.
2. Pick the current mission era. In **Player Aircraft**, keep at least one playable slot. Cold and hot starts preserve the existing ramp, ground or carrier location.
3. Review **Mission Overview → Settings Recap** and **Changes**. Select **Validate Mission** and read any warnings. Validation checks structure. Always test the result in DCS.
4. For a self-contained mission, leave **Use External Lua Settings in DCS** off. Select **Export New MIZ**, save under a new name and open that copy in DCS via **Mission**.
5. **File → Save Settings Preset** and **File → Load Preset** reuse settings between compatible missions. Use **Aircraft Options → Save Aircraft Profile** to transfer options to the same aircraft type in another mission. Keep an exported MIZ for AI payloads, map edits and kneeboard choices. **Edit → Reset All Edits** restores the loaded mission. **File → Unload Mission** takes you back to the welcome screen.

### Quickstart Config Wizard

**Recommended Experience**

I recommend trying TTI with its default settings first. Every pilot has different preferences, hardware and expectations. This optional wizard gives you a starting point while you get familiar with the settings. You can review and customize every suggestion before exporting your mission.

The indicator beside the buttons reads **Wizard Off** when you open a mission. Choose **Use Quickstart Wizard** to enable the questions. **Keep Defaults or Customize Manually** greys out the form and clears its answers without reverting your edits.

Open a TTI MIZ, pick only the preferences you care about and jump to **Review** at any time.

![Choose aircraft, an era, a starting location and a role](../assets/guide/quickstart.jpg)

1. **Aircraft**<br>Choose an aircraft type or era to narrow currently enabled slots. Modern includes Cold War aircraft. Era filtering uses the Configurator’s aircraft list, so an unclassified mod may be excluded. Carrier only requires a linked deck slot on an enabled carrier for the era. It leaves aircraft in place. Protected slots stay untouched. Use Player Aircraft to re-enable slots or check your modules.
2. **Missions**<br>Roles suggest automatic starts. CAP favors air missions, multirole starts air and ground, ground attack favors ground missions, and rescue enables CTLD, CSAR, cargo and infantry missions. You can override starts independently. Manual ground starts also prevent automatic ship and convoy tasks. Choose missions from F10 instead.
3. **Opposition and Distance**<br>Easy air narrows CAP pools to compatible short-range loadouts when available. That does not restrict escorts or scripted flights. Ace Hunt uses Excellent skill, strong fighters and a one-kill trigger for named aces. Manual air starts disable this trigger. Avoid turns off routine enemy air starts and airbase bombers. Light targets narrows Easy ground missions to vehicles and APCs. A distance choice changes all five ground bands. Check Ground Mission Zones for targets within range.
4. **Activity**<br>Choose how much friendly backup you want. Set automatic anti-ship and convoy starts, Troops in Contact, AI troop drops at infantry missions and enemy bombers separately. Mission scripts and map support determine availability.
5. **Performance**<br>Keep the current settings for the full living world. Mid-range reduces civilian traffic. Low-end also reduces military traffic and deck activity. Potato further reduces background fighters and turns off the splash damage script. The trade-off is a quieter world. Actual performance varies.

![Review current and proposed settings before applying](../assets/guide/quickstart-review.jpg)

**Apply to Editor** stages the reviewed changes in one step. Check **Mission Overview → Changes**, fine-tune any workspace and run **Validate Mission**. **Ctrl+Z** undoes the entire batch as one step. **Clear Answers** only clears the questionnaire. You can still save your own settings preset. Export a new MIZ to fly the result. If you use external Lua, export matching settings as well.

### Workspace Guide

**[Read the illustrated guide on GitHub](mission-features.md)** or open **Documentation** before or after loading a mission. Search by feature, click a screenshot to enlarge it, or select **Open Workspace** with a mission loaded. Controls depend on the scripts in the mission.

| Workspace | What to Change or Check |
| --- | --- |
| General Mission Settings | Mission progression, support services, notifications and persistence. Search globally or show modified settings only. |
| Mission Map Editor | Move bases, aircraft, Blue bullseye, enemy spawns, support tracks and carriers. Use Convoys to edit dynamic starts and preview DCS roads. |
| Air-to-Air Missions | Automatic Starts, group sizes, difficulty, EWRS and aircraft spawn pools. |
| Air-to-Ground Missions | Objectives, Troops in Contact, convoys, reinforcements, ground pools and Home Airfield Defenses. |
| Ground Mission Zones | Focus one band to see green squares and the count in range. Switch to Check and Manage Zones for numbering and repairs. |
| Random Air Traffic | Control activity and edit pools by coalition and era. |
| Carrier Settings | Choose the US carrier, configure recovery support and set wind over deck. |
| CTLD & CSAR | Set transport rules, construction costs, equipment and rescue encounters. |
| AI Unit Loadouts & Liveries | Use **Loadouts** to change AI stores or enter a custom CLSID. Use **Liveries** to select a skin or enter its name from description.lua or the skin folder. Install custom skins separately. |
| Weather & Time | Choose cloud presets, preview live or pasted METAR, and set mission time independently. |
| Standard Mission Options | Enforce selected DCS Mission Editor settings. Leave an option unenforced to allow pilot preferences. |
| Zeus Commands Workshop | Click to copy a command. Paste it into a new F10 marker in DCS, verify the side and location, then remove the marker. |
| Kneeboard Workshop | Preview the radio and navigation pages, add optional aircraft start guides or preserve existing pages. |

**Blue F-4E in older missions** • If the AI flight still uses the default skin, open **AI Unit Loadouts & Liveries → Liveries**, select **Blue** and the **F-4E**, then click **Apply Livery** even if the right skin is already selected. Use **Export New MIZ** to update the flight. Exporting the livery Lua alone leaves the old spawn template in place.

### Filter Units and Choose Opponents

**Pool Era** and **Spawn Pool** choose the roster you are editing. Choose **Filter Units** above Available Units to narrow the list by TTI recommendations. Neither changes the mission era. Choose one or more eras and countries, then narrow by aircraft or ground unit type. Choose **Show Units** to see the results. **Country of Origin** uses the unit catalogue. **DCS Country Availability** checks [pydcs country lists](https://github.com/pydcs/dcs/blob/master/dcs/countries.py). Those lists can be incomplete and include ahistorical combinations. **Origin or DCS Availability** accepts either match.

- **Add All Shown** adds the visible eligible units to the current pool and keeps existing entries. Search and Modified Only affect this count.
- **Quick Spawn Pool Filtering Wizard** edits Red pools in the current air, ground or convoy section. Pick countries and eras manually, or choose a suggested conflict and the side you want to face. **Pool Era** controls which suggestions appear. Blue forces, liveries and the mission era stay unchanged.
- **Review Red Pools** shows which rosters would change. Hover over a row for unit names. By default, each pool keeps its existing matches. Including additional eligible units can make Easy and Hard identical. Uncheck any pool you want to keep. Empty pools and pools without matches stay unchanged.
- **Match Red AI liveries to selected countries** is optional in the air pool review. The wizard looks for country or service markings in skin IDs and names for the checked aircraft. Review each proposal. Hover to see which templates share the change across pools and eras. Locked assignments, existing edits and ambiguous matches are skipped. Export a new MIZ to save the skins.
- **AI Unit Loadouts & Liveries → Liveries → Match Country** suggests a skin for each visible AI entry on the selected side using catalogue names. Check the proposed IDs before applying. Existing edits start unchecked. Locked and unmatched entries stay unchanged. The wizard leaves paint schemes alone unless you opt in.

Use Undo to reverse a batch. Export a new MIZ when ready.

#### Suggested Matchups

| Pool Era | Conflicts |
|---|---|
| WWII (WW2) | Western Europe, Eastern Front, Pacific |
| Korean War | Korea |
| Cold War | 1973 Arab–Israeli War, Iran–Iraq War |
| Modern | 1991 Gulf War, Russia–Ukraine in 2022 |

Suggestions use small lists of representative DCS types. Exact dates, variants and participating forces can differ. Check the preview for gaps. For example, a Pacific mission may have Japanese ground units but no matching Japanese aircraft. The wizard leaves those air pools untouched. Use manual selection to build your own matchup.

### Saved Games and Persistence

External settings are optional. **File → Export Lua to Saved Games** writes Lua settings to the selected profile. Check the required folder and filenames in **Documentation → Saved Games** for your loaded mission. Use the companion MIZ to read those files. Missions sharing a settings folder use the same files. Back them up first.

### DCS File Access

Close DCS and its updater. In **Mission Overview → DCS File Access** or **Edit → App Settings → General → DCS World**, review the selected installation and the backup folder. Choose **Enable File Access** only for trusted missions. Selecting a DCS path or opening a MIZ never changes DCS automatically.

The Configurator backs up **Scripts\MissionScripting.lua** outside the installation. It comments out the existing restriction for **lfs** to let TTI locate Saved Games. The checked progress option also allows **io** to read and write files. Clear that option before enabling if you only need external settings. The original **os** restriction stays in place. Use External Lua Settings in DCS and Save completed mission zones remain separate mission options.

**These permissions affect every mission in this installation.** Scripts can access files outside Saved Games. The change persists after closing the Configurator. Close DCS and choose **Restore Backup** before multiplayer or running untrusted missions. This restores the original settings, including any pre-existing permissions. DCS updates and repairs can replace the file. Review its status again after an update. The Configurator refuses a mismatched backup or an unrecognized file. Integrity Check compatibility is unverified.

Only enable DCS File Access for trusted missions and scripts. Read **Documentation → DCS File Access** before changing anything. Saving completed zones is a separate option. Player slots, AI payloads and liveries, weather, standard options, zone geometry and embedded wind controller changes require a new MIZ.

## Add Mod Aircraft

Open a fresh TTI SP v2.9.2a mission. Choose **Player Aircraft → Add Mod Aircraft** or **File → Add Mod Aircraft**. Supported modules can come from a ZIP, an installed aircraft folder or a UnitPayloads file. You can also enter the exact DCS type manually.

1. Check the aircraft, era, fuel and loadout. If the mod already works in another mission, choose **Import Reference MIZ** and select that mission. Pick separate templates for the player and AI as needed.
2. Choose **Player slot** for an airborne Blue start or select **Blue pools** or **Red pools** for AI availability. Choose **Add Aircraft**. In a compatible spawn pool, move the aircraft from **Available Units** to the roster. The mod needs a flyable cockpit for player use and working AI for pool use.
3. If the mod is missing from DCS, follow the developer’s installation instructions. For a trusted package you can close DCS and use **Install to Saved Games**. Check the profile and destination first. Existing folders stay untouched. Undo in the editor cannot uninstall a mod.
4. Choose **Export New MIZ**. Test the new copy with the mod installed. If the import fails, place a Client or Player slot in a copy using the DCS Mission Editor and open that copy in the Configurator.

**Match Mission Era** starts off. Filtering the aircraft list keeps your checkmarks, even for hidden aircraft. The briefing title identifies the era when you load the exported mission in DCS.

## Moving Aircraft, Bases and Mission Objects

**Start in the Configurator.** Use **Mission Map Editor** for Blue Bases, enemy air spawns, bomber targets, tanker and AWACS tracks, and supported carriers. Drag a point, select **Apply Position** and repeat for each point. For a player slot, use **Player Aircraft → Move to Airbase**. Save a copy with **Export New MIZ**.

**Before moving your start**, consider how the mission was designed. The mission designer places objectives, support assets and enemy spawns around the original Blue airbase. Moving a player slot can change flight times and exposure to threats. Moving the Blue reference can change which zones fall inside the mission distance bands. The objectives and support tracks stay where they were. For the intended pacing, start near the original base. After a move, check **Ground Mission Zones → Distance Bands**, tanker coverage and the red enemy spawn rings. Moving the helo reference carries its linked FARP.

**Move the ATIS relay with Main Blue.** In **Mission Map Editor → Blue Bases**, select **mainBlueAirbase** and a Blue field. In Dynamic ATIS missions, **Auto** prefers a free helicopter pad, then a compatible shared ramp. Pick a stand to override Auto. The purple ring previews the relay. **Apply Position** and **Undo Map Move** affect the base and relay together. If no stand is available, free one or choose another field.

Use **Export New MIZ** and check clearance and radio reception in DCS. The reporting field and tower frequencies follow Main Blue. Moving a player slot or the helo reference leaves the relay alone. Fixed ATIS missions keep their original relay. Normandy and Mariana Islands WWII have no main ATIS.

**When to use the DCS Mission Editor.** Use it if you prefer, or when placing a manual aircraft slot, reshaping numbered ground zones or rebuilding fixed routes in older missions. Open a copy and save it under a new name. Reopen that MIZ in the Configurator to review your changes.

**Multiple slots of the same aircraft.** For two F-16 slots, create two separate groups in the DCS Mission Editor with one Client aircraft in each. Give each group its own name and parking spot. Reopen the MIZ in the Configurator to adjust each slot independently. If you use channel linking, link up during play.

## Preferred Mission Directions

**Ground Mission Zones → Distance Bands** lets you favor different directions for Easy, Hard, Helo, Infantry Assault and SEAD in TTI SP v2.9.2a. Each band starts at **Any Direction**. Click that button and sweep across the map to select directions. Drag the gold area to rotate it. Drag either round endpoint to change the width while keeping the other end fixed. With one area selected you can type exact grid bearings under **From** and **To**. A range from 343.5° to 71.25° crosses north clockwise. Move the blue squares to set the near and far limits in NM. Hold Shift and drag to pan. Use the compass buttons for separate directions. Right-click a gold area to remove just that direction, or choose **Remove Direction** and hover over a bearing range to highlight it on the map. Removing the last area returns the band to **Any Direction**. The distance limits and mission zones stay in place. Apply Directions saves the preview to the current band. Cancel discards both direction and distance changes. The numbers count the zone centers in each sector. Gold squares mark preferred zones. Green squares are also eligible. The map uses grid north and the same reference as the band, including the helo reference or a moving carrier. The preview uses starting positions.

**Direction preference** applies to all five bands. By default, 75% of random selections draw from the preferred sectors when possible. The rest draw from the entire band and can also land in the preferred sectors. Active and completed zones stay excluded. With no available match, TTI uses the full band. If no unused zone qualifies inside the distance band, TTI can fall back to an unused zone outside it. **Ignore Distance Band Limits** bypasses direction as well. Selecting a specific zone manually works as before.

Choose **Any Direction** to clear one band, or set preference to 0% to pause all five. Older MIZs without the Lua settings retain the original distance controls. For free angles, use a fresh v2.9.2a mission. Some earlier missions only support compass sectors. The Configurator leaves the spawning logic in the mission intact. Changes are included in settings presets and the external Mission Settings.lua export.

### Arrange Enemy CAP Spawns

Open **Mission Map Editor → Enemy CAP → Arrange CPS Zones**. Sweep across the map or click directions around Main Blue. Drag the gold area to rotate it and either round endpoint to adjust its width. The From and To fields accept exact grid bearings. The preview spreads CPS-1 through CPS-10 across those sectors. Right-click a gold area or use **Remove Direction** to redistribute all ten spawns across the remaining areas. Removing the last area returns the preview to the current positions. Each zone keeps its current distance unless you choose **Set a New Distance Range**. Then you can drag the blue squares or enter exact distances. Red circles show the proposed centers. Check terrain, player starts and support tracks before using **Apply 10 Positions**. You can still move a single point, undo the batch with **Undo Map Move**, or restore the imported CPS layout.

These are fixed positions in the exported MIZ. The zones keep their sizes, and the existing TTI scripts choose among them in flight. Moving Main Blue later does not move CPS zones. Bomber spawns, helicopter spawns and patrol waypoints stay in place. WWII fighters use **CPS_HELO** instead, so use **Helos** if you want to move that shared point. Export a new MIZ and check the layout in DCS.

## Mission Map Editor and Aircraft Profiles

Open **Mission Map Editor**. Select a tab and an object, then drag the orange target or enter coordinates. **Apply Position** stages that change. **Undo Map Move** steps back through map edits. Use **Export New MIZ** to keep them. General presets and Saved Games Lua files omit these positions.

![All tanker legs with CAP spawns, ground zones and Main Blue](../assets/guide/tankers.jpg)

* **Support Aircraft → Tankers or AWACS** shows connected tracks as you drag. On the tanker map, cyan squares show ground mission zones, red rings mark enemy CAP spawns and the gold diamond marks Main Blue. Use **Tanker Aircraft Types** for boom or drogue assignments. Verify mod type IDs and fuel in DCS.
* **Bombers** shows the possible approaches to waypoint 1. The dashed orange line links the bombing task to its target. The flight continues to waypoint 2. Only CPS selections show a dashed line home.
* **Blue Bases** lets you move the main reference to a Blue airfield. Moving the helo reference carries its linked FARP offset. Select the FARP separately to fine-tune it. In Dynamic ATIS missions the main radio relay follows Main Blue.
* **Carrier tracks** appear for supported missions. Cold War Germany supports carrier operations in Hannover. Ramstein is inland and excludes them. The mission map and kneeboard use the embedded map variant. Moving the first point carries escorts and linked deck starts. Check water depth and the wind-over-deck route in DCS.

### Convoy Spawn Points

Open **Mission Map Editor → Convoys** in the sidebar. This tab appears when the mission supports dynamic ground convoy starts. Each numbered point is an independent start. Gaps in the numbers are fine. TTI chooses the route in DCS, up to 100 statute miles.

* Select a point on the map or in the list, then drag it or enter X and Y in metres. Choose **Apply Position**. Moving a point keeps its original visibility and properties.
* Choose **Add Point**, place the crosshair and choose **Add Here**. New points are visible 5 m circular trigger zones. You can add the first point to an empty layer.
* **Delete Point** removes the selected start. **Undo Map Edit** reverses the last map edit. **Reset Points** restores the original convoy starts and keeps changes to other layers.
* **DCS Roads** is on by default. It shows the main road network at every zoom level when your local DCS terrain is available. More detail appears as you zoom in. Check **Show roads only at 5 NM or closer** to hide the overlay when the lower-left scale bar reads more than 5 NM. Distance checks and snapping still work.
* Use **Zoom to Point** to inspect the 500 m search ring. **Snap to Road** previews the nearest candidate. Confirm the position with **Apply Position** or **Add Here**. A warning appears when the nearest candidate is outside the ring. DCS determines whether the road is connected and usable.

Roads are read locally from the installed terrain. Choose your DCS installation in **Edit → App Settings** if needed. Uncheck **DCS Roads** to cancel loading. You can edit points and export without a road preview. **Export New MIZ** saves the starts. Presets and Saved Games Lua files exclude map edits. Road data stays on your computer.

### Choosing a US Carrier

Open **Carrier Settings** on a mission with a supported **CVN-7X** group. **I own DCS Supercarrier** starts checked and keeps the ship that came with the mission. The list includes Forrestal, Theodore Roosevelt, Abraham Lincoln, George Washington, John C. Stennis and Harry S. Truman.

If you fly without Supercarrier, uncheck the box. It switches a Supercarrier ship to **CVN-74 John C. Stennis**. You can also choose **CV-59 Forrestal**. If the mission already uses either free ship, it stays selected. **Reset Carrier** restores the original ship and full list.

**Follow mission era** starts off. Choose your Modern ship, then check the box. Changing **Current Mission Era** to **Cold War** selects **CV-59 Forrestal**. Returning to **Modern** restores your choice, with **Stennis** as the fallback if Supercarrier is unchecked. Choosing any ship manually turns Follow off, even if you pick Forrestal again.

Follow applies to enabled US carriers on supported maps such as Georgian Coast and Hannover. It skips Ramstein, Mariana Islands WWII, Korean War and WWII operations. Other decks keep their original ships.

Save a settings preset while Follow is on to remember the option and your Modern ship. Older presets leave Follow off. **Export New MIZ** saves the selected hull in a new copy and keeps the CVN-7X name, route, escorts, radios, navigation aids and player links. Opening that copy starts with the exported ship and Follow off. If you export Saved Games Lua, accept the companion MIZ prompt to fly with the new hull.

### Cold War US Carrier Traffic

In the updated v2.9.2a missions, **Random Air Traffic → Blue** shows the effective fighter stream for the current mission era. Cold War uses **F-14A only** for US carrier fighters and carrier CAP backup, regardless of the hull. Any of the F-14A, F-14B or F/A-18 switches requests a single automatic stream using the F-14A count and CVN group size. Turn all three off to stop that stream. Modern retains the individual fighter choices.

A-6E, S-3B and E-2D traffic remains available. The random CVN stream uses eligible aircraft separately. Recovery tanker and rescue helicopter settings are independent. Browsing spawn pools does not change the mission era. Older mission copies keep their original scripts.

### Carrier Movement and Wind over Deck

In **Carrier Settings**, use **Carrier movement notifications** to choose **Everyone**, **Carrier aircraft only** or **Off**. The middle option sends each ship’s movement messages to Blue pilots flying an aircraft type assigned to that deck. The choice leaves audio, carrier activation and ship movement unchanged.

Open **Wind over Deck** to set the target airflow for each supported deck. The original target applies to the CVN. Missions with separate targets also let you adjust the LHA, Kuznetsov and Essex. Ship speed limits and travel leg apply to all decks. For example, a ship making 25 kt into a 10 kt headwind can achieve 35 kt over the deck.

These controls follow the settings in the loaded mission. Older missions keep their existing controls. Save a preset to reuse your changes in another compatible mission. If you use external settings, export the matching Lua files to Saved Games too.

### Find a Player Aircraft

**Player Aircraft** lists fighters first, with names in alphabetical order within each type. Select one or more types to narrow the list. Click a column heading to sort, click again to reverse the order and a third time to restore the default grouping. Sorting the list keeps the original group order in your exported MIZ.

### Move a Player Aircraft

In **Player Aircraft**, choose an eligible single-aircraft land slot and select **Move to Airbase**. Click a plane icon or choose a Blue or neutral field from the list. The selected icon turns gold. Choose a compatible free ramp stand and confirm. Red rings mark enemy spawns. Stay near Main Blue for predictable distance bands and check parking clearance in DCS.

![Airfield icons and enemy air spawns](../assets/guide/airfields.jpg)

### Reuse Your Aircraft Settings

1. Choose **Player Aircraft → Aircraft Options**. Edit the available module settings, stores, radios, fuel, countermeasures or livery. **Save Aircraft Profile** writes a JSON file with all editable values or only your edits.
2. Open another MIZ and select the same aircraft type. Use **Load Aircraft Profile**. Review the differences and any skipped fields. Check callsigns, tail numbers and datalink IDs before copying them.
3. Choose **Copy Selected Values → Apply to Aircraft**, then **Export New MIZ**. Ordinary mission presets omit these aircraft options. Select **Export number** and enter a label such as Viper for a name like `Mission_[Viper-001].miz`. Date and time, random ID and label only are also available.

**My Modules** reads a local DCS installation or `autoupdate.cfg` with your permission. Check the results manually. Installed files can include trials and disabled modules and cannot verify purchases. Filtering the view leaves the roster unchanged. **Enable only checked aircraft** changes it after confirmation.

[Setup and Configuration Guide](../Documentation/Setup%20and%20Configuration%20Guide.pdf) · [Mission Features Guide](../Documentation/TTI-SP-Mission-Features-Guide.pdf)

## Visual Blue Bullseye Editor

Load a mission and choose **Mission Map Editor → Blue Bullseye**. Click the map to place the orange target or drag it to adjust. The yellow diamond marks the start. The distance in nautical miles and the coordinate readout update as you move.

Drag the background to pan, scroll to zoom at the pointer, or select **Reset View** to fit the start, mission zones and bullseye. For an exact location, choose a reference or type DCS X and Y in metres.

Select **Apply Position** before switching sections. **Restore Original** undoes the edit. **Export New MIZ** saves the point in a new mission and refreshes the second kneeboard page in **Mission Settings** mode. The point stays fixed even when a carrier moves.

[![Blue Bullseye on the offline map with distance and coordinates](../assets/guide/bullseye.jpg)](../assets/guide/bullseye.jpg)

## Automatic Mission Starts

To change the current session, open **F10 → Other → MISSION SETTINGS → Show Current Settings**. Choose **Air Auto-Spawn**, **Ground Auto-Spawn** or **Ground & Naval Auto-Spawn**, select the category and choose **Enable** or **Disable**. The [Mission Features Guide](mission-features.md#task-8) covers in-flight controls.

Under **Air-to-Ground Missions → Automatic Starts**, choose which tasks start automatically. Mission Sequence mode and its six limits are hidden. Loading an older preset skips those settings and keeps the other supported edits. Exporting preserves any legacy sequence values in the source mission.

## Wind Limits

Under **Weather & Time → Wind Limits**, fetched and pasted METARs use **50%** of the reported surface wind by default, then cap it at **25 kt**. An 18 kt report gives 9 kt. For unadjusted reports, set 100% and clear the Surface checkbox. A 25 kt surface wind is already strong. DCS calculates the 1,600 ft layer, which can exceed 50 kt in those conditions. The preview shows a rough estimate.

Set individual limits in knots for the surface, 2,000 m and 8,000 m. Upper limits start off. Manual speeds use m/s and skip the multiplier. **Apply Limits to Current Winds** caps existing values. Opening a MIZ or loading a preset preserves its winds. Preferences are local and only the resulting speeds go into the mission.

## Kneeboard Workshop & Mission Guide

**Refresh your two kneeboard pages without changing the mission.** Load a MIZ and select **Export New MIZ**. Give the copy a new name. In the default **Mission Settings** mode, even a zero-edit export updates Radio & TACAN and Weather & Navigation. Open **Kneeboard Workshop** to preview either page or save the selected JPG.

### Optional Aircraft Start Guides

1. Choose **Mission Settings** or **Standard TTI reference** in **Kneeboard Workshop**. Check **Add Optional Quick Aircraft Start Guide**. It starts off on a fresh mission.
2. Search by aircraft name or filter by enabled player slots. Select one or more guides and click **Apply Guides**. Each adds one to three pages. The picker shows the total before you apply. For the MiG-29A, choose **Full Fidelity** or **Flaming Cliffs** to match your module.
3. Pick an aircraft under **Preview Page**. Use **Previous** and **Next** to move between phases. Follow the numbers across pages. Each step names the control or instrument, then gives the action or the indication to wait for. Keyboard shortcuts assume default DCS bindings.
4. The Workshop links to the official sources. For installed manuals, use the listed file and page numbers. The Gazelle and F-104G entries point to DCS training lessons. Use the full manual for preflight, abnormal starts and the remaining checks before taxi.
5. **Save JPG** saves the displayed page. **Export New MIZ** includes every page of every selected guide in the shared mission kneeboard. The pages work offline. External links open from the Workshop. A JPG shows the source addresses as text.

Use **Choose Aircraft** to change the list. Clear the checkbox to remove the Configurator’s start pages on the next export. Reopening a MIZ recognizes those pages. **Keep original** preserves all kneeboard files. Start guides do not change aircraft slots, start types, Lua settings or saved presets.

#### Sources

TTI quick start guides are shorthand versions of official [DCS](https://www.digitalcombatsimulator.com/en/downloads/documentation/) and module developer documentation only. Use them for DCS simulation. Refer to the full manual for complete procedures and limits.

#### A Personal Recommendation

I support Chuck’s work and wanted to share [Chuck’s Guides](https://chucksguides.com/) with you. They’re well designed, easy to read and use, and consistently high quality. I wrote this edition of the TTI checklists independently, without using his guides.

### Choose a Kneeboard Style

Select **Kneeboard Style** beside **Preview Page**. Try each style on the same page, then click the preview to enlarge it. The app remembers your choice on this computer independently of the app theme and mission presets. Your next **Save JPG** or **Export New MIZ** uses that style, even if you open a different mission and export directly from Mission Overview.

| Style | Appearance |
| --- | --- |
| Vintage Military (default) | Typed numbers, creased paper and a red flight stamp |
| Military Clean | The military form with straight, crisp numbers and plain paper |
| Modern Tactical | Navy headers and a highlighted radio column |
| Spiral Notebook | Ruled paper, handwritten headings and blue ink |
| Night Operations | Muted green text and amber labels on a dark background |
| High Contrast | Large, bold black text on white with strong dividers |

**COM-01** lists radio frequencies, TACAN and ICLS. **NAV-02** gives weather and coordinates. The **Standard TTI reference** sheet is marked **REF** or **REFERENCE**. Choose **Keep original** to disable the style selector and preserve all existing pages. The [paper, artwork and fonts](../assets/kneeboard/CREDITS.txt) are bundled for offline use.

Page two shows start time, clouds, temperature, visibility, QNH and three wind layers, plus the home reference and Blue Bullseye in DDM, DMS, decimal degrees, MGRS and UTM. The start uses the main Blue reference or the selected carrier at mission start. If the kneeboard shows “Projection unavailable,” look up the coordinates on the F10 map.

The [Blue Bullseye Editor](#visual-blue-bullseye-editor) changes only the loaded mission. Presets and external Lua settings omit this map edit.

[![Weather and navigation preview](../assets/guide/navigation.jpg)](../assets/guide/navigation.jpg)

[![Kneeboard Workshop with the Georgian Coast radio sheet](../assets/guide/kneeboard.jpg)](../assets/guide/kneeboard.jpg)

- **Mission Settings** reads supported radio channels, TACAN, ICLS, enabled services, mission time, era, cloud base and QNH. Tanker speeds are true airspeeds when labeled KTAS. Support may wait for a player to spawn.
- **Standard TTI reference** uses a multi-map radio card. Both radio cards omit the Carriers section and AIRBOSS recovery tanker when the map disables carrier operations. For example, Hannover supports carrier operations and Ramstein does not. **Save JPG** also works for individual mission packages.
- **Keep original** preserves your kneeboard. Standard mode removes the generated weather page. Both generation modes leave unrelated pages untouched.
- **Saved Games** settings can change after export. Re-export the MIZ with matching settings to refresh the image.

### Three Offline Manuals

**Documentation → PDF Guides** opens any of the three guides in your PDF viewer before or after loading a mission. The installer and portable ZIP put these files in **Documentation** beside the EXE.

- [Quick Start Guide](../Documentation/Quick%20Start%20Guide.pdf) covers installation and your first flight.
- [TTI SP Mission Features Guide](../Documentation/TTI-SP-Mission-Features-Guide.pdf) covers F10 menus, missions and editor tasks.
- [Setup and Configuration Guide](../Documentation/Setup%20and%20Configuration%20Guide.pdf) covers optional file access, persistence, custom units, map edits and workspace settings.

### TTI SP Mission – Features Guide

**[Read the illustrated guide on GitHub](mission-features.md)** or open **Documentation** before or after loading a mission. Search for **First sortie**, **JTAC**, **Troops in Contact**, **Zeus**, **Convoy1** or **CPS_HELO**. The illustrated guide walks through the F10 menus and DCS Mission Editor. Some older screenshots show earlier menu labels. [Original TTI SP tutorials](https://drive.google.com/drive/folders/177ydPq1tJsOli7tKKKAuPxybfOw2yAo5)

| Move a Ground Convoy | Move Enemy Air Spawns |
| --- | --- |
| [![Convoy waypoint settings](../assets/guide/06image18.jpg)](../assets/guide/06image18.jpg) | [![CPS spawn areas](../assets/guide/08image4.jpg)](../assets/guide/08image4.jpg) |
| Edit route groups **Convoy1** through **Convoy10**. Keep their group names intact. | Move **CPS-1** through **CPS-10** for non-WWII fighters. Check **CPS_HELO** separately for WWII and helicopter starts. |

## CTLD Buildables

Open **CTLD & CSAR → CTLD Buildables** to edit the F10 menu in `CTLD and CSAR Settings.lua`. Use up to eight entries. Click a unit for a searchable list of the current MIZ's Blue ground templates. Aircraft, ships, submarines and Red units are excluded. These are database choices, and individual groups still need testing in DCS. Enter a unique menu name, crates required, kilograms per crate and the available stock. Step below zero to select Unlimited (Lua `nil`). Remove a row to free a slot, then use Move Up or Move Down to change menu order.

The same list is used for MIZ export, Saved Games and presets. Reset Section restores the imported order and settings. Separate sections cover FARP, FOB and repair construction, CSAR Settings and CSAR Hostile Spawn Pools. Weight, rope length and smoke colors are visible without Advanced Settings. The embedded CTLD implementation and built-in troop groups are left unchanged.

## Native DCS JTAC

In Modern or Cold War, open **Air-to-Ground Missions → Mission Settings** and enable **Native DCS JTAC**. With a compatible aircraft and an active ground mission, open **F10 → Other**. Both paths request the same service.

- **FRIENDLY AIR SUPPORT → Request JTAC - 9-Line**
- **MISSION INTEL & NAVIGATION → JTAC / AFAC → Request JTAC - 9-Line**

Each eligible mission can have its own controller, callsign and assigned 271–275 MHz AM frequency. Tune the frequency shown for your mission, then check in using the assigned callsign. See [JTAC and laser codes](mission-features.md#task-4) for drone reports and designation.

## Troops in Contact

Open **Air-to-Ground Missions → Troops in Contact**. Automatic events and manual requests work independently. Under **F10 → Other**, use **MISSION SPAWNING → Start Troops in Contact** for a request and **MISSION INTEL & NAVIGATION → Troops in Contact** for a report. Set the time between attempts, simultaneous event limit, aircraft distances, infantry counts, squad separation and smoke markers. Equal minimum and maximum values give a fixed interval, distance or count.

Select at least one spawn reference. Each event picks a reference. **PLAYER** uses an active Blue player’s current position. **POINT** uses the first Blue player’s spawn. **ZONE** ignores distance limits and requires a trigger zone such as `TroopsInContactZone-1`. Ordinary `MissionZone-#` triggers do not count. Check the zones in your mission before choosing ZONE.

The editor changes only settings present in the mission. Older missions need the corresponding TTI scripts and settings to support these features.

## Ground Mission Zones

### Distance Bands

The first tab opens a visual editor with a live map. Drag either handle or enter an exact minimum or maximum in nautical miles. Drag the colored bar to move both limits together. Each slider uses its own labeled scale. Drag the maximum to the right edge and release to expand the scale, or type a larger value. Select **Ignore Distance Band Limits** to ignore the limits while retaining both values. **Reset** restores the imported band and its checkbox.

Counts show mission zone centers inside each range before runtime exclusions such as active or completed missions. Use **Settings Table** for the original fields, or **Open Full Map** to see overlapping rings. Zoom to 15 NM for short ranges or fit all mission zones. Hover to measure distance and see which ranges include a location. Use the checkboxes to isolate ranges without changing the mission. Random ranges have no ring.

Click **Focus** on a range to see green squares for matching zone centers and gray dots outside the limits. Select a zone from the nearest-first list to locate it. **All Bands** shows the distance rings together. The map holds its scale while you edit. Check **Fit Zone in View** to keep the outer ring visible as the range changes. Panning, scrolling to zoom or selecting a fixed radius turns this off. **Reset View** restores the selected framing. The bottom right shows the visible width in nautical miles. **Fit Zones** shows the full zone layout. Choose **Open Full Map** to compare several boundaries. The dashed line marks the minimum and the solid line marks the maximum. Choose separate starting references for fixed-wing and helicopter missions and set the carrier update interval. The preview uses starting positions. Actual carrier movement and runtime zone availability can change the result.

### Check and Manage Zones

Open a TTI MIZ and select **Ground Mission Zones → Check and Manage Zones**. Verify Numbering checks for a continuous sequence starting at MissionZone-1, regardless of the order of trigger entries. Search the list or select a row to locate its center in the north-up preview. See **How to Edit Ground Mission Zones** for DCS editing instructions.

- **Add Missing Zones** fills gaps up to the highest existing number. Each new zone gets a unique ID and copies the nearest numbered original, preferring the lower number on ties. Review each new position in DCS for terrain, roads, other triggers and mission logic. The map shows zone centers. Click a point to select its numbered zone.
- **Delete Zones** removes the requested count from the highest numbers down. **Delete All Except MissionZone-1** keeps one template for a rebuild. Filters never change which numbers are removed. Check the confirmation list before proceeding.
- **Use Undo and Redo in the Edit menu to restore staged zone edits in this session.** Each confirmed operation first exports a timestamped backup MIZ of the current state, including pending edits, to TTI Zone Backups beside the source or a folder you choose. If backup fails, nothing changes. Open that file to recover. Use Export New MIZ to save the edited layout to a new file. Presets and Saved Games Lua exports exclude zone changes.
- Keep your persistence files separate. Check old saved progress and any custom trigger references before using a different layout. No scripts or persistence files are automatically rewritten to match zone changes.

Easy, Hard and SEAD use `mainBlueAirbase`. Helicopter and Infantry use `mainBlueAirbase_helo` when available, otherwise the main reference. A nearby airfield supplies the label. If the main reference is absent, the map can use a marked player airfield estimate. Distances use DCS grid coordinates. The offline coastline is approximate and may omit small islands or inland water. Confirm terrain and placement in the DCS Mission Editor.

Map data comes from Natural Earth 1:110m public domain outlines distributed with GeoPandas 0.14.4, projected using terrain parameters from pydcs 1.0.0. Only the resulting JSON is needed at runtime.

### Standard Mission Options

**Standard Mission Options** lets you enforce 25 DCS settings in the exported MIZ. Check Enforce before changing a value. An enforced Off or zero overrides the pilot setting. Clearing Enforce removes the override. DCS players who select “No force from mission, use mine” can ignore these overrides. Presets, recap and reset include mission options. Saved Games Lua export does not carry DCS mission options.

Existing unrecognized values are preserved. The extended F10 editor and Supercarrier IMC switch are not implemented. Non-auto spotting dot values are shown by DCS number because their individual labels could not be verified.

## Local Unit Icons

The B-1B, B-17G, C-17A, Il-76MD and An-26B have their own silhouettes. The B-52 and C-130 silhouettes also represent the Bomber and Transport categories. Category filters still include all aircraft in that role. A local replacement or hidden icon applies to the entire category, including aircraft with their own silhouettes.

Place local artwork in `assets/unit-icons/` in the source folder or `tti_configurator_data/assets/unit-icons/` in the extracted Windows app. Restart after replacing files. The player list, spawn pools and Zeus workshop use the same artwork. Keep the original aspect ratio. Transparent PNGs with light artwork work well against the dark UI.

Use the lowercase class names `cap`, `attacker`, `bomber`, `wwii`, `transport`, `helicopter`, `unarmed`, `armored`, `mbt`, `aaa`, `sam`, `infantry`, `ship` or `other`. The app looks for PNG, SVG, WebP, JPG and JPEG in that order. If no readable override exists, an empty file such as `bomber.hide` hides that icon. Otherwise the bundled silhouette is used.

The local override folder is ignored by Git. Windows builds include it, so remove any private preview images before distributing a build.

## Find Settings and Undo Changes

- **Edit → Global Search** (**Ctrl+Shift+F**) searches all settings. **View → Favorites and Recent** opens your pinned or recently changed settings. Select a settings row and use **F1** for details or **Ctrl+D** to pin it. Favorites are saved locally and appear when the corresponding setting exists in a mission.
- **Advanced Settings** remembers your preference. A count shows hidden edits across the mission. Open Global Search → Hidden edits to review them. Opening an advanced search result reveals it without changing the saved preference. Inactive controls show what must change to enable them.
- **Ctrl+Z** undoes a mission edit. **Ctrl+Y** or **Ctrl+Shift+Z** redoes it. History holds up to 60 steps for the open mission. Rapid adjustments may be grouped. Exported files, backup files, preferences and data packs are outside mission history. **Undo Map Move** works on map changes only.
- An amber **!** beside a workspace marks an export validation issue. Hover for details or use **Validate Mission** on Mission Overview for a full check.

## Review Changes Before Export

![Filter F-16 slots, set hot starts and review the orange pending status](demos/pending-edits.gif)

Click the status next to **Export New MIZ**, choose **Edit → Review Changes** or press **Ctrl+Shift+R** to see what differs from the imported mission. Press **Enter** on a linked row to edit it. Orange **Pending edits** means the current setup differs from the last MIZ export or, before the first export, the imported setup. Saving a settings preset or aircraft profile leaves that status unchanged.

The export dialog shows playable slots, kneeboard mode, settings source and changes grouped by area. A Saved Games companion requires the matching external Lua files. After exporting, green **MIZ exported** means the current setup matches that copy. The Changes tab still compares it with the imported mission.

## App Settings and Themes

Choose **Edit → App Settings** or press **Ctrl+,**. For appearance options, **View → Visual Settings** takes you straight to themes, text or backgrounds. Preferences stay on this computer and leave the mission, presets and exported MIZ files unchanged.

![General preferences in App Settings](../assets/guide/app-settings.jpg)

- **Text**<br>Preview a font and choose Compact, Standard or Large. New profiles use **Inter** and **Compact**. **Restore General Defaults** returns to these choices. Select **Theme Default** to use each theme’s own fonts.
- **Map Background**<br>Maps open with **Strong Relief**. To use the original map, choose **General → Backgrounds → Map Background → Flat** and select **Save Settings**. Both views work offline. Switching backgrounds keeps your zoom, routes, range circles and mission coordinates in place. If terrain data is unavailable, the map falls back to Flat.
- **Map Credits**<br>The shaded terrain uses [real-world elevation and shoreline data](../assets/terrain/relief/CREDITS.txt). Coastlines and historical terrain may differ from DCS. Use the DCS Mission Editor to check exact placement near the shore.
- **Photos**<br>Rotate photos, keep the current photo or hide photos. The rotation interval applies when the theme has no fixed background.
- **Startup**<br>Choose whether to play the intro video and check for updates when the Windows app starts. You can still replay the video and check for updates manually.

**Save Settings** saves both tabs. **Cancel** or **Esc** discards pending changes. **Restore General Defaults** resets the General tab and keeps your theme and custom screenshots.

### Choosing a Theme

![Choose a theme in the Configurator](../assets/guide/themes.jpg)

Choose **View → Visual Settings → Themes** or open the **Themes** tab in **App Settings**. Click a tile to preview the welcome screen or your open mission. **Save Settings** remembers the look on this computer. **Cancel** or **Esc** restores your previous selection. **TTI Classic** is the original blue theme with rounded controls. New profiles use Classic. Existing theme choices are preserved. **TTI Operations** is available in the gallery. Themes leave mission data, map symbols and exported files unchanged. The launcher and simulator styles are independent interpretations using local fonts. **Art Credits** lists the [artists, sources and licenses](../assets/themes/CREDITS.txt) for the special editions.

The gallery includes **Red & Black** in Original. Falcon BMS 4.37, Assetto Corsa · CM, War Thunder, ARC Raiders and League of Legends include a shortcut bar when a mission is open. Reference names identify styles in the picker. The workspace uses TTI branding throughout. Gun Nut remains available under Legacy while it is your saved selection. Applying another theme retires it from your picker.

Use the category selector in **Themes** to browse Aircraft, Games, Desktop and other styles. The F/A-18C, F-16C, F-14 and Su-27 themes display matching photographs and instrument overlays. Aircraft selection in the mission is independent of this preference.

To use your own screenshot, select a tile, click **Choose Screenshot…** and choose a JPG, PNG or WebP file. **Save Settings** saves the local file path for that theme. **Reset Image** restores its default background. **Cancel** discards pending image and style changes. Keep the file in place. If it moves or becomes unreadable, the default returns. **Show Photos** restores backgrounds if they were hidden. The Configurator never includes your theme screenshots in a mission export.

## Updating and Recovery

The Windows app checks for published releases in the background at startup. For a manual check, choose **Help → Check for Updates → Configurator**. To switch off automatic checks, open **Edit → App Settings → General → Startup**. **Skip Version** hides automatic prompts for that release. **Remind Me Later** checks again on the next launch. An offline check never interrupts startup.

Read the release notes before choosing **Download & install**. Save any mission and photo changes when prompted. A cancelled or failed save stops the update. Leave the app in a writable folder and close other copies before installing. For protected installations, use the launcher as described above.

The app downloads only from this project's GitHub releases over HTTPS and checks the size, GitHub SHA-256 digest, ZIP paths and embedded version. It trusts the repository and GitHub's release metadata. There is no separate publisher signing key. A helper in `tti_configurator_data` backs up the app, restarts it and rolls back if replacing files or starting the new version fails. The temporary backup is removed after startup. For power loss during replacement, look for `.tti-update-*/previous` in the app folder and keep a copy before extracting a fresh release.

User missions, presets and Saved Games stay separate. A modified bundled TTI-data.json, including imported photos, carries forward as a whole. A legacy data pack beside the EXE still takes precedence. Custom unit icons are retained. Enable **Documentation → Developer Mode** to show **Data Pack** in the sidebar for this session. Use **Load Data Pack** to reopen a pack you saved under another name. Turning off Developer Mode hides the menu and leaves the loaded data intact.
