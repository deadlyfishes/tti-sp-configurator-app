# TTI SP Mission – Features Guide

A cockpit and editor reference for Through The Inferno Single Player v2.9.2a. Every TTI radio path below starts at **F10 → Other**. Menu availability depends on the aircraft, terrain and mission settings.

[Download TTI SP missions](https://throughtheinferno.com/single-player-missions/) · [Join Discord](https://discord.gg/throughtheinferno) · [Original illustrated tutorials](https://drive.google.com/drive/folders/177ydPq1tJsOli7tKKKAuPxybfOw2yAo5)

Try the original mission first. The optional [Quickstart Config Wizard](configurator.md#quickstart-config-wizard) can suggest changes to the same settings you edit by hand.

## Moving Aircraft, Bases and Mission Objects

**Start in the Configurator.** Use **Mission Map Editor** for Blue Bases, enemy air spawns, bomber targets, tanker and AWACS tracks, and supported carriers. Drag a point, select **Apply Position** and repeat for each point. For a player slot, use **Player Aircraft → Move to Airbase**. Save a copy with **Export New MIZ**.

**Before moving your start**, consider how the mission was designed. The mission designer places objectives, support assets and enemy spawns around the original Blue airbase. Moving a player slot can change flight times and exposure to threats. Moving the Blue reference can change which zones fall inside the mission distance bands. The objectives and support tracks stay where they were. For the intended pacing, start near the original base. After a move, check **Ground Mission Zones → Distance Bands**, tanker coverage and the red enemy spawn rings. Moving the helo reference carries its linked FARP.

**Move the ATIS relay with Main Blue.** In **Mission Map Editor → Blue Bases**, select **mainBlueAirbase** and a Blue field. In Dynamic ATIS missions, **Auto** prefers a free helicopter pad, then a compatible shared ramp. Pick a stand to override Auto. The purple ring previews the relay. **Apply Position** and **Undo** affect the base and relay together. If no stand is available, free one or choose another field.

Use **Export New MIZ** and check clearance and radio reception in DCS. The reporting field and tower frequencies follow Main Blue. Moving a player slot or the helo reference leaves the relay alone. Fixed ATIS missions keep their original relay. Normandy and Mariana Islands WWII have no main ATIS.

**When to use the DCS Mission Editor.** Use it if you prefer, or when adding new slots, reshaping numbered ground zones or rebuilding convoy routes. Open a copy and save it under a new name. Reopen that MIZ in the Configurator to review your changes.

**Multiple slots of the same aircraft.** For two F-16 slots, create two separate groups in the DCS Mission Editor with one Client aircraft in each. Give each group its own name and parking spot. Reopen the MIZ in the Configurator to adjust each slot independently. If you use channel linking, link up during play.

[Download the illustrated PDF](../Documentation/TTI-SP-Mission-Features-Guide.pdf) · [Set up the Configurator](../README.md)

**Before flying** press **Ctrl+Shift+R** to review changes. Orange **Pending edits** means you still have edits to export. Green **MIZ exported** means the configuration matches the exported file. Check validation warnings separately. The latest source may include controls that are missing from older Windows builds.

## Contents

1. [First Sortie & F10](#task-1)
2. [Intel & Navigation](#task-2)
3. [Ground Objectives](#task-3)
4. [JTAC & Laser Codes](#task-4)
5. [Troops in Contact](#task-5)
6. [Air Missions & Backup](#task-6)
7. [EWR & AWACS](#task-7)
8. [Auto-Start & Progress](#task-8)
9. [Radio Card & Tankers](#task-9)
10. [Carrier Ops & ATIS](#task-10)
11. [Traffic & Utilities](#task-11)
12. [Zeus Map Commands](#task-12)
13. [CTLD & Construction](#task-13)
14. [CSAR & Cargo Flights](#task-14)
15. [Move Mission Zones](#task-15)
16. [Rebuild & Test Zones](#task-16)
17. [Move Reference Points](#task-17)
18. [Move Ground Convoys](#task-18)
19. [Move Ship Convoys](#task-19)
20. [Move CPS Air Spawns](#task-20)
21. [Move Support Tracks](#task-21)
22. [Air Defense Zones](#task-22)
23. [Move Carrier Routes](#task-23)
24. [Export & Troubleshoot](#task-24)

<a id="task-1"></a>

## 1. First Sortie & F10

Start with one ground mission. Aircraft, terrain, mission era and settings change which commands appear. Older screenshots show the layout. Follow the menu names in the text.

1. **Enter the Mission**<br>Extract the downloaded ZIP. Put the .miz in the Missions folder of your active DCS Saved Games profile. In DCS choose Mission → My Missions, open the file, select a playable slot and click Fly Mission. Unpause and let the scripts initialize.
2. **Open the Radio Menu**<br>Open your aircraft’s communications menu and choose F10 → Other. All TTI radio paths in this guide start there. The F10 map opens separately. Use Next or Previous if a command is on another page.
3. **Check Before Requesting**<br>Check MISSION INTEL & NAVIGATION → Detailed Mission Intel & Coordinates for an active Easy mission. If none is running, choose MISSION SPAWNING → Air-to-Ground Missions → Start A2G Easy. Wait for the mission name.
4. **Return to the Field**<br>Open MISSION INTEL & NAVIGATION → Home Airbase Directions and choose your destination. For script status, open MISSION UTILITIES → Script and Settings Status.

![Older F10 menu. Follow the command names above. The order and function keys can change.](../assets/guide/04image24.jpg)

Older F10 menu. Follow the command names above. The order and function keys can change.

[Back to contents](#contents)

<a id="task-2"></a>

## 2. Intel & Navigation

Start at F10 → Other. Match the mission name in the report to your assignment. Choose a timed display, including 6 minutes or 8 minutes where offered.

1. **Find Your Mission**<br>Open MISSION INTEL & NAVIGATION → Detailed Mission Intel & Coordinates. Choose All Ground Missions or All Ground & Naval Missions for a compact overview. Select an individual mission for the full report.
2. **Enter the Coordinates**<br>Follow the entry line for your aircraft. The F-16C report gives degrees and decimal minutes with the ICP key sequence. In the F/A-18C, match UFC PRECISE or UFC STD to your waypoint setting. Use the corresponding degrees, minutes and seconds without rounding them yourself.
3. **Get a Quick Steer**<br>Open MISSION INTEL & NAVIGATION → Quick Heading & Range. Pick your mission, then a duration or Start Continuous HDG/RNG. To end every loop, choose MISSION INTEL & NAVIGATION → Stop All Continuous HDG/RNG.
4. **Find Your Way Home**<br>Open MISSION INTEL & NAVIGATION → Home Airbase Directions. Select Home Blue Airbase for fixed wing or Home Blue Airbase Helo for helicopters. Each Carrier - [ship] entry appears only after that carrier spawns.

![Match the reported mission name to the marked area on the F10 map.](../assets/guide/04image21.jpg)

Match the reported mission name to the marked area on the F10 map.

[Back to contents](#contents)

<a id="task-3"></a>

## 3. Ground Objectives

Under MISSION SPAWNING → Air-to-Ground Missions, select a Start command for the task you want. Mission settings determine which tasks appear.

1. **Pick a Task**<br>Easy and Hard draw from separate ground pools. Helo and Infantry Assault use the helicopter distance reference. SEAD selects the air-defense task. Convoy Hunt uses a moving route instead of the numbered ground zones.
2. **Read the Objective**<br>Check Detailed intel for the active type. When mission objectives are enabled, the settings can specify vehicles, structures or a random choice and an objective size. A cluster can contain several required objects.
3. **Check Progress**<br>Use the mission messages to confirm the objective is complete. Remaining defenders and the named objective are different things. If another request is refused, look for an active mission or a pending acceptance prompt.
4. **Remove an Active Mission**<br>Choose DEBUG MENU → Remove Active Missions. With the debug menu off, eligible commands appear under MISSION SETTINGS → Remove Active Missions. Removing a task does not complete it or disable future automatic starts.

![Older F10 menu. Current commands start the selected mission directly.](../assets/guide/04image14.jpg)

Older F10 menu. Current commands start the selected mission directly.

[Back to contents](#contents)

<a id="task-4"></a>

## 4. JTAC & Laser Codes

### Native DCS JTAC

When Native DCS JTAC is enabled, compatible aircraft in Modern and Cold War can request a 9-line through either radio path below. Both start under F10 → Other.

1. **Enable Native DCS JTAC**<br>In the Configurator, open Air-to-Ground Missions → Mission Settings and enable Native DCS JTAC. Check that your aircraft can tune 271–275 MHz AM.
2. **Request a 9-Line**<br>Choose either path, then select the active ground mission.<br>FRIENDLY AIR SUPPORT → Request JTAC - 9-Line<br>MISSION INTEL & NAVIGATION → JTAC / AFAC → Request JTAC - 9-Line
3. **Check in**<br>Each eligible mission can have its own controller, callsign and assigned 271–275 MHz AM frequency. Tune the channel in the reply. On the aircraft radio, select JTAC → the assigned callsign → Check In. Reselect the mission in F10 to recall the assignment.
4. **Confirm the target**<br>The radio controller gives you the 9-line. A separate AFAC drone can provide laser designation or smoke when available. Compare its target with the controller’s instructions.

### Drone reports and laser codes

Drone reports and laser codes appear when JTAC drones are enabled. These controls are separate from the native DCS 9-line and Zeus map commands.

1. **Request the Target Report**<br>Choose MISSION INTEL & NAVIGATION → JTAC / AFAC → Target Reports. Select a duration. Match the mission name and reporting drone to your assignment.
2. **Read the Current Code**<br>Choose MISSION INTEL & NAVIGATION → JTAC / AFAC → Show Laser Codes. To change a code, use Change JTAC 1 Laser Code or Change JTAC 2 Laser Code when available. Check Show Laser Codes again before using it.
3. **Distinguish the Marks**<br>A smoke request for an active mission marks the area. Drone target smoke has its own setting. If a report is empty, check for an active supported task and allow time for the drone to acquire a target.
4. **Check SEAD Separately**<br>Look for the JTAC drone switch and the separate SEAD drone option in the mission settings. Having JTAC available for Easy missions does not guarantee a SEAD report.

![A JTAC report groups mission, designation and target information.](../assets/guide/04image7.jpg)

A JTAC report groups mission, designation and target information.

[Back to contents](#contents)

<a id="task-5"></a>

## 5. Troops in Contact

Troops in Contact (TIC) can run on its own timer or by request. The menu switch and the automatic event switch are independent.

1. **Request an Event**<br>Choose MISSION SPAWNING → Start Troops in Contact. For a timed report, open MISSION INTEL & NAVIGATION → Troops in Contact.
2. **Identify Both Groups**<br>Orange smoke marks hostile infantry and blue smoke marks friendlies when their respective settings are on. Read the report before relying on smoke. Losing all friendly troops fails the event. Removing all hostile troops while friendlies survive ends it successfully.
3. **Choose Where Events Occur**<br>In Air-to-Ground Missions → Troops in Contact, PLAYER uses a live Blue player. POINT uses the first Blue player spawn location. ZONE samples land inside named trigger zones such as TroopsInContactZone-1. Choose only ZONE to constrain the test to those areas.
4. **Set Urban Search Chance**<br>Under Spawn location, choose how often TTI looks near buildings for the two squads, especially the troops needing rescue. At 0% it picks random sites. At 100% it always tries an urban search. If that fails, both squads can use clear ground. The default 75% describes search attempts. It also applies to manual starts.
5. **If Nothing Starts**<br>Check the active event limit, Blue player presence, suitable land and allowed references. For automatic calls, also check the time window and whether events can run without ground mission auto-starts.

![Air-to-Ground Missions contains the event and ground mission controls.](../assets/guide/ground.jpg)

Air-to-Ground Missions contains the event and ground mission controls.

[Back to contents](#contents)

<a id="task-6"></a>

## 6. Air Missions & Backup

Use MISSION SPAWNING → Air-to-Air Missions for an enemy flight. Choose FRIENDLY AIR SUPPORT for help. Random Air Traffic has separate controls.

1. **Request One Flight**<br>Choose Start A2A Easy, Start A2A Normal, Start A2A Hard, Start Enemy Elite Squadron, Start Bomber Intercept, Start A2A Helo or Start Random A2A. Wait for the response before requesting another flight.
2. **Manage Repeated Flights**<br>Open MISSION SETTINGS → Air Auto-Spawn. Select Enemy Fighters, Enemy Bombers, Enemy Helicopters or Friendly CAP where available. Choose Enable or Disable. Disabling a cycle leaves aircraft already in flight alone.
3. **Call Friendly Support**<br>For cover, choose FRIENDLY AIR SUPPORT → Request CAP - Airfield. For ground support, choose FRIENDLY AIR SUPPORT → Request CAS - Airfield. Choose your current position or the normal route. Some carriers also offer CAP.
4. **Check What Launched**<br>Read the launch message and use Friendly Picture if EWR is running. A request to your current position uses the location at the time of the request. Allow time for the flight to arrive.

![Older F10 menu. Air Auto-Spawn is now under MISSION SETTINGS.](../assets/guide/04image13.jpg)

Older F10 menu. Air Auto-Spawn is now under MISSION SETTINGS.

[Back to contents](#contents)

<a id="task-7"></a>

## 7. EWR & AWACS

EWR gives text reports. AI AWACS is a radio aircraft. A quiet radio and missing automatic text reports have different causes.

1. **Ask for One Picture**<br>Under F10 → Other → AWACS (EWR) Reports & Settings, choose Contact Report. Use Friendly Picture to identify the friendly picture separately. Read the report header for reference, units and column order.
2. **Tune Recurring Reports**<br>Open Preferences and select the contact report setting. Adjust frequency, distance cutoff, units and line count where offered. A short cutoff or a small display count may hide contacts. Enable header help if the columns are unfamiliar.
3. **Check the Mission Controls**<br>The EWR script switch, ongoing report preference and attention sound are distinct. Turning the tone off leaves the text system available. Some older missions override settings. Use Validate Mission to check for warnings.
4. **Use the Radio Aircraft**<br>For a supported era, read the AWACS entry on the generated kneeboard and tune the indicated radio. Open the DCS communications menu for that aircraft. The example MIZ uses Overlord 1-1, while older reference cards say Focus.

![Older EWR display. Read the reference, units and column headings on your own report.](../assets/guide/04image11.jpg)

Older EWR display. Read the reference, units and column headings on your own report.

[Back to contents](#contents)

<a id="task-8"></a>

## 8. Auto-Start & Progress

Use the radio menu to adjust automatic starts during this flight. Use the Configurator to change the defaults for your next launch.

1. **Inspect Current State**<br>Check MISSION SETTINGS → Show Current Settings. Open MISSION SETTINGS → Air Auto-Spawn for aircraft. For surface missions choose MISSION SETTINGS → Ground Auto-Spawn or MISSION SETTINGS → Ground & Naval Auto-Spawn, depending on the map. Select a category, then Enable or Disable.
2. **Accept the Next Task**<br>If the mission requires acceptance, open MISSION ACCEPT LIST and select the offered task. A separate option can require acceptance of the first automatic mission. Single random mode can hide the normal ground family menus.
3. **Check Automatic Starts**<br>In Air-to-Ground Missions, open Automatic Starts to choose which tasks start on their own. The configurator hides Mission Sequence mode and its limits. Older presets skip those settings.
4. **Keep or Reset Progress**<br>Completed-zone persistence can exclude a zone on a later launch. Preserve your existing save before testing a rebuilt layout. For a clean test, turn persistence off in a separate mission copy and restart it.

![Older F10 menu. Use MISSION SETTINGS for the current status and automatic starts.](../assets/guide/04image2.jpg)

Older F10 menu. Use MISSION SETTINGS for the current status and automatic starts.

[Back to contents](#contents)

<a id="task-9"></a>

## 9. Radio Card & Tankers

In Kneeboard Workshop, choose a [Kneeboard Style](configurator.md#choose-a-kneeboard-style) and switch Preview Page to check both sheets. Vintage Military is the default. Try Military Clean for upright numbers or High Contrast for larger text. The app remembers your style on this computer. In Mission Settings mode, Export New MIZ refreshes both pages even without edits. Save JPG writes just the page in the preview.

Flying from a cold start? Add [optional aircraft start guides](configurator.md#optional-aircraft-start-guides) to the mission kneeboard. Follow the numbered controls and timing cues across one to three pages per aircraft. These TTI guides are shorthand versions of official DCS and module developer documentation only. Select an aircraft in the preview to see its sources.

1. **Choose the page**<br>Page one lists radios. Page two shows weather, the mission start and Blue Bullseye. Standard TTI reference replaces both with one reference radio sheet. Both radio sheets omit carriers and the AIRBOSS recovery tanker on maps without carrier operations. Keep original leaves every page untouched.
2. **Read the columns**<br>Radio values are MHz AM unless marked otherwise. TACAN gives channel and band. A/A identifies an air-to-air beacon. ICLS is a separate landing channel. Use the DCS kneeboard page controls to find Radio & TACAN.
3. **Find the right tanker**<br>Choose boom or basket to match your module. The mission sheet shows configured true airspeed in KTAS when known. The standard sheet carries the earlier reference speeds. A listed tanker can wait for a compatible player unless forced to start.
4. **Check changes**<br>Open Mission Map Editor → Blue Bullseye. Click the map or drag the orange target. Select Apply Position and use Export New MIZ in Mission Settings mode to refresh the second kneeboard page.

![Kneeboard Style applies to the preview, saved JPGs and generated pages in the exported MIZ.](../assets/guide/kneeboard.jpg)

Kneeboard Style applies to the preview, saved JPGs and generated pages in the exported MIZ.

[Back to contents](#contents)

<a id="task-10"></a>

## 10. Carrier Ops & ATIS

A carrier group, AIRBOSS, the recovery tanker and ambient deck traffic have separate controls. Check the terrain and era before requesting a service.

1. **Get Field Information**<br>Choose MISSION UTILITIES → ATIS → Station and Tower Frequencies. Select Start ATIS if needed. Tune the broadcast frequency. Tower and carrier marshal use separate channels.
2. **Check the Ship**<br>In Carrier Settings check the carrier enable switch and whether it waits for a player slot. Modern and Cold War use the CVN, LHA and Kuznetsov paths in this build. WWII uses Essex. Inland theatres may suppress carrier operations.
3. **Deck and Land Slots**<br>When you disable a deck slot in Player Aircraft, choose No to keep the ship available for other flights. Yes turns off that carrier and its other deck slots. Turning a ship off in Carrier Settings also disables its deck slots. Land starts stay available. To restore a deck slot, enable the ship and then select the slot in Player Aircraft. Undo reverses the whole change.
4. **Read the Recovery Plan**<br>Use AIRBOSS messages for the active case. In this build, visibility above 5 NM with a cloud base above 3,000 m selects Case I. With the same visibility and a base above 1,000 through 3,000 m it selects Case II. Otherwise it selects III. A forced case overrides this.
5. **Manage the Deck**<br>Open MISSION UTILITIES → Supercarrier Deck Layout when available. Choose a layout and check occupied spots. Remove All Deck Statics clears the layout. The recovery tanker has its own switch.

![Older deck menu. Use MISSION UTILITIES → Supercarrier Deck Layout for the current commands.](../assets/guide/04image10.jpg)

Older deck menu. Use MISSION UTILITIES → Supercarrier Deck Layout for the current commands.

[Back to contents](#contents)

<a id="task-11"></a>

## 11. Traffic & Utilities

Ambient flights, mission fighters and friendly reinforcements can all be flying at once. Change one source at a time when troubleshooting traffic or performance.

1. **Request Ambient Traffic**<br>Open MISSION UTILITIES → Random Air Traffic → Blue Traffic or Red Traffic. Choose the flight type. Carrier choices depend on the ship and mission. Each traffic type starts only once per session.
2. **Change Future Traffic**<br>In Random Air Traffic choose the coalition and era, then adjust its roster and quantities. Test with the same aircraft, time and starting location. Reduce simultaneous automatic missions if the field is still crowded.
3. **Check Script Status**<br>Choose MISSION UTILITIES → Script and Settings Status. If a command is missing, check the relevant script and mission settings before trying again.
4. **Restart Support or Clear Traffic**<br>With debugging enabled, open DEBUG MENU → AWACS & Tankers for Reset AWACS or Reset Tankers. Under DEBUG MENU → Remove Active Missions, Remove Blue Traffic & Reinforcements also affects support flights.

![Older F10 menu. Select Blue Traffic or Red Traffic under Random Air Traffic.](../assets/guide/04image29.jpg)

Older F10 menu. Select Blue Traffic or Red Traffic under Random Air Traffic.

[Back to contents](#contents)

<a id="task-12"></a>

## 12. Zeus Map Commands

A Zeus command is text inside a new F10 map marker. TTI reads it when the marker is removed. Use a private test copy while learning.

1. **Check the Command List**<br>Choose MISSION UTILITIES → Map Marker Commands. In Zeus Commands Workshop, select a supported command and click the row to copy it. Check the reason shown if a command is disabled.
2. **Try a Signal**<br>Place a new mark on the F10 map over open ground. Enter -smoke red as the entire text, finish editing and then delete that mark. Look for the smoke at that point. A mark left on the map has not triggered the command.
3. **Request a Mission**<br>If marker starts are enabled, try -start a2g_easy. TTI selects the mission area. Moving this marker does not select a particular MissionZone. A supported -create command instead uses the marker position and an exact registered group or template name.
4. **If Nothing Happens**<br>Check F10 Map User Marks in Standard Mission Options, the Zeus master and coalition permissions, the exact spelling and whether the mission is already active. For help use -show commands.

![Finish entering a command, then remove the marker to run it.](../assets/guide/07image15.jpg)

Finish entering a command, then remove the marker to run it.

[Back to contents](#contents)

<a id="task-13"></a>

## 13. CTLD & Construction

CTLD moves troops and builds equipment from crates. Its radio options depend on your aircraft, the mission settings and your position. Start in an eligible helicopter at a marked loading area.

1. **Check the loading area**<br>If CTLD is set to load on helicopter spawn, take a suitable slot before looking for the menu. Check the load-zone smoke setting. The example uses white smoke. Land in the zone or meet the configured hover requirements.
2. **Move a team**<br>Use the CTLD troop menu to select an available team, then confirm the load before leaving. At a suitable destination use the troop deployment option. Dropped units may move toward a nearby mission zone if that setting is on.
3. **Build from crates**<br>Choose a buildable, request the required crates, load and transport them, then unload the matching set close together. Use the build option and wait for completion. In the example, SAM-Hawk takes three crates. Check the current quantity and weight in CTLD & CSAR → CTLD Buildables.
4. **Troubleshoot a missing build**<br>Check crate distance, move-before-build, restrictions inside load zones, aircraft capacity and build time. FARPs and FOBs have separate enable switches and crate counts. Use dry, open ground with room for the supporting objects.

![Buildables show the menu name, template and crate requirements for this mission.](../assets/guide/logistics.jpg)

Buildables show the menu name, template and crate requirements for this mission.

[Back to contents](#contents)

<a id="task-14"></a>

## 14. CSAR & Cargo Flights

A CSAR recovery carries a pilot. A Transport Cargo Mission checks delivered objects. Neither uses the CTLD build command.

1. **Request a Rescue**<br>Choose MISSION SPAWNING → Start CSAR Mission. Follow the survivor details in the CSAR menu and messages. A compatible helicopter may be needed to initialize the script. Enemies can spawn around a downed pilot.
2. **Complete the Pickup**<br>Use the reported location and smoke. Land close to the survivor and wait for the onboard confirmation. This sample allows the pilot to run toward you and uses a 30 m loading distance. Return to an eligible friendly base or FARP and wait for the rescue message.
3. **Take a Freight Job**<br>The C-130J-30 and CH-47F can use F10 → Other → Transport Cargo Missions → Accept Mission. Park with room behind you. Read the destination and load list, then load all spawned items with the aircraft cargo system. Status repeats the assignment.
4. **Confirm Delivery**<br>Unload near your aircraft at the named destination and remain there for the automatic check. The example searches within 120 m of the aircraft. Check for missing pieces before leaving. Abort Mission cancels the active assignment.

![Select an appropriate slot before looking for aircraft-specific menus.](../assets/guide/players.jpg)

Select an appropriate slot before looking for aircraft-specific menus.

[Back to contents](#contents)

<a id="task-15"></a>

## 15. Move Mission Zones

Start in Ground Mission Zones to check coverage. Use the DCS Mission Editor to place or reshape individual numbered ground zones.

1. **Find the right object**<br>In the DCS Mission Editor, open your copy and select the Trigger Zones tool. Find an existing MissionZone-1 or another numbered MissionZone. Confirm the exact name in the zone panel. Leave support, convoy and CPS objects alone.
2. **Move and size it**<br>Drag the center onto clear, usable land. Adjust the radius or the points of a supported polygon. Leave room for vehicles, structures and separation between groups. Avoid water, steep slopes and dense scenery. The center determines distance eligibility.
3. **Add or remove areas**<br>Copy an existing MissionZone with Ctrl+C and paste with Ctrl+V at the new location. Check the assigned name every time. Keep MissionZone-1 through the last number consecutive. Removing 65 from a set of 100 leaves a gap. Delete from the high end for a smaller set.
4. **Verify the copy**<br>Save As a new MIZ, open it in the configurator and run Ground Mission Zones → Check and Manage Zones → Verify Numbering. Check Distance Bands next. Test a mission in DCS to confirm terrain and placement.

![Verify the edited copy in Check and Manage Zones before changing distance limits.](../assets/guide/zones.jpg)

Verify the edited copy in Check and Manage Zones before changing distance limits.

[Back to contents](#contents)

<a id="task-16"></a>

## 16. Rebuild & Test Zones

A clean rebuild is often faster than relocating a hundred zones. Ground mission zones are shared by Easy, Hard, Helo, Infantry Assault and SEAD.

1. **Keep a Seed**<br>Make a backup. In Check and Manage Zones choose Delete All Except MissionZone-1. Undo restores the staged layout while the mission is open. Export the trimmed MIZ. Use the editor to relocate the remaining zone, then duplicate it and check each suffix.
2. **Repair a Gap**<br>If you only need a repair, use Add Missing Zones instead. For example, a new MissionZone-65 can be placed close to a numbered neighbor. It does not recover the old position. Export and inspect the repair in DCS.
3. **Test Overlapping Ranges**<br>Use Distance Bands and focus one type. Green squares show centers in range. Try Easy at 15–35 NM and Hard at 30–60 NM. A center at 32 NM qualifies for either. Active or completed zones can still be unavailable in flight.
4. **Explain an Unexpected Location**<br>Ignore Distance Band Limits applies to the selected family. Even with limits enabled, if no unused zone qualifies inside the band, TTI can fall back to an unused zone outside it. For a controlled test, try a copy with one suitable zone, no saved progress and one active task.

![Check the highlighted range and zone count after moving or rebuilding the layout.](../assets/guide/bands.jpg)

Check the highlighted range and zone count after moving or rebuilding the layout.

[Back to contents](#contents)

<a id="task-17"></a>

## 17. Move Reference Points

Missions are designed around the original Blue base. Moving the reference can change which zones qualify. Player slots, objectives and support tracks stay in place.

1. **Find Both Anchors**<br>In Mission Map Editor → Blue Bases, choose a field for mainBlueAirbase. Dynamic ATIS moves the relay with it. Moving mainBlueAirbase_helo moves its FARP separately.
2. **Set a Fixed Reference**<br>Choose MISSION SETTINGS → Ground Mission Reference Points. Select Fixed Wing - My Current Position or Helos - My Current Position. Request a new ground mission to check the bearing and range.
3. **Follow a Carrier**<br>Under Ground Mission Reference Points → Follow a Carrier, choose the fixed-wing or helo entry for your ship. Return to Follow a Carrier and choose Stop Following - Fixed Wing or Stop Following - Helos to stop updates. Set your current position again if you want a new fixed reference.
4. **Cross-Check**<br>For a permanent configuration set the carrier references and refresh interval in the configurator. The preview uses starting positions. Once the ship moves, the eligible set can change. Test with a fresh request, not an existing assignment.

![Check the fixed-wing and helicopter origins independently.](../assets/guide/bluebases.jpg)

Check the fixed-wing and helicopter origins independently.

[Back to contents](#contents)

<a id="task-18"></a>

## 18. Move Ground Convoys

Each convoy point is an independent start. TTI chooses the route when the convoy spawns. You can change the starting area without rebuilding a route in the DCS Mission Editor.

1. **Choose a start**<br>Open Mission Map Editor → Convoys. Select a point and choose Zoom to Point. Drag the marker to relocate it. To keep that start and add another one, choose Add Point.
2. **Follow the dotted line**<br>With DCS Roads on and the terrain installed locally, move the point toward a road. The dotted line shows the nearest candidate. The ring marks the 500 m search area.
3. **Snap and confirm**<br>Choose Snap to Road, then Apply Position for an existing point or Add Here for a new one. Export New MIZ. A settings preset alone will not move the point.
4. **Test the start**<br>Fly the exported copy and request a convoy hunt. DCS checks road access in the mission. Check nearby bridges and junctions if the column gets stuck.

![The dotted line points to a nearby road. TTI chooses the route at spawn time.](../assets/guide/convoy-start.jpg)

The dotted line points to a nearby road. TTI chooses the route at spawn time.

[Back to contents](#contents)

<a id="task-19"></a>

## 19. Move Ship Convoys

First identify the routing method in the MIZ you are editing. Some missions sample start and destination zones independently. Other revisions may instead spawn a named group with its editor route.

1. **Find the Start Zones**<br>For the zone-based version, use Trigger Zones to locate ShipConvoyInit1 through ShipConvoyInit5. Move their centers and keep the full spawn footprint in navigable water. These are separate from the static anti-ship mission.
2. **Move the Destinations**<br>Find ShipConvoyWpt1 through ShipConvoyWpt5. Drag the centers offshore. The suffixes do not form pairs. Init5 can be sent toward Wpt4 or any other available destination.
3. **Check Every Crossing**<br>Trace each start to every destination. Five starts and five destinations give 25 possible lines. Keep islands, shoals and land out of each corridor. If the active Ship_convoy_start instead uses named route groups, edit those groups’ waypoints and preserve their names.
4. **Verify Movement**<br>Choose MISSION SPAWNING → Anti-Ship Missions → Start Anti-Ship Convoy on a supported map. TTI assigns a route when the convoy spawns. Compare successive intel reports and confirm the ships move along the route in DCS before sharing your changes.

![Example crossing between independently selected ship start and destination zones.](../assets/guide/06image7.jpg)

Example crossing between independently selected ship start and destination zones.

[Back to contents](#contents)

<a id="task-20"></a>

## 20. Move CPS Air Spawns

CPS zones determine where air groups can appear. Waypoint zones influence the route after spawning. Move both sets if you want the whole encounter in a different part of the map.

1. **Move the fighter pool**<br>In Mission Map Editor → Enemy CAP, drag each CPS point and select Apply Position. Check CPS-1 through CPS-10 and the separate CPS zone. Use the DCS Mission Editor to change radii.
2. **Check the exceptions**<br>CPS_HELO is used for helicopter spawns and for the WWII fighter pool in this build. CPS_bomb1, CPS_bomb2 and CPS_bomb3 serve bomber and anti-ship air spawns. Review a2a_bombing_target_1 separately. Preserve underscores and hyphens.
3. **Move the patrol area**<br>Inspect a2a_wpt_init and a2a_wpt_1 through a2a_wpt_5. Reposition the route references as needed. The script can shuffle waypoints and vary the route. Do not count on numerical order. Check terrain clearance and starting altitude.
4. **Test multiple requests**<br>Start with automatic fighters off. Request an Easy flight and check the initial position, then the subsequent path. Repeat across several spawns. Test a bomber and a helicopter separately. A random air traffic flight is not a CPS test.

![Select a CPS point to see its distance from Main Blue.](../assets/guide/mission-map.jpg)

Select a CPS point to see its distance from Main Blue.

[Back to contents](#contents)

<a id="task-21"></a>

## 21. Move Support Tracks

In the Configurator, open Mission Map Editor → Support Aircraft. Choose Tankers or AWACS. Drag each endpoint and select Apply Position after each move.

1. **Move a boom track**<br>Select tanker_boom_fast_01_init and tanker_boom_fast_01_wpt. Move both centers into the desired area. The slower boom track uses tanker_boom_slow_01_init and tanker_boom_slow_01_wpt.
2. **Move basket and AWACS**<br>Use tanker_basket_01_init and tanker_basket_01_wpt for the basket tanker. Move awacs_01_init and awacs_01_wpt for AWACS. Keep the names intact and allow room for turns away from other tracks and terrain.
3. **Review speed and height**<br>Edit the corresponding tanker settings for true airspeed or an altitude override. This build uses the weather when the override is off. Moving a zone alone changes neither its radio nor its TACAN. Check the generated page after editing weather.
4. **Check the result**<br>Use Modern or Cold War with a compatible slot, or force the relevant tanker to start in a test copy. Request a picture or inspect the F10 map if visibility permits. Confirm both ends of the orbit before moving another pair.

![The paired points define support tracks. Move one pair at a time.](../assets/guide/tankers.jpg)

The paired points define support tracks. Move one pair at a time.

[Back to contents](#contents)

<a id="task-22"></a>

## 22. Air Defense Zones

Separate the two home-base positions, random SAM areas and mission-specific defenses. Each uses different settings and different map objects.

1. **Move the Friendly Groups**<br>In the DCS Mission Editor, select Trigger Zones. Move airbase_anti_air_spawn_1 and airbase_anti_air_spawn_2 onto suitable land at the new base. Leave room for the entire group. Moving mainBlueAirbase does not move either defensive position.
2. **Choose the Units**<br>In Air-to-Ground Missions → Home Airfield Defenses, enable the desired positions. Pick the mission era and assign a Blue template to each. Export and verify the placements in a test copy. A disabled position will stay empty.
3. **Move Random Sites**<br>This mission picks one of SAM1, SAM2 and SAM3 for a random site event. Move those trigger zones individually. Review the random SAM enable switch, amounts and respawn timer. Ground missions also have separate Easy and Hard SAM counts per family.
4. **Check Optional Systems**<br>When Skynet and its radio menu are enabled, open MISSION UTILITIES → SKYNET IADS [coalition]. Select the entry for your side. Use show IADS Status or show contacts, then hide the display. Splash Damage has a separate switch.

![Assign the two home airfield groups separately from the random SAM areas.](../assets/guide/defenses.jpg)

Assign the two home airfield groups separately from the random SAM areas.

[Back to contents](#contents)

<a id="task-23"></a>

## 23. Move Carrier Routes

In Mission Map Editor → Carriers, select an enabled carrier. Hannover supports carriers. Ramstein excludes them.

1. **Locate the carrier**<br>Choose Ship position and drag the start in the Configurator. Select Apply Position. The escorts and linked deck starts move with the ship.
2. **Reposition the formation**<br>Select and apply each waypoint separately. Keep the formation in deep water. Use the DCS Mission Editor if you prefer it or need to change tasks or beacon actions.
3. **Isolate scripted behavior**<br>First test the route in a copy with hold and wind-over-deck control off. Then restore the desired options and repeat. A 25 kt wind-over-deck target is relative airflow, not a fixed ship speed. Course, wind, speed limits and player proximity matter.
4. **Confirm the deck**<br>Join an appropriate carrier slot. Check spawn position, room to taxi, ship movement, AIRBOSS messages and beacon reception. Recheck any carrier-based ground mission reference after the ship has moved.

![Keep the carrier group, escorts and linked aircraft together when reviewing the route.](../assets/guide/ship-route.jpg)

Keep the carrier group, escorts and linked aircraft together when reviewing the route.

[Back to contents](#contents)

<a id="task-24"></a>

## 24. Export & Troubleshoot

Start in the Configurator and export a new MIZ. Use the DCS Mission Editor if you prefer it or need to add aircraft groups or edit unsupported objects.

1. **Choose the correct tool**<br>Use Mission Map Editor for bases, spawns and support routes. Use Player Aircraft → Move to Airbase for an existing land slot. Apply each move and review the distance bands.
2. **Save the right files**<br>For a self-contained copy turn off loading settings from Saved Games, validate and export a new MIZ. With external loading enabled, export the matching Lua set to the exact folder shown in the app. External files alone cannot move an editor object or refresh a kneeboard image.
3. **Test the exported copy**<br>Reopen the exported file and verify the era, slots, counts and card. Fly that same filename. Request one task, check intel and confirm completion. If a menu is absent, check aircraft eligibility, map, settings, startup messages and script status first.
4. **Report a problem**<br>Keep a clean comparison file. Note terrain, TTI version, configurator version, aircraft, precise menu path and whether you loaded external files. Include the first relevant script error from the active DCS profile’s Logs folder when asking for help.

![Confirm the mission name and version before testing or sharing the export.](../assets/guide/overview.jpg)

Confirm the mission name and version before testing or sharing the export.

[Back to contents](#contents)

Screenshots by deadlyfishes and TTI. Menu examples from earlier tutorials are included for orientation.
