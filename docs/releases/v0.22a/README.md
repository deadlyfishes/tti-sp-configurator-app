# TTI Mission Configurator v0.22a

**Compatible with TTI Single Player v2.9.2a**

[90-second tour (MP4)](TTI-SP-Configurator-v0.22a-90s.mp4) · [Animated tour (GIF)](TTI-SP-Configurator-v0.22a-90s.gif) · [Video captions (SRT)](TTI-SP-Configurator-v0.22a-90s.srt)

Hey everyone!

One of my favorite parts of this update is watching that little dotted line follow the road as you drag a convoy start around. You can also bring your favorite mod aircraft into TTI without waiting for me to add it to every map. In the video, I add the Community A-4E-C Skyhawk to the Red spawn pool.

## Move convoy starts on DCS roads

Open **Mission Map Editor → Convoys**. Pick a start and choose **Zoom to Point**, or use **Add Point** to create one. Drag the marker and watch the dotted line point to the nearest road within 500 m. Choose **Snap to Road**, then **Apply Position** or **Add Here**.

![Dragging a new convoy start, following the dotted line and snapping it to the nearest road](convoy.gif)

**DCS Roads** starts on when the terrain is installed locally. You can show roads at every zoom level or limit them to 5 NM and closer. TTI chooses the route when the convoy spawns. **Reset Points** restores the original convoy starts and keeps your other map edits.

## Fly a mod or add it to either side

Choose **Player Aircraft → Add Mod Aircraft** or use the **File** menu. Drop in a supported mod ZIP or aircraft folder. Already have the aircraft set up in another mission? Use **Import Reference MIZ** to pick separate examples for the player, Blue AI and Red AI.

![Importing the Skyhawk from a ZIP and selecting aircraft templates from a reference mission](mod-aircraft.gif)

- A new player slot starts airborne near the Blue airbase or helicopter base. Check **Blue pools** or **Red pools** to make the aircraft available, then add it to the roster you want.
- Install the mod in DCS before flying. The optional **Install to Saved Games** action copies a trusted package and leaves existing folders alone. AI use depends on the mod.
- You can also import a UnitPayloads file, enter the exact DCS type or place a slot manually in the DCS Mission Editor. The original TTI download stays intact.

![Adding the Community A-4E-C to the Red A2A Normal roster and reviewing the changes](skyhawk-red.gif)

**Save Settings Preset** lets you reuse your mod aircraft in another compatible TTI mission. The export screen lists the mods you’ll need installed before you fly.

## Pick your aircraft and carrier

**Match Mission Era** starts off. Turn it on to narrow the player list without changing any checkmarks. The exported DCS briefing title now shows the era, such as **[MODERN]**.

Fighters appear first, with clearer aircraft names, updated photos and helicopter silhouettes. Special options that used to show numbers now offer named choices where supported, including **Pilot Gender** for the A-10C II.

![A-10C II pilot selection in Aircraft Options](pilot.png)

The original US carrier stays selected by default. On supported missions, uncheck **I own DCS Supercarrier** to choose **CVN-74 John C. Stennis** or **CV-59 Forrestal**. The ship keeps its route and linked aircraft. If you disable a carrier, its deck slots turn off too. Your land starts stay available. If you turn off a deck slot first, you can choose whether the ship should still spawn.

Enable **Follow mission era** to use Forrestal in Cold War and restore your previous ship in Modern. A manual pick turns Follow off. The updated v2.9.2a missions use F-14A for Cold War US carrier fighters and CAP backup, with A-6E, S-3B and E-2D traffic still available.

![Switching from George Washington to the free Forrestal in Carrier Settings](carrier.gif)

Set a separate **wind over deck** target for the CVN, LHA, Kuznetsov and Essex where available. You can also send carrier movement messages to everyone, limit them to pilots flying aircraft assigned to that deck, or turn them off.

## Take a startup guide with you

I’ve put together **52 aircraft startup guides** using the official DCS and developer manuals. Each guide fits on one to three pages and links to its sources. Open **Kneeboard Workshop**, check **Add Optional Quick Aircraft Start Guide** and select your aircraft.

![Previewing kneeboard styles and the F/A-18C cold start checklist](kneeboard.gif)

## A few more changes since v0.21a

- **Mission Map Editor** now has its own workspace. You’ll find AI loadouts and liveries together under **AI Unit Loadouts & Liveries**.
- **Troops in Contact** has an urban search setting. At 100%, TTI always looks near buildings first. It can still use clear ground if it can’t find a suitable spot.
- **Native DCS JTAC** supports radio 9-lines in Modern and Cold War. In v2.9.2a, check F10 for your assigned callsign and frequency on 271–275 MHz UHF AM.
- The **kneeboard** keeps the navigation coordinates and drops the extra DCS X/Y numbers. You can still see them in the map editor.
- **Export New MIZ** warns you if ground convoy missions are enabled and you’ve removed every usable start. It also shows how many startup guide pages you’re adding.
- **App Settings** lets you control the two startup update checks separately. Hover over a green check beside a version to see which one is up to date.
- The window has new menus, clearer tabs and six more DCS screenshots from my collection.

## Moving your settings over

Start with a fresh [TTI SP v2.9.2a mission](https://throughtheinferno.com/single-player-missions/). Load your preset and review the changes. Presets can remember Follow and your Modern hull. Reapply manual ship choices and map positions, then use **Export New MIZ** to save a separate copy. Saved Games Lua alone cannot change a ship. A preset cannot update the scripts inside an old mission.

[Quick Start](../../../Documentation/Quick%20Start%20Guide.pdf) · [Setup and Configuration](../../../Documentation/Setup%20and%20Configuration%20Guide.pdf) · [Mission Features](../../../Documentation/TTI-SP-Mission-Features-Guide.pdf)

If you try another mod, let me know what you flew and how it went in **#tti-sp-mission-development**. Thanks all!
