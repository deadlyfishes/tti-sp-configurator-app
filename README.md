![TTI SP - Mission Configurator • Dynamic Mission Editor App](https://cdn.jsdelivr.net/gh/deadlyfishes/tti-sp-configurator-app@1159ee05fd3a787ad2d9e173dd949074e5d267cb/hero.jpg)

# TTI SP - Mission Configurator

Take control of your DCS World experience with the Through The Inferno Single Player Mission Configurator. Customize aircraft, AI loadouts, liveries, enemy forces, dynamic missions, real-world weather, carrier operations and more. Free, community-driven and built for pilots of all skill levels. No Lua editing required.

**[Download the Windows launcher](https://github.com/deadlyfishes/tti-sp-configurator-app/releases/latest/download/TTI-Mission-Configurator-Launcher.exe)** · **[Portable ZIP](https://github.com/deadlyfishes/tti-sp-configurator-app/releases/latest)** · **[Download TTI missions](https://throughtheinferno.com/single-player-missions/)**

**[What’s new in v0.22a for TTI SP v2.9.2a](docs/releases/v0.22a/)** · [90-second tour](docs/releases/v0.22a/TTI-SP-Configurator-v0.22a-90s.mp4)

[Quick Start PDF](Documentation/Quick%20Start%20Guide.pdf) · [Mission guide](docs/mission-features.md) · [Discord](https://discord.gg/throughtheinferno)

## Set Up Your Flight Without Opening the DCS Mission Editor

For everyday edits, you can go straight from a TTI mission to a playable copy in the Configurator. Try setting up an F-16 flight with no labels, an allies-only F10 map and the helmet-mounted display disabled.

| Standard Mission Options | Player Aircraft → Aircraft Options → Module Options |
| --- | --- |
| ![Enforce Allies only on the F10 map and No labels](https://cdn.jsdelivr.net/gh/deadlyfishes/tti-sp-configurator-app@1159ee05fd3a787ad2d9e173dd949074e5d267cb/mission-rules.jpg) | ![F-16C Module options showing Allow JHMCS changed from On to Off](https://cdn.jsdelivr.net/gh/deadlyfishes/tti-sp-configurator-app@1159ee05fd3a787ad2d9e173dd949074e5d267cb/f16-options.jpg) |
| Check **Enforce** beside **F10 view options** and choose **Allies only**. Set **Labels** to **No labels** and check **Enforce** there too. Leave the rest unchecked to keep your pilot preferences. | Select your F-16C slot and change **Allow JHMCS** from **On** to **Off**. Choose **Apply to aircraft**. The change applies only to that slot. Available properties depend on the aircraft and mission. |

In **Aircraft options**, you can also adjust fuel, weapons, radio presets and countermeasures. Choose **Export new MIZ** to save the mission and aircraft edits together, then open the copy in DCS.

If DCS ignores the mission rules, check whether **No force from mission, use mine** is selected in DCS. You can still use the DCS Mission Editor for structural changes such as adding new player slots or rebuilding convoy routes.

## Plan Your Flight

Only have time for a short flight? Pick a helicopter slot, set a hot start and limit ground missions to nearby objectives. For a longer strike, choose a carrier slot, set the time to dawn and check where your tanker will be on the way home.

| Choose Your Aircraft | Build the Mission |
| --- | --- |
| [![Player aircraft and starting locations](https://cdn.jsdelivr.net/gh/deadlyfishes/tti-sp-configurator-app@d7d553fc6a61c6762e6388859b7c376fc3eaa84d/players.jpg)](assets/guide/players.jpg) | [![Ground objectives and distance bands](https://cdn.jsdelivr.net/gh/deadlyfishes/tti-sp-configurator-app@d7d553fc6a61c6762e6388859b7c376fc3eaa84d/bands.jpg)](assets/guide/bands.jpg) |
| Choose playable slots, airfields and cold or hot starts. Set radios, countermeasures and liveries. Save an aircraft profile for the same type in another mission. | Choose air and ground tasks, adjust enemy forces and set how far you want to fly. Preview which objectives fall within each distance band. |
| **Equip AI Flights** | **Set the Weather and Time** |
| [![AI weapons by station](https://cdn.jsdelivr.net/gh/deadlyfishes/tti-sp-configurator-app@d7d553fc6a61c6762e6388859b7c376fc3eaa84d/loadouts.jpg)](assets/guide/loadouts.jpg) | [![Cloud presets and wind settings](https://cdn.jsdelivr.net/gh/deadlyfishes/tti-sp-configurator-app@d7d553fc6a61c6762e6388859b7c376fc3eaa84d/weather.jpg)](assets/guide/weather.jpg) |
| Choose stores for individual pylons on Blue and Red AI aircraft. Adjust friendly support, enemy patrols and airfield defenses. | Fetch live airport weather, paste a METAR or choose a cloud preset. Set wind limits and pick your departure time. |
| **Plan Support and Carrier Routes** | **Take Your Briefing Into the Cockpit** |
| [![Tanker tracks, ground zones and enemy spawns](https://cdn.jsdelivr.net/gh/deadlyfishes/tti-sp-configurator-app@d7d553fc6a61c6762e6388859b7c376fc3eaa84d/tankers.jpg)](assets/guide/tankers.jpg) | [![Kneeboard radio and navigation cards](https://cdn.jsdelivr.net/gh/deadlyfishes/tti-sp-configurator-app@d7d553fc6a61c6762e6388859b7c376fc3eaa84d/kneeboard.jpg)](assets/guide/kneeboard.jpg) |
| Move tanker and AWACS tracks, enemy spawns, bomber targets and supported carrier routes. Check distances against Main Blue and move Blue bullseye on the map. | Build kneeboard cards with radio frequencies, TACAN, weather and navigation references for the mission you export. |

## Fly Your First Mission

1. **Install on Windows.** Run the [launcher](https://github.com/deadlyfishes/tti-sp-configurator-app/releases/latest/download/TTI-Mission-Configurator-Launcher.exe), choose **Install**, then **Launch**. For a portable copy, [extract the ZIP](docs/configurator.md#portable-zip) and run the app directly. You only need one download.
2. **Open a mission.** [Download a TTI Single Player mission](https://throughtheinferno.com/single-player-missions/) for a DCS terrain you own. Extract the outer ZIP if needed. Keep the `.miz` intact and open it with **Ctrl+O**.
3. **Set up your sortie.** Choose an era and at least one playable aircraft. Adjust the mission, review your changes and run **Validate mission**.
4. **Export and fly.** Choose **Export new MIZ** and save a copy in the Missions folder of your DCS Saved Games profile. In DCS World, select **Mission → My Missions** and open the new file. Your original mission stays intact.

For your first flight, try the mission as designed. If you want a starting point for edits, the optional [Quickstart Config Wizard](docs/configurator.md#quickstart-config-wizard) lets you preview a batch of edits to the regular settings. It’s off by default.

[Installation Help and Windows SmartScreen](docs/configurator.md#install-and-run) · [Moving Aircraft and Bases](docs/configurator.md#moving-aircraft-bases-and-mission-objects) · [All Workspaces](docs/configurator.md#workspace-guide)

## Guides

| If You Want to… | Start Here |
| --- | --- |
| Get from download to takeoff | [Quick Start PDF](Documentation/Quick%20Start%20Guide.pdf) |
| Set up aircraft, weather, logistics, rescue missions and exports | [Configurator reference](docs/configurator.md) · [Setup and Configuration PDF](Documentation/Setup%20and%20Configuration%20Guide.pdf) |
| Use the F10 menu, request support and complete objectives | [Illustrated mission guide](docs/mission-features.md) · [Mission Features PDF](Documentation/TTI-SP-Mission-Features-Guide.pdf) |

The app also includes searchable offline help and all three PDFs under **Documentation**.

## See the Mission Map in Action

| Move Blue Bullseye | Adjust a Tanker Track |
| --- | --- |
| [![Drag Blue bullseye and check the coordinates](https://cdn.jsdelivr.net/gh/deadlyfishes/tti-sp-configurator-app@d7d553fc6a61c6762e6388859b7c376fc3eaa84d/blue-bullseye.gif)](docs/demos/blue-bullseye.gif) | [![Move a tanker waypoint with the route connected](https://cdn.jsdelivr.net/gh/deadlyfishes/tti-sp-configurator-app@d7d553fc6a61c6762e6388859b7c376fc3eaa84d/tanker-track.gif)](docs/demos/tanker-track.gif) |
| Drag the target and check its bearing and distance before applying the new position. | Follow the orbit as you drag a waypoint. Check coverage against ground objectives, enemy spawns and Main Blue. |

## Community and Support

![Through The Inferno since 2016, with an AH-64D Apache at sunset](https://cdn.jsdelivr.net/gh/deadlyfishes/tti-sp-configurator-app@d7d553fc6a61c6762e6388859b7c376fc3eaa84d/community.jpg)

I started Through The Inferno in 2016 as a single-player mission and later expanded it to multiplayer servers. I built this configurator for the single-player missions so you can tailor each flight to the time you have and the aircraft you enjoy flying.

The missions, servers and community resources have been free since day one. I develop the configurator solo. Testing, feedback and optional donations all help keep it going.

**[Download TTI missions](https://throughtheinferno.com/single-player-missions/)** · **[Join Discord](https://discord.gg/throughtheinferno)** · [TTI website](https://throughtheinferno.com/) · [Ko-fi (one-time)](https://ko-fi.com/throughtheinferno) · [Patreon (monthly)](https://www.patreon.com/throughtheinferno)

For help on Discord, please include your configurator version, mission revision, steps to reproduce the problem and the exact warning.

**deadlyfishes**

[Build from source and check mission compatibility](docs/development.md)
