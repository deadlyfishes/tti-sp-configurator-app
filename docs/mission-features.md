# TTI SP Mission – Features Guide

A cockpit and editor reference for Through The Inferno Single Player. The version you fly determines which features and menu labels you see.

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

1. **Enter the mission**<br>Extract the downloaded ZIP. Put the .miz in the Missions folder of your active DCS Saved Games profile. In DCS choose Mission → My Missions, open the file, select a playable slot and click Fly Mission. Unpause and let the scripts initialize.
2. **Open the radio menu**<br>Use your aircraft’s communications menu and choose F10 Other. Pressing the map key by itself opens the F10 map. Follow command names because the function keys can change. Use Next or Previous to turn pages.
3. **Check before requesting**<br>Open MISSION LOCATION INTEL MENU. If an Easy mission already has coordinates, fly that assignment. Otherwise open MISSION SPAWNING MENU → Air-to-Ground Missions → A2G Easy Mission → A2G Easy Mission - Random. Wait for the mission name.
4. **Return to the field**<br>Use MISSION LOCATION INTEL MENU → Home Airbase Directions. For help with missing entries, open Misc Mission Tools + Utils → Display TTI Script and Settings Status.

![The Other radio menu separates mission spawning, location intel and utilities.](../assets/guide/04image24.jpg)

The Other radio menu separates mission spawning, location intel and utilities.

[Back to contents](#contents)

<a id="task-2"></a>

## 2. Intel & Navigation

The spawning menu requests work. The location intel menu tells you where that work is. Get the assignment name first, especially when several mission families are active.

1. **Read the full report**<br>Under MISSION LOCATION INTEL MENU choose Ground Mission Intel and Coordinates Display (Detailed) → Intel for ALL Ground Missions or the relevant category. Pick a display duration. Use the reported coordinates, objective and mission name together.
2. **Get a short steer**<br>Choose Ground Mission to HDG/RNG Display (Simple) → Display HDG/RNG to A2G Easy, or your active type. Choose a timed report or START Continuous HDG/RNG Loop. Return to that same branch and select STOP when finished.
3. **Check the map**<br>Open the F10 map separately. Match the mission name to its marker. TTI map markers, drawn overlays and DCS map visibility are separate settings. The circle is a search area. A convoy marker can be its last known position.
4. **Refresh when needed**<br>Use Smoke Active Ground Mission Zones, Flare Ground Convoy Position or Flare Ship Convoy Position where available. Recheck the moving contact’s bearing. A marker alone does not confirm mission completion.

![Match the reported mission name to the marked area on the F10 map.](../assets/guide/04image21.jpg)

Match the reported mission name to the marked area on the F10 map.

[Back to contents](#contents)

<a id="task-3"></a>

## 3. Ground Objectives

In MISSION SPAWNING MENU → Air-to-Ground Missions, open one mission family and select its Random command. Each family has its own settings, units and availability.

1. **Pick a task**<br>Easy and Hard draw from separate ground pools. Helo and Infantry Assault use the helicopter distance reference. SEAD selects the air-defense task. Convoy Hunt uses a moving route instead of the numbered ground zones.
2. **Read the objective**<br>Check Detailed intel for the active type. When mission objectives are enabled, the settings can specify vehicles, structures or a random choice and an objective size. A cluster can contain several required objects.
3. **Check progress**<br>Use the mission messages to confirm the objective is complete. Remaining defenders and the named objective are different things. If another request is refused, look for an active mission or a pending acceptance prompt.
4. **Clear a test scenario**<br>The FORCE REMOVE Ground Missions Menu removes an active task of the chosen type. Use it deliberately when testing. It is separate from completing the objective or stopping future auto-starts.

![Ground task families in an earlier TTI menu. Current builds also offer Troops in Contact.](../assets/guide/04image14.jpg)

Ground task families in an earlier TTI menu. Current builds also offer Troops in Contact.

[Back to contents](#contents)

<a id="task-4"></a>

## 4. JTAC & Laser Codes

### Native DCS JTAC

In TTI SP v2.9.2a, enable **Native DCS JTAC** under **Air-to-Ground Missions → Mission Settings** in Modern or Cold War. In DCS, open **F10 → Other** and use **Request JTAC - 9-Line** for an active ground mission. Check the assigned callsign and frequency, tune the indicated 271–275 MHz UHF AM channel, then check in via the JTAC radio menu.

### Drone reports and laser codes

The JTAC/AFAC Drone Menu is under MISSION LOCATION INTEL MENU when the mission enables drones. Its controls are separate from the map marker commands for a Zeus drone.

1. **Request the target report**<br>Select JTAC/AFAC Drone Menu → Show JTAC/AFAC Target Reports. Choose a duration. Match each entry to the active mission and the reporting drone before using its information.
2. **Read the current code**<br>Choose Display JTAC/AFAC Laser Code(s). Check the code for the correct drone. If you change it, use the matching Change JTAC/AFAC-1 or -2 Laser Code submenu, then display the codes again.
3. **Distinguish the marks**<br>A smoke request for an active mission marks the area. Drone target smoke has its own setting. If a report is empty, check for an active supported task and allow time for the drone to acquire a target.
4. **Check SEAD separately**<br>Look for the JTAC drone switch and the separate SEAD drone option in the mission settings. Having JTAC available for Easy missions does not guarantee a SEAD report.

![A JTAC report groups mission, designation and target information.](../assets/guide/04image7.jpg)

A JTAC report groups mission, designation and target information.

[Back to contents](#contents)

<a id="task-5"></a>

## 5. Troops in Contact

Troops in Contact (TIC) can run on its own timer or by request. The menu switch and the automatic event switch are independent.

1. **Request an event**<br>Choose MISSION SPAWNING MENU → Air-to-Ground Missions → Force Start TROOPS IN CONTACT. Open MISSION LOCATION INTEL MENU → Troops In Contact - Location Intel for a timed report.
2. **Identify both groups**<br>In this build, orange smoke marks hostile infantry and blue smoke marks friendlies when their respective settings are on. Read the report before relying on smoke. Losing all friendly troops fails the event. Removing all hostile troops while friendlies survive ends it successfully.
3. **Choose where events occur**<br>In Air-to-Ground Missions → Troops in Contact, PLAYER uses a live Blue player. POINT uses the first Blue player spawn location. ZONE samples land inside named trigger zones such as TroopsInContactZone-1. Choose only ZONE to constrain the test to those areas.
4. **If nothing starts**<br>Check the active event limit, Blue player presence, suitable land and allowed references. For automatic calls, also check the time window and whether events can run without ground mission auto-starts.

![Air-to-Ground Missions contains the event and ground mission controls.](../assets/guide/ground.jpg)

Air-to-Ground Missions contains the event and ground mission controls.

[Back to contents](#contents)

<a id="task-6"></a>

## 6. Air Missions & Backup

Use MISSION SPAWNING MENU → Air-to-Air Missions for an enemy flight. Use Friendly Air CAP/CAS Reinforcements for help. Random Air Traffic has its own controls.

1. **Request one flight**<br>Pick A2A Easy, Normal, Hard, Enemy Elite Sqn, Intercept Bomber, Helo or Random. Read the response before pressing again. Mission era and roster settings determine the available aircraft.
2. **Manage repeated flights**<br>Set A2A Auto-Spawn On or Off controls the fighter cycle. Turning it off leaves groups already flying in the mission. Bomber and helicopter auto-spawns have their own switches.
3. **Call friendly support**<br>Open Friendly Air CAP/CAS Reinforcements. For air cover select Request CAP Backup-Airfield, then MY CURRENT POSITION or NORMAL CAP ROUTE. Eligible carriers can offer additional launch points. For ground support use Request CAS Backup-Airfield.
4. **Check what launched**<br>Read the launch message and use Friendly Picture if EWR is running. A request to your current position uses the location at the time of the request. Allow time for the flight to arrive.

![The air mission list distinguishes individual requests from auto-spawn controls.](../assets/guide/04image13.jpg)

The air mission list distinguishes individual requests from auto-spawn controls.

[Back to contents](#contents)

<a id="task-7"></a>

## 7. EWR & AWACS

EWR gives text reports. AI AWACS is a radio aircraft. A quiet radio and missing automatic text reports have different causes.

1. **Ask for one picture**<br>Under F10 Other → AWACS (EWR) Reports & Settings, choose Contact Report. Use Friendly Picture to identify the friendly picture separately. Read the report header for reference, units and column order.
2. **Tune recurring reports**<br>Open Preferences and select the contact report setting. Adjust frequency, distance cutoff, units and line count where offered. A short cutoff or a small display count may hide contacts. Enable header help if the columns are unfamiliar.
3. **Check the mission controls**<br>The EWR script switch, ongoing report preference and attention sound are distinct. Turning the tone off leaves the text system available. Some older missions override settings. Use Validate Mission to check for warnings.
4. **Use the radio aircraft**<br>For a supported era, read the AWACS entry on the generated kneeboard and tune the indicated radio. Open the DCS communications menu for that aircraft. The example MIZ uses Overlord 1-1, while older reference cards say Focus.

![An EWR report with the display header enabled.](../assets/guide/04image11.jpg)

An EWR report with the display header enabled.

[Back to contents](#contents)

<a id="task-8"></a>

## 8. Auto-Start & Progress

Decide whether the mission should generate work continuously, wait for acceptance or draw a single random task. Use the configurator for the next launch and the radio menu for the session in progress.

1. **Inspect current state**<br>Open MISSION SPAWNING MENU → Display current Air/Ground Mission Auto-Spawn Settings. If available, open Air/Ground Mission Auto-Spawn Settings → A2A or A2G Missions Auto-Spawn Settings. Choose the category and Set TRUE or Set FALSE.
2. **Accept the next task**<br>If the mission requires acceptance, open MISSION ACCEPT LIST MENU and select the offered task. A separate option can require acceptance of the first automatic mission. Single random mode can hide the normal ground family menus.
3. **Check automatic starts**<br>In Air-to-Ground Missions, open Automatic Starts to choose which tasks start on their own. The configurator hides Mission Sequence mode and its limits. Older presets skip those settings.
4. **Keep or reset progress**<br>Completed-zone persistence can exclude a zone on a later launch. Preserve your existing save before testing a rebuilt layout. For a clean test, turn persistence off in a separate mission copy and restart it.

![Check the current automatic settings before requesting another mission.](../assets/guide/04image2.jpg)

Check the current automatic settings before requesting another mission.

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

1. **Get field information**<br>Open Misc Mission Tools + Utils → ATIS Menu → Display ATIS Information. Use START ATIS for the named field if needed. Tune its broadcast frequency. Tower, ATIS and carrier marshal are different services.
2. **Check the ship**<br>In Carrier Settings check the carrier enable switch and whether it waits for a player slot. Modern and Cold War use the CVN, LHA and Kuznetsov paths in this build. WWII uses Essex. Inland theatres may suppress carrier operations.
3. **Read the recovery plan**<br>Use AIRBOSS messages for the active case. In this build, visibility above 5 NM with a cloud base above 3,000 m selects Case I. With the same visibility and a base above 1,000 through 3,000 m it selects Case II. Otherwise it selects III. A forced case overrides this.
4. **Manage the deck**<br>If present, use Misc Mission Tools + Utils → Super Carrier Deck Layout Menu. Choose a layout and check occupied spots. Remove Statics Blocking AI clears obstructions. Remove ALL Statics clears the layout. The recovery tanker has its own switch.

![A Supercarrier layout changes parked aircraft and available deck space.](../assets/guide/04image10.jpg)

A Supercarrier layout changes parked aircraft and available deck space.

[Back to contents](#contents)

<a id="task-11"></a>

## 11. Traffic & Utilities

Ambient flights, mission fighters and friendly reinforcements can all be flying at once. Change one source at a time when troubleshooting traffic or performance.

1. **Request ambient traffic**<br>Open Misc Mission Tools + Utils → Random Air Traffic In-Game Menu. Choose BLUE or RED Air Traffic Spawns, then a civilian, military or fighter airbase option. Blue carrier choices depend on the ship and mission. Each traffic type initializes only once per session. If already started, it will report that instead of adding a duplicate.
2. **Change future traffic**<br>In Random Air Traffic choose the coalition and era, then adjust its roster and quantities. Test with the same aircraft, time and starting location. Reduce simultaneous automatic missions if the field is still crowded.
3. **Inspect optional tools**<br>If Mission Enhancer Menu is present, its requests include drone, reconnaissance and support packages. Follow the prompts for the selected tool. Its DISMISS branch manages those requests separately from the TTI reinforcement menu.
4. **Diagnose a missing feature**<br>Use Display TTI Script and Settings Status under Misc Mission Tools + Utils. DEBUG MENU appears only when allowed. Reset AWACS and Reset Tankers restart support. Remove/Stop Blue RAT + Backup CAP/CAS Planes affects reinforcements too. Use a test copy and restart it to restore traffic.

![Random Air Traffic has separate Blue and Red branches.](../assets/guide/04image29.jpg)

Random Air Traffic has separate Blue and Red branches.

[Back to contents](#contents)

<a id="task-12"></a>

## 12. Zeus Map Commands

A Zeus command is text inside a new F10 map marker. TTI reads it when the marker is removed. Use a private test copy while learning.

1. **Check the command list**<br>Open Misc Mission Tools + Utils → Display Map Marker Help Command List Text. In Zeus Commands Workshop select a supported command and click the row to copy it. Check any reason shown for a disabled command.
2. **Try a signal**<br>Place a new mark on the F10 map over open ground. Enter -smoke red as the entire text, finish editing and then delete that mark. Look for the smoke at that point. A mark left on the map has not triggered the command.
3. **Request a mission**<br>If marker starts are enabled, try -start a2g_easy. TTI selects the mission area. Moving this marker does not select a particular MissionZone. A supported -create command instead uses the marker position and an exact registered group or template name.
4. **If nothing happens**<br>Check F10 Map User Marks in Standard Mission Options, the Zeus master and coalition permissions, the exact spelling and whether the mission is already active. For help use -show commands.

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

1. **Request a rescue**<br>Use MISSION SPAWNING MENU → CSAR Missions → Start CSAR Mission, then follow the survivor details in the CSAR menu and messages. A compatible helicopter may be needed to initialize the script. Enemies can spawn around a downed pilot.
2. **Complete the pickup**<br>Use the reported location and smoke. Land close to the survivor and wait for the onboard confirmation. This sample allows the pilot to run toward you and uses a 30 m loading distance. Return to an eligible friendly base or FARP and wait for the rescue message.
3. **Take a freight job**<br>In this build, the C-130J-30 and CH-47F can use F10 Other → Transport Cargo Missions → Accept Mission. Park with room behind you. Read the destination and load list, then load all spawned items with the aircraft cargo system. Status repeats the assignment.
4. **Confirm delivery**<br>Unload near your aircraft at the named destination and remain there for the automatic check. The example searches within 120 m of the aircraft. Check for missing pieces before leaving. Abort Mission cancels the active assignment.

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

1. **Keep a seed**<br>Make a backup. In Check and Manage Zones choose Delete All Except MissionZone-1. Undo restores the staged layout while the mission is open. Export the trimmed MIZ. Use the editor to relocate the remaining zone, then duplicate it and check each suffix.
2. **Repair a gap**<br>If you only need a repair, use Add Missing Zones instead. For example, a new MissionZone-65 can be placed close to a numbered neighbor. It does not recover the old position. Export and inspect the repair in DCS.
3. **Test overlapping ranges**<br>Use Distance Bands and focus one type. Green squares show centers in range. Try Easy at 15–35 NM and Hard at 30–60 NM. A center at 32 NM qualifies for either. Active or completed zones can still be unavailable in flight.
4. **Explain an unexpected location**<br>Ignore Distance Band Limits applies to the selected family. Even with limits on, TEST v5 can fall back to any unused zone if the band is empty. For a controlled test, use a copy containing a single suitable zone, no saved progress and only one active task.

![Check the highlighted range and zone count after moving or rebuilding the layout.](../assets/guide/bands.jpg)

Check the highlighted range and zone count after moving or rebuilding the layout.

[Back to contents](#contents)

<a id="task-17"></a>

## 17. Move Reference Points

Missions are designed around the original Blue base. Moving the reference can change which zones qualify. Player slots, objectives and support tracks stay in place.

1. **Find both anchors**<br>In Mission Map Editor → Blue Bases, choose a field for mainBlueAirbase. Dynamic ATIS moves the relay with it. Moving mainBlueAirbase_helo moves its FARP separately.
2. **Try it without editing**<br>In flight use MISSION SPAWNING MENU → Ground Mission Spawn Reference Point Settings. Choose the regular or HELOS MY CURRENT POS. command. Request a new ground task and compare its bearing and range.
3. **Follow a carrier**<br>In the same branch choose TO MOVING CARRIER POS. and an available ship for the desired reference. The STOP update commands stop following the ship. Use MY CURRENT POS. again to establish a particular fixed reference.
4. **Cross-check**<br>For a permanent configuration set the carrier references and refresh interval in the configurator. The preview uses starting positions. Once the ship moves, the eligible set can change. Test with a fresh request, not an existing assignment.

![Check the fixed-wing and helicopter origins independently.](../assets/guide/bluebases.jpg)

Check the fixed-wing and helicopter origins independently.

[Back to contents](#contents)

<a id="task-18"></a>

## 18. Move Ground Convoys

Open Mission Map Editor → Convoys to move or add a start. DCS Roads is on by default. Drag the point within 500 m of a road. The dotted line follows the nearest candidate. Choose **Snap to Road** to place the start on that road. Choose Apply Position for an existing start or Add Here for a new one. Export a new MIZ. TTI chooses the route at runtime. The steps below apply only to older missions with fixed Convoy1 through Convoy10 groups.

1. **Select the group**<br>Open the mission copy in DCS Mission Editor. Find Convoy1 in the group list and select the vehicle group. Confirm its group name. A waypoint named convoy1 or a unit called Convoy1_temp-1-1 is not the group identifier.
2. **Relocate the start**<br>Move the group’s start to the new road and inspect the remaining route. Reposition each waypoint that still points to the old area. Keep the group name, activation state and existing actions. Place the first segment where the entire column can form.
3. **Edit the path**<br>In the waypoint panel choose Edit to move a point, Add to extend the route or Del to remove an unnecessary point. Use On road where the road network should determine the path. Inspect bridges, junctions and any off-road sections. Check speed at each leg.
4. **Test the route**<br>Save a new copy and request Air-to-Ground Missions → A2G Convoy Hunt Mission → Random. Refresh intel or use Flare Ground Convoy Position. A random request may pick any route. For a regional overhaul, relocate all ten groups and leave their names intact.

![Waypoint type and speed belong to the route. Keep the Convoy group name intact.](../assets/guide/06image18.jpg)

Waypoint type and speed belong to the route. Keep the Convoy group name intact.

[Back to contents](#contents)

<a id="task-19"></a>

## 19. Move Ship Convoys

First identify the routing method in the MIZ you are editing. Some missions sample start and destination zones independently. Other revisions may instead spawn a named group with its editor route.

1. **Find the start zones**<br>For the zone-based version, use Trigger Zones to locate ShipConvoyInit1 through ShipConvoyInit5. Move their centers and keep the full spawn footprint in navigable water. These are separate from the static anti-ship mission.
2. **Move the destinations**<br>Find ShipConvoyWpt1 through ShipConvoyWpt5. Drag the centers offshore. The suffixes do not form pairs. Init5 can be sent toward Wpt4 or any other available destination.
3. **Check every crossing**<br>Trace each start to every destination. Five starts and five destinations give 25 possible lines. Keep islands, shoals and land out of each corridor. If the active Ship_convoy_start instead uses named route groups, edit those groups’ waypoints and preserve their names.
4. **Verify movement**<br>Use MISSION SPAWNING MENU → Anti-Ship Missions → Anti-Ship Convoy Mission on a supported map. Compare successive intel reports. This test script creates a route task, so verify movement in DCS before distributing changes. A valid spawn alone does not prove the route ran.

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

1. **Move the friendly groups**<br>In the DCS Mission Editor, select Trigger Zones. Move airbase_anti_air_spawn_1 and airbase_anti_air_spawn_2 onto suitable land at the new base. Leave room for the entire group. Moving mainBlueAirbase does not move either defensive position.
2. **Choose the units**<br>In Air-to-Ground Missions → Home Airfield Defenses, enable the desired positions. Pick the mission era and assign a Blue template to each. Export and verify the placements in a test copy. A disabled position will stay empty.
3. **Move random sites**<br>This mission picks one of SAM1, SAM2 and SAM3 for a random site event. Move those trigger zones individually. Review the random SAM enable switch, amounts and respawn timer. Ground missions also have separate Easy and Hard SAM counts per family.
4. **Check optional systems**<br>When Skynet IADS and its radio menu are enabled, open Misc Mission Tools + Utils → SKYNET IADS for the relevant coalition. Toggle show IADS Status or show contacts, then hide the display. Splash Damage is a separate mission effect with its own enable switch.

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
