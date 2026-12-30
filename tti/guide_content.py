"""Offline guide. Page numbers follow WorkspaceNavigation's logical IDs."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Topic:
    title: str
    intro: str
    steps: tuple = ()
    page: int | None = None
    shot: str = ''
    section: str = ''
    report: str = ''
    developer: bool = False
    links: tuple = ()
    step_shots: tuple = ()
    action: tuple = ()


START = 'Start here'
FLY = 'Workspaces'
SAVE = 'Export & Persistence'
CREDITS = 'Credits'
DEV = 'Developer Tools'


def chapters(model):
    yield START, Topic('TTI Overview',
        'Through The Inferno (TTI) puts you in a living air campaign in DCS World. Pick an aircraft and a task. While you fly, other flights patrol, traffic crosses the map and ground operations unfold around you.',
        (('From Single Player to Multiplayer',
          'deadlyfishes started TTI in 2016 with the single-player mission, then expanded it into a multiplayer server. He has supported both ever since. The goal has always been dynamic air operations for every DCS aircraft and pilots of every experience level.'),
         ('Build the Sortie You Want',
          'In TTI Single Player you choose how busy the world feels. Start with a short helicopter flight near base, set up a fighter patrol or fly a longer strike from a carrier. Tune the opposition, support flights, weather and distances to suit your time and experience.'),
         ('Your First Flight',
          'Try the mission defaults first. When you want to customize a sortie, open a TTI mission, choose a player aircraft and export a new MIZ. You can come back to the same original to build a completely different flight.')))
    yield START, Topic('Install & Launch on Windows',
        'If you received the launcher with a TTI mission, run it directly. You only need internet access for the initial download, updates and online features. No Python installation is required.',
        (('1   Choose Where to Install', 'Run TTI-Mission-Configurator-Launcher.exe. Program Files needs Windows administrator approval. Choose Just for me for a personal install with easier updates, or Choose folder to select a parent folder. Selecting Desktop creates a dedicated app folder.'),
         ('2   Install and Launch', 'Pick the desktop and Start menu shortcuts you want. Select Install, then Launch. Next time use a shortcut or reopen the launcher. It remembers the installation and can launch it offline.'),
         ('Prefer the Portable ZIP?', 'Open the latest GitHub release and download the asset ending in -Portable.zip. Use Extract All into a new writable folder. Keep Documentation and tti_configurator_data beside TTI-Mission-Configurator.exe and run that EXE. The Source code archives are for developers.'),
         ('Repair an Installation', 'Close the configurator, reopen the launcher and select Reinstall. Check the destination before confirming. Setup moves the old program files to a dated TTI Backup folder and carries over local icons and custom data.')),
        links=(('Get the launcher', 'https://github.com/deadlyfishes/tti-sp-configurator-app/releases/latest/download/TTI-Mission-Configurator-Launcher.exe'),
               ('Windows ZIP on GitHub', 'https://github.com/deadlyfishes/tti-sp-configurator-app/releases/latest')))
    yield START, Topic('Download & Fly in DCS',
        'You can fly a TTI Single Player mission as downloaded or customize a copy first. Both launch from Mission → My Missions in DCS World.',
        (('1   Download a Mission for Your Map',
          'On the TTI website, find a terrain you have installed and select Download. For example, choose Caucasus for Georgian Coast. On the DCS User Files page, select Download and sign in if prompted.'),
         ('2   Put the .miz in My Missions',
          'If you received a .zip, use Extract All and find the .miz inside. If you received a .miz directly, it’s ready. Keep the .miz intact.\n\n'
          'Paste this folder path into the File Explorer address bar and press Enter.\n'
          r'%USERPROFILE%\Saved Games\DCS\Missions'
          '\n\nCopy the .miz here. If you use another DCS profile, such as DCS.openbeta, use its Missions folder instead.'),
         ('3   Optional • Customize a Copy',
          'Choose Open Mission in the sidebar or press Ctrl+O. Select your .miz. Check compatibility and keep a slot you can fly in Player Aircraft. For a self-contained copy, leave Use External Lua Settings in DCS off. Choose Export New MIZ and save a new name such as TTI-Dawn.miz in the same Missions folder. Skip File → Export Lua to Saved Games unless you want external Lua settings.'),
         ('4   Open Mission in DCS World',
          'Start DCS and choose Mission on the main menu. You can skip the Mission Editor for a normal flight.'),
         ('5   Choose Your File',
          'Select My Missions at the top of the left column. Select the original mission or your exported copy in the middle column, check the map, then click OK.'),
         ('6   Pick an Aircraft and Fly',
          'When DCS asks you to choose a role, select a pilot slot for an aircraft you have installed and confirm. Read the briefing and select Fly or Start when prompted.'),
         ('Can’t Find the Mission?',
          'Check that the .miz is outside the download ZIP and in the Missions folder for your active profile. If you saved it elsewhere, open Mission Editor → File → Open, browse to the .miz, then choose Flight → Fly Mission. You can fly without saving changes.')),
        step_shots=((4, 'dcs-menu', 'DCS main menu • Mission'),
                    (5, 'dcs-missions', 'My Missions • Las Vegas example from an earlier TTI release'),
                    (7, 'dcs-editor', 'Mission Editor • Flight menu')),
        action=('TTI SP Missions', 'https://throughtheinferno.com/single-player-missions/'))
    yield START, Topic('Getting Started',
        'Select TTI SP Missions to get a TTI Single Player .miz file. Look just to the right of Support This Project at the bottom of the window. Choose Open Mission in the sidebar or press Ctrl+O. The lower-right button on the welcome screen does the same thing. Some themes call it Open MIZ. You can select a workspace before opening the file to go straight there. The intro fades into the aircraft slideshow. Use the round button to pause or replay the video. Documentation works without a mission. Choose Mission Overview to return to the start screen.',
        (('Check the Mission Header',
          'Confirm the terrain, version and compatibility message. A test revision can differ from a public release. Unverified means the mission lacks a recognized declaration. If you need a newer Configurator, choose Help → Check for Updates → Configurator.'),
         ('Set the Era, Then Pick a Workspace',
          'Current Mission Era sets the era for your flight. Export New MIZ adds it to the DCS briefing title, for example Through The Inferno (Georgian Coast Region) - [MODERN]. A pool’s era dropdown only changes which list you are editing. If you change the era later in external Lua settings, export a new copy to update the title.'),
         ('Review and Save',
          'Return to Mission Overview, check Changes and run Validate Mission. Export New MIZ makes a playable copy. Enter an export label and choose date and time, export number, random ID or label only. The filename remains editable. File → Export Lua to Saved Games is for pilots who want shared external Lua settings. See Export & Persistence for both workflows.'),
         ('Find Help as You Edit',
          'Search these guides by feature or setting. Select a screenshot for a larger view. With a mission loaded, Open Workspace takes you to the controls described here.')), 0, 'start')
    yield START, Topic('App Settings & Themes',
        'Open Edit → App Settings or press Ctrl+comma. For just the appearance controls, use View → Visual Settings. These preferences stay on this computer. They have no effect on mission settings, aircraft profiles or exported files.',
        (('Adjust the Text', 'In General, choose an interface font and Compact, Standard or Large text. Check the preview and the workspace behind the dialog. New profiles start with Inter and Compact. Choose Theme Default to use each theme’s own fonts.'),
         ('Choose Backgrounds and Startup Options', 'Maps start with Strong Relief. Choose Flat under Map Background to hide terrain shading. Both work offline and use the same mission coordinates. You can rotate photos, keep the current photo or hide photos. A fixed theme image takes priority over rotation. You can skip the intro video or turn off automatic update checks. Use Help → Check for Updates for a manual check.'),
         ('Preview a Style', 'Choose View → Visual Settings → Themes, then pick a category and select a tile. Choose Screenshot accepts JPG, PNG and WebP files. Keep the file in place. Reset Image restores that theme’s background.'),
         ('Save or Cancel', 'Save Settings applies both tabs. Cancel or Esc restores the previous appearance. Restore General Defaults resets only the General tab. To restore the original interface, also select TTI Classic in Themes.')), shot='app-settings', step_shots=((3, 'themes', 'Preview a theme'),))
    yield START, Topic('Photos, Community & Support',
        'TTI Mission Configurator is a free community project developed by deadlyfishes as a solo developer. Feedback, testing and sharing your setups help keep it useful for everyone.',
        (('Browse the Backgrounds', 'Use Previous and Next at the bottom to browse. Pause keeps a favorite on screen. Resume rotates every 45 seconds. Hide Photos switches to a plain background. Open Photo credits for photographers, sources and licenses. DCS World captions identify simulator captures.'),
         ('Get Help on Discord', 'Include your configurator version, mission name and revision, what you changed and the exact warning. Remove private paths or personal details from screenshots.'),
         ('Support Development', 'All features are free. If you would like to help fund development, Patreon offers monthly support and Ko-fi accepts one-time donations. You can also use Support This Project at the bottom of the app.')),
        links=(('Join Discord', 'https://discord.gg/throughtheinferno'), ('TTI website', 'https://throughtheinferno.com/'),
               ('Patreon', 'https://www.patreon.com/throughtheinferno'), ('Ko-fi', 'https://ko-fi.com/throughtheinferno')))
    yield START, Topic('Launch DCS and Check TTI SP Missions',
        'Launch DCS from the sidebar and check for updates under Help. Both work with an installed or portable copy.',
        (('Launch DCS', 'Choose your DCS World installation folder the first time you select Launch DCS. To change or forget the path later, open Edit → App Settings → General → DCS World. In DCS, open your exported mission from My Missions.'),
         ('Mission Header Alerts', 'At startup the app checks the public TTI release. Each release mission you open is compared with that version. Hover over a green check next to either version to see its status. Choose TTI SP update to open mission downloads. Choose Configurator update to review the new version and decide whether to download and restart. Control each automatic check in Edit → App Settings → General → Startup.'),
         ('Check TTI SP Missions', 'Select Help → Check for Updates → TTI SP Missions. Compare your open mission and local .miz files with the TTI changelog. The folder scan runs only when you ask. Choose Folder remembers a custom location. Saved Games restores the DCS and DCS.openbeta Missions folders.'),
         ('Read the Results', 'The release inside a .miz stays the same when you rename it. Test builds and filename-only labels appear separately. Your files stay on your PC. Download Missions opens the terrain downloads so you can keep customized copies.')))
    yield START, Topic('Updating the Configurator',
        'Select Help → Check for Updates → Configurator. The Windows app looks for a newer published GitHub release. It sends no mission data.',
        (('Choose When to Check', 'Use the checkbox under Help → Check for Updates to turn both startup checks on or off. To change just one, open Edit → App Settings → General → Startup. Remind Me Later waits until the next launch. Skip Version hides that release during startup. You can still check manually.'),
         ('Download and Restart', 'Read the release notes, close any other copies and select Download & install. Save your edited mission or data pack when prompted. Cancel keeps your session open. The app checks the ZIP and restarts automatically.'),
         ('Keep Your Files', 'To open the Data Pack menu, enable Developer Mode in Documentation. The updater carries over custom photos in your saved data pack and keeps your presets and missions. If the replacement fails to launch, the updater restores the previous version. Updates need write access. For Program Files, close the app and use Reinstall in the launcher to approve the update. If v0.20 reports an is_reserved error, use the launcher or a fresh portable ZIP.')))

    yield FLY, Topic('Mission Overview',
        'Use this as your checklist before flying. The summary reflects the mission you opened and the edits you have made in this session.',
        (('Review the Setup', 'Check the active era and playable slots. Validate Mission checks for problems such as unavailable templates and conflicting settings.'),
         ('Find Settings', 'Edit → Global Search (Ctrl+Shift+F) opens all settings. View → Favorites and Recent takes you to pinned or recently changed settings. Choose a row and press F1 for its current value, imported value and requirements. Pin it with Ctrl+D. Favorites follow you between compatible missions. Recently changed shows edits from this session.'),
         ('Advanced Settings', 'The checkbox remembers your preference. A count marks hidden edits across the mission. Find those settings in Global Search under Hidden edits. Search reveals the matching control when you open it. Inactive controls show which other setting they need.'),
         ('Undo and Redo', 'Open Edit or use Ctrl+Z and Ctrl+Y to step through up to 60 recent mission edits. Ctrl+Shift+Z also redoes an edit. Opening another mission clears the history. Exported files and backups stay on disk. An amber exclamation mark in the sidebar identifies a validation problem. Hover for the reason.'),
         ('Compare Your Edits', 'Orange Pending edits means your setup differs from the last MIZ export or the original if you have not exported yet. A preset or profile does not clear it. Green MIZ exported means the setup matches the exported copy. Check validation warnings separately. Click the status next to Export New MIZ or press Ctrl+Shift+R to review differences from the imported mission. Press Enter or double-click a linked setting to edit it. The export dialog summarizes the resulting slots, kneeboard and settings source. After export, the Changes tab still compares your setup with the imported mission.'),
         ('Reuse a Setup', 'File → Save Settings Preset writes a JSON file. File → Load Preset applies matching settings, rosters, slot choices and other supported edits to a compatible mission. For aircraft options, select a slot and use Aircraft Options → Save Aircraft Profile. Use Export New MIZ for AI payloads, map edits and kneeboard choices.'),
         ('Start over', 'Edit → Reset All Edits restores the loaded mission. File → Unload Mission closes it and returns to the welcome screen. When you open another mission, unload or quit with pending edits, choose Export New MIZ to keep them, Discard Changes to continue, or Cancel to stay.')), 0, 'overview', step_shots=((2, 'finder', 'Search settings and check requirements'), (5, 'changes', 'Review edits before exporting')))
    yield FLY, Topic('Quickstart Config Wizard',
        'I recommend trying TTI with its default settings first. Every pilot has different preferences, hardware and expectations. This optional wizard gives you a starting point while you get familiar with the settings. Your choices update the same settings you can edit in each workspace.',
        (('Pick Only What Matters', 'Open a TTI MIZ and select Quickstart Config Wizard. It starts off. Select Use Quickstart Wizard to enable it. Choose an aircraft type, era, carrier preference or role. Modern keeps Cold War aircraft too. Slot filters narrow the current roster. Use Player Aircraft to re-enable slots.'),
         ('Choose the Pace', 'Adjust threats, automatic or F10 starts, distances, support and events. Role choices suggest starts. Manual ground starts override automatic task selections. Check Ground Mission Zones for objectives within range.'),
         ('Keep the Living World', 'Part of what makes TTI feel alive is everything happening around you. Reducing traffic and background activity may improve performance, but you’ll see fewer aircraft and less activity on deck.'),
         ('Review Before Applying', 'Review shows the current and proposed settings. Apply to Editor stages one undoable change. Fine-tune the result in any workspace, validate it and export a new MIZ. Clear Answers only resets the questionnaire.')), 16, 'quickstart', step_shots=((4, 'quickstart-review', 'Compare proposed settings with the current mission'),))
    yield FLY, Topic('Mission Map Editor',
        'Start in the Configurator. Open Mission Map Editor in the sidebar, select a tab and a point, then choose Apply Position after each move. Use Export New MIZ to save a copy. Use the DCS Mission Editor if you prefer it or need a tool the Configurator does not offer.',
        (('Before You Move', 'The mission designer places objectives, support assets and enemy spawns around the original Blue airbase. Moving a player slot can change flight times and exposure to threats. Moving the Blue reference can change which zones fall inside the mission distance bands. The objectives and support tracks stay where they were. Review Ground Mission Zones → Distance Bands and nearby enemy spawns.'),
         ('Arrange CPS Zones', 'Open Enemy CAP and choose Arrange CPS Zones. Sweep across the map around Main Blue. Drag the gold area to rotate and either round endpoint to change width. From and To accept exact grid bearings. Right-click a gold area or use Remove Direction to spread the ten spawns across the remaining areas. Remove the last area to return to the current positions. Each spawn keeps its distance unless you enable Set a New Distance Range and use the blue squares or type the limits in NM. Check the red circles and apply the ten positions together. Undo Map Move reverses the batch. Bomber zones, helicopter spawns and waypoints stay in place. WWII fighters share CPS_HELO, so use the Helos tab for those missions.'),
         ('Move a Point', 'Choose a tab and a point. Click the map, drag the orange target, or enter X and Y in metres. Scroll to zoom and drag the background to pan. Apply each point. Undo Map Move reverses the last map change. Edit → Undo covers all mission edits. Only CPS points show the dashed line home. Solid lines follow the route while you drag. The orange dashed line connects the bombing task to its target.'),
         ('Move a Base', 'TTI missions are designed around the original Blue airbase. Moving this reference can change which zones qualify, how far you fly and when you encounter enemies. Player aircraft stay in place. The main Blue reference snaps to Blue airfields. Moving the helo reference preserves the offset of the first no-pad FARP. Select the FARP separately to fine-tune it. Player slots stay put.'),
         ('Park the ATIS Relay', 'On a Dynamic ATIS mission, select mainBlueAirbase and a Blue field. Auto prefers a free helicopter pad, then a compatible shared ramp. Pick a stand to override Auto. The purple ring previews the relay. Apply Position and Undo Map Move affect the base and relay together. If no stand is free, free one or choose another field. Export New MIZ, then check clearance and radio reception in DCS. Fixed ATIS missions keep their original relay. Normandy and Mariana Islands WWII have no main ATIS.'),
         ('Move Aircraft to Airbase', 'Select a player slot in Player Aircraft and choose Move to Airbase. Click a plane icon or choose a Blue or neutral airfield from the list. The selected icon turns gold. Pick a free stand. Red rings mark Enemy Air Spawn points and cannot select an airfield. Check enemy spawns and the distance to the main Blue base. Confirm ground clearance in DCS.'),
         ('Move Support Flights and Ships', 'Open Support Aircraft and choose AWACS or Tankers to move either end of a track. Tankers shows all tracks, ground mission zones (cyan squares), enemy CAP spawns (red rings) and Main Blue (gold diamond). Tanker Aircraft Types edits only dedicated support spawns. Hannover supports carriers. Ramstein excludes them. A ship start moves its escorts and linked deck aircraft. Verify the route in DCS before flying.'),
         ('Edit Ground Convoy Starts', 'Select the Convoys tab in a mission with dynamic convoy starts. Drag a point or enter its coordinates, then choose Apply Position. For a new visible start, choose Add Point, place it and select Add Here. Delete Point removes one start. Reset Points restores all convoy starts and keeps your other map edits. TTI picks a route from each independent start.'),
         ('Preview DCS Roads', 'DCS Roads starts on and displays main roads at every zoom level when the local terrain is available. Uncheck it to hide the overlay or cancel loading. To limit the overlay, check Show roads only at 5 NM or closer. The scale bar at the lower left shows the current distance. Zoom to Point shows the 500 m search ring. Snap to Road previews the nearest candidate before you apply it. DCS checks road access at runtime. You can edit without the terrain installed. Only the points go into the exported MIZ.')),10,'mission-map','Enemy CAP', step_shots=((5, 'bluebases', 'Main Blue and relay parking'), (6, 'airfields', 'Select an airfield icon'), (7, 'tankers', 'Support tracks and enemy spawns')))
    yield FLY, Topic('Player Aircraft',
        'Choose the aircraft you want available when you enter the mission. You can customize individual aircraft options, starting locations and start types.',
        (('Find a Type', 'Fighters appear first. Aircraft are listed A–Z within each type. Combine the type checkboxes to narrow the list. All Types clears this filter. Click a column heading to sort, again to reverse and a third time to restore the default grouping. Sorting leaves the mission file order unchanged.'),
         ('Choose Playable Slots', 'Use Available to enable or disable a slot. Enable Visible Slots and Disable Visible Slots affect only editable rows shown by the current filters. Hidden rows keep their current state. Leave at least one playable slot. Select a row for its photo and details.'),
         ('Move to Airbase', 'Select a single-aircraft land slot and choose Move to Airbase. Click a plane icon and choose a compatible free stand. The mission designer places objectives, support assets and enemy spawns around the original Blue airbase. Moving a player slot can change flight times and exposure to threats. Moving the Blue reference can change which zones fall inside the mission distance bands. The objectives and support tracks stay where they were.'),
         ('Add More Slots of the Same Type', 'For two F-16 slots, create two separate groups in the DCS Mission Editor with one Client aircraft in each. Give each group its own name and parking spot. Reopen the MIZ in the Configurator to adjust each slot independently. If you use channel linking, link up during play.'),
         ('Start Cold or Hot', 'Cold starts with engines off. Hot starts ready to go. The original ground, ramp or carrier location stays the same. These buttons affect visible slots. Restore Original returns their start types to the mission defaults.'),
         ('My Modules', 'Use Find DCS, choose a folder or read autoupdate.cfg. Installed modules may be trials. Review the aircraft you fly and save your list. My Aircraft Only filters the view. Enable only checked aircraft updates the mission after confirmation.'),
         ('Aircraft Options', 'Select a single-aircraft slot and open Aircraft Options. Edit available module properties, payload, radios, callsign and livery. Look under Module options for aircraft-specific choices such as Pilot Gender on the A-10C II. Search by name or choice and hover over a choice to see its DCS value. An imported value outside the current list stays unchanged until you select a replacement. Use Save Aircraft Profile for all values or just your edits. In another MIZ, select the same aircraft type, open Aircraft Options and choose Load Aircraft Profile. Review the checked differences, then apply and export the MIZ. Callsigns, tail numbers and datalink IDs may need to stay unique. Ordinary mission presets omit aircraft options. Verify station limits and radio frequencies in DCS.'),
         ('Match Mission Era', 'This filter starts off. Turn it on to see aircraft tagged for the current mission era. Change the era in the mission header and the list follows it. A Cold War / Modern aircraft appears in both lists. Hidden aircraft keep their checkmarks. To fly with only the matching slots, turn off all filters, disable all visible slots, then check Match Mission Era and enable the visible slots.'),
         ('How Eras Work', 'TTI era labels approximate the aircraft offered in DCS. Cold War focuses mainly on the early period, although the historical Cold War continued into the 1990s. Use these labels as a guide when choosing slots.')), 2, 'players')
    yield FLY, Topic('Add Mod Aircraft',
        'Add a community aircraft to your copy of a TTI mission. You can fly it yourself, include it in AI spawn pools or do both.',
        (('Drop a ZIP or folder', 'Open a TTI mission and drop the mod ZIP or its extracted aircraft folder onto Player Aircraft. You can also choose Add Mod Aircraft in Player Aircraft or the File menu and browse for the package. Select one aircraft folder containing entry.lua. For a bundle, extract it first and choose one mod at a time.'),
         ('Use an installed aircraft', r'Choose Open Folder and select the mod under Saved Games\DCS\Mods\aircraft or your own DCS profile. Open ZIP or Loadout also reads individual .lua files from MissionEditor\UnitPayloads. The Configurator reads supported aircraft types and loadouts without executing Lua. Choose Enter manually if you know the exact DCS unit type.'),
         ('Optional installation', 'If the mod is already installed, skip this step. For a trusted aircraft package, close DCS, choose Install to Saved Games, check the profile and destination, then select Install Mod. This copies the aircraft folder and keeps your download. Existing folders stay untouched. Follow the mod author’s instructions for extra dependencies or updates. Undo affects your mission edits only.'),
         ('Make a reference MIZ', 'If you already have a mission with your aircraft set up, you can use it as a template. To make one, open the DCS Mission Editor on any map. Add a plane or helicopter, set its skill to Client or Player, choose fuel, weapons, livery and module options, then save the mission. For AI, add another aircraft of the same type with an AI skill and the loadout you want. Give the units descriptive names. One AI example can serve both sides, or you can set up a different one for each side.'),
         ('Import Reference MIZ', 'Open your TTI mission first. In Player Aircraft, drop the reference MIZ onto the list or choose Add Mod Aircraft → Import Reference MIZ. Choose an aircraft type, check the role and era, then select a source for each checked destination. The side in parentheses is the source. Hover to see its livery and stores. If the file only contains a player example, check Blue pools or Red pools yourself if you know the mod supports AI. Choose Add Aircraft. Repeat for other types.'),
         ('What the template includes', 'TTI copies the aircraft type, fuel, occupied pylons, ammunition, countermeasures, livery and supported individual module options. It creates fresh flights with new identities. Routes, parking, radios, triggers and scripts stay in the reference mission. The mod itself still needs to be installed. Save Settings Preset before closing your TTI mission to reuse the templates on other maps without the reference file.'),
         ('Check the setup', 'For a ZIP, folder or manual entry, choose the role, recommended era, internal fuel in kg and loadout. Clean leaves all external stations empty. Check fuel and stores against the mod documentation. The era tag filters the player list. It does not decide which AI pools use the aircraft.'),
         ('Fly it', 'Select Player slot for one Blue air start near the main Blue base. Helicopters use the Blue helicopter base. No parking space or carrier slot is needed. Use the Available checkbox to leave the slot out. To edit individual slot options, export and reopen your copy.'),
         ('Add opponents or friendlies', 'Select Red pools or Blue pools to make the aircraft available. In Air-to-Air Missions, open Aircraft Spawn Pools, choose an era and a compatible pool, then add the aircraft from Available Units. Random Air Traffic has fighter and transport pools. Helicopters need a compatible helicopter pool.'),
         ('Mission Editor fallback', 'If import fails and you know the mod works, export your TTI copy first. Open the copy in the DCS Mission Editor, add the aircraft on Blue as you normally would, set Skill to Client, choose a start and save under a new name. This gives you a player slot. TTI still needs a supported template for AI spawning.'),
         ('Export and fly', 'Choose Export New MIZ. The Configurator adds TTI_Mod_Aircraft.lua to that copy and leaves the original alone. Undo reverses the addition before export. Save Settings Preset can carry your additions to a compatible mission. External Saved Games settings need a matching modded MIZ.'),
         ('Before you start DCS', 'Install the same mod version on every participating computer. A mod needs a flyable cockpit for a player slot and working AI for a spawn pool. Some mods require their own setup. Test one aircraft first and keep the stock mission handy.')), 2)
    yield FLY, Topic('General Mission Settings',
        'Adjust mission-wide behavior here. Each mission supplies its own settings, so the controls can vary between releases.',
        (('Choose a Section', 'Mission Settings includes mission progression and saving completed zones. Support & Notifications covers services such as ATIS and tanker support. Select a setting to read its description and check any dependencies.'),
         ('Scroll through Settings', 'Use the wheel anywhere over the list, even over a number or a closed dropdown. To edit a value, open the dropdown, type a number or use the arrow keys. Scroll inside an open menu to browse its choices.'),
         ('Find a Control', 'Search within a section or use Global Search across workspaces. Enable Advanced Settings for more specific controls. Modified Only is useful for reviewing your edits. Clear it to see the original list again.'),
         ('Restore a Value', 'Reset Selected returns the highlighted setting to its original value. Check the section name before using Reset Section, which affects several settings together.')), 3, 'general')
    yield FLY, Topic('Air-to-Air Missions',
        'Choose how often enemy flights appear and which aircraft the mission can select.',
        (('Set the Pace', 'In Automatic Starts, choose which missions can start on their own. Check group sizes and difficulty in Mission Settings. For a quieter flight, reduce simultaneous activity first.'),
         ('Manage Early Warning', 'The EWRS system switch controls the service. Its attention warning sound has a separate switch. Turn off the sound alone if you still want reports.'),
         ('Edit Aircraft Spawn Pools', 'Choose an era and pool, then move aircraft between the available and included lists. Check the coalition and keep eligible entries for each enabled role. CAP here refers to combat air patrol.'),
         ('Filter Available Units', 'Choose Filter Units above Available Units. Pick eras, countries or a type, then choose Show Units. DCS country availability can differ from historical service. Add All Shown keeps existing entries.'),
         ('Quick Spawn Pool Filtering Wizard', 'Choose countries manually or select a conflict and the side to face. Pool Era controls which conflicts appear. WWII offers Western Europe, the Eastern Front and the Pacific. Review the checked Red pools. Pools without matches keep their existing units. The suggested aircraft and vehicles are approximate.'),
         ('Match Red AI Liveries', 'In Review Red Pools, check Match Red AI liveries to selected countries. Review each proposed skin and uncheck any you want to skip. Hover to see every template sharing the assignment. Existing edits stay untouched. Export a new MIZ to save liveries.')), 4, 'air')
    yield FLY, Topic('Air-to-Ground Missions',
        'Set the objectives, timing and ground units you want to encounter. Use the section menu to switch between mission systems.',
        (('Choose Missions', 'Use Automatic Starts to set timing. Mission Sequence mode and its limits are hidden. Objectives adjusts what the mission asks you to complete. Open the separate Ground Mission Zones workspace to choose how far you want to fly.'),
         ('Request a Radio 9-Line', 'Enable Native DCS JTAC in Modern or Cold War. With a compatible aircraft, open F10 → Other. Choose FRIENDLY AIR SUPPORT → Request JTAC - 9-Line or MISSION INTEL & NAVIGATION → JTAC / AFAC → Request JTAC - 9-Line. Check the callsign and assigned 271–275 MHz AM frequency for your mission.'),
         ('Set Up Troops in Contact', 'Choose Troops in Contact to set the timer and spawn reference. You can keep manual F10 requests available with the timer off. Urban search chance controls how often TTI looks near buildings. The squads can still use clear ground.'),
         ('Choose Ground Forces', 'Set convoy behavior and rosters separately from reinforcement settings. In Ground Unit Spawn Pools pick an era and role before moving units. Open Home Airfield Defenses to change the anti-air units at your starting base.'),
         ('Filter Ground Units', 'Choose Filter Units to select eras, countries and a unit type. Add All Shown adds the visible results to one pool. Use the Quick Spawn Pool Filtering Wizard to choose opponents manually or by conflict. Review the Red pools in this section before applying. Pools with no matches stay unchanged.')), 5, 'ground')
    yield FLY, Topic('Home Airfield Defenses',
        'Under Air-to-Ground Missions, choose Home Airfield Defenses to edit the friendly anti-air groups at the starting airfield. These controls apply to the base, independently of ground mission distance bands.',
        (('Enable a Position', 'Each switch controls one group across all eras. Turn it on to allow assignments. Both groups can be active at once.'),
         ('Choose a Group', 'Choose the era to edit. Filter the Blue defense pool by AAA, SAM or EWR, or search for a unit, country or template ID. Select a row and click Assign to 1 or Assign to 2. The ID below the table is the group TTI will use. Browsing eras leaves the mission era unchanged.'),
         ('Review Assignments', 'Restore returns one unit to its imported value for this era. Settings Table shows both positions across all four eras, including the original dropdowns. Reset Section restores every assignment and switch.'),
         ('Save the Settings', 'Export New MIZ saves your choices in Mission Settings.lua. If the mission loads settings from Saved Games, export the settings there too.')), 5, 'defenses', 'Home Airfield Defenses')
    yield FLY, Topic('Ground Mission Zones',
        'How far from your starting airbase or carrier should TTI look for ground missions? Adjust the minimum and maximum distances for each mission type in Distance Bands. Open Check and Manage Zones to inspect the numbered zones. All Bands shows the five ranges together. Where two rings overlap, the same zone can fall within either range.',
        (('Focus on One Mission Type', 'Click Focus beside A2G Easy (green), A2G Hard (orange), A2G Helo (periwinkle), A2G Infantry Assault (yellow) or A2G SEAD (light brown). You can also choose one in the All Bands menu. The map fits that range. All Bands shows the ranges together. Editing a limit keeps the map scale steady. Check Fit Zone in View to follow the rings as you edit. Panning or zooming manually turns it off. These view controls never change mission settings.'),
         ('Preferred Directions', 'In v2.9.2a, click Any Direction beside a band to favor one or more sectors from its airbase or carrier. Sweep across the map to select sectors. Drag the gold area to rotate, either round handle to change width and the blue squares to set distances. In v2.9.2a, From and To accept exact clockwise bearings. A range from 350° to 20° crosses north. Earlier copies support compass sectors only. Hold Shift and drag to pan. Numbers show how many zones fall in each sector. Gold squares are preferred. Right-click a gold area or use Remove Direction to remove just that area. Distance limits and mission zones stay in place. By default, 75% of picks draw from the preferred sectors and the rest from the full band. The shared percentage applies to all bands. If no preferred zones are available, the full band is used. Choose Any Direction to clear the preference. Ignoring distance limits also ignores direction.'),
         ('Read the Zone Markers', 'Zones in Range counts zone centers within the limits. Green squares mark zone centers inside the selected band, including both limits. Gray dots fall outside. Select a zone in the nearest-first list to mark it on the map, or click a marker to find its entry. Hover for distance in nautical miles. Use Fit Zones to see the whole area.'),
         ('Explore the Map', 'Drag the map to pan. Use the mouse wheel to zoom around the pointer. Double-click or choose Reset View to return to the selected framing. These controls also work on the full map and in Check and Manage Zones. They leave the zone coordinates unchanged.'),
         ('Change the Range', 'Drag the minimum or maximum handle, move the whole colored bar, or enter a precise distance. Select Ignore Distance Band Limits to allow random selection from any eligible zone. The ring and green highlights disappear. Clear the checkbox to reuse your saved limits. Reset restores one band. Reset Section restores all bands and reference settings.'),
         ('Choose Starting References', 'Easy, Hard and SEAD share the main airbase. A2G Helo and A2G Infantry Assault share the helicopter start. Each can follow one carrier. Carrier Update sets the interval in seconds. These controls use the same values as Carrier Settings. Moving references require carrier operations in the mission.'),
         ('Check the Preview', 'The map uses starting coordinates. Carriers move in flight. Green squares include zones that may already be active or completed. If no unused zone qualifies inside the distance band, TTI can fall back to an unused zone outside it.'),
         ('Compare or Export', 'Open Full Map starts with your current selection. Check multiple ranges to compare them or leave one checked for green squares. Settings Table exposes individual Lua settings. Export New MIZ or File → Export Lua to Saved Games saves the ranges, limit switches and starting references.')), 13, 'bands')
    yield FLY, Topic('Check and Manage Zones',
        'Open Ground Mission Zones and select Check and Manage Zones. Use the Distance Bands tab to review how your edits affect each range. Use Undo or Redo in the Edit menu to restore staged changes during this session. Keep the backup and export to a new MIZ.',
        (('Check the Sequence', 'Run Verify Numbering. MissionZone-1 through the last number must be consecutive. For example, MissionZone-64 followed by MissionZone-66 leaves a gap at 65.'),
         ('Repair or Trim', 'Add Missing Zones places each new zone near a close numbered neighbor. Delete Zones removes the highest numbers first. For a rebuild, keep MissionZone-1 with Delete All Except MissionZone-1. Check the backup location before confirming.'),
         ('Place Numbered Zones in the DCS Mission Editor', 'Open the exported copy and move, resize or reshape zones to suit the terrain. Copy and paste MissionZone-1 to create more. Confirm the new names, avoid unsuitable terrain and verify the saved copy again here.')), 13, 'zones', 'Check and Manage Zones')
    yield FLY, Topic('Random Air Traffic',
        'RAT adds background flights. Use it to make the airspace busier or free up performance for the missions you fly.',
        (('Control Activity', 'Start in Traffic Settings to adjust the traffic that runs in your mission. Try fewer active flights if the mission slows down.'),
         ('Choose the Aircraft', 'Open Traffic Spawn Pools, choose the coalition and era, then check the pool name. Add aircraft to the included list or remove entries. Carrier pools appear under Blue. Browsing a pool leaves the mission era unchanged.'),
         ('Cold War US Carrier Traffic', 'In the updated v2.9.2a missions, US carrier fighters and carrier CAP backup use F-14A only. Any of the three fighter switches requests one automatic stream using the F-14A count and CVN group size. Turn all three off to stop it. A-6E, S-3B and E-2D stay available. Random CVN traffic uses eligible templates separately. Modern keeps your individual fighter settings.')), 6, 'traffic', 'Traffic Spawn Pools')
    yield FLY, Topic('Carrier Settings',
        'Configure carrier operations, recovery support and AIRBOSS behavior for the ships your mission includes.',
        (('Choose Your US Carrier', 'On a supported CVN-7X mission, I own DCS Supercarrier starts checked and keeps the original ship. Uncheck it for CVN-74 John C. Stennis or CV-59 Forrestal. A free ship already in the mission stays selected.'),
         ('Follow Mission Era', 'This option starts off. Select a Modern ship, then check Follow mission era. Cold War selects CV-59 Forrestal. Modern restores your choice or Stennis if needed. Choosing a ship manually turns Follow off. Save a preset to reuse Follow and the Modern choice. Export New MIZ saves the resulting hull and keeps the route and linked aircraft. Saved Games Lua alone cannot change a ship. Use the matching companion MIZ.'),
         ('Check Deck Services', 'Check the recovery case, tanker and support settings for that ship. Confirm the corresponding service is enabled. The moving reference switches are also available in Ground Mission Zones.'),
         ('Choose Who Gets Movement Messages', 'If the mission includes Carrier movement notifications, choose Everyone, Carrier aircraft only or Off. Carrier aircraft only sends each ship’s messages to Blue pilots flying an aircraft type assigned to that deck. Audio, spawning and movement stay the same.'),
         ('Review Wind over Deck', 'Open Wind over Deck to set the target airflow in knots. Missions with separate targets let you adjust the CVN, LHA, Kuznetsov and Essex independently. Ship speed limits and travel leg apply to all decks. A headwind can help a ship reach a target above its speed limit.'),
         ('Save the Route Behavior', 'Check surface winds under Weather & Time. Nearby players and carrier activity can affect automatic turns. Choose Export New MIZ to save a copy. If you load settings from Saved Games, export the matching Lua files too.')), 7, 'carrier')
    yield FLY, Topic('CTLD & CSAR',
        'CTLD handles transport and logistics. CSAR covers combat search and rescue.',
        (('Plan a Transport Flight', 'Review Logistics Settings for troop transport, cargo and sling loading. Compare pickup and delivery requirements with the helicopter you intend to fly.'),
         ('Edit the F10 Construction Menu', 'Choose CTLD Buildables. Select a Blue unit to search by name, category, country or template. Replace an existing unit or remove an entry to free one of eight slots. Select a row to review the unit’s role, origin, era and template ID. Check the preview in the picker before confirming a replacement. Move Up and Move Down change the order. Menu names must be unique.'),
         ('Set the Crate Requirements', 'Crates sets the number needed to construct one unit. Weight is in kilograms per crate. Stock is the available crate count. Step below zero to select Unlimited (nil). Zero means none. Reset Section restores the imported list. Both MIZ and Saved Games exports include this menu.'),
         ('Set Up Support', 'FARP, FOB & Repair contains separate construction switches and crate counts. Logistics Settings includes smoke colors, hover heights, sling loading, rope length, carrying limits and troop weight.'),
         ('Plan a Rescue', 'Check the rescue settings, then select CSAR Hostile Spawn Pools. Choose the era and edit which units may appear near a rescue. Check the active mission era before exporting.')), 8, 'logistics')
    yield FLY, Topic('AI Unit Loadouts',
        'Open AI Unit Loadouts & Liveries → Loadouts to edit Blue and Red AI templates. Player aircraft payloads stay unchanged.',
        (('Find the Template', 'Filter by side, aircraft or role. Select the group you want and check the unit. Review fuel, gun ammunition and countermeasures alongside its pylons.'),
         ('Choose a Store', 'Search the compatible choices for a station or choose Empty to clear it. For a custom store, copy the exact ID from the CLSID Reference and choose manual entry. Keep the braces and capitalization. Manual IDs can be incompatible with a pylon.'),
         ('Review the Result', 'Copy a compatible loadout or restore defaults if needed. Export New MIZ and check custom stores in the DCS Mission Editor before flying.')), 9, 'loadouts', 'Loadouts')
    yield FLY, Topic('AI Unit Liveries',
        'Open AI Unit Loadouts & Liveries → Liveries to change Blue or Red AI paint schemes. TTI uses CJTF, so country labels are for reference and do not limit the choices.',
        (('Select a Livery', 'Pick the side and aircraft, search the list and choose Apply Livery. Check which AI entries use the assignment.'),
         ('Blue F-4E', 'If an older mission still spawns the default skin, select the Blue F-4E and click Apply Livery even if the right skin is already selected. Export a new MIZ to update the flight.'),
         ('Match Country', 'Choose a coalition and filter the list first. Match Country suggests one livery per visible aircraft from names in the catalogue. Check the markings before applying. Existing edits start unchecked.'),
         ('Find a Downloaded Skin', r'Open the skin folder under Saved Games\DCS\Liveries\<aircraft>. Look in description.lua for the name value. If there is no name, use the folder containing description.lua. Paste that exact text into the custom livery field.'),
         ('Check the Installation', 'Export New MIZ to include the assignment. The skin files must already be installed on the computer running DCS. The external mission settings folder does not include the skin textures.')), 9, 'liveries', 'Liveries')
    yield FLY, Topic('Weather & Time',
        'Choose a cloud preset or bring in an aviation weather report. Set the mission clock separately.',
        (('Start from a Preset', 'Choose a cloud layer and check its base altitude. Adjust mission time for the light you want. Restore weather & time returns to the imported conditions.'),
         ('Use a METAR', 'In Live Weather / METAR, enter an airport ICAO code and fetch a report, or paste one yourself. Preview the report and check the station, wind, visibility and any warnings before applying it.'),
         ('Adjust Reported Wind', 'Wind Limits starts at 50% of reported surface speed, then caps the result at 25 kt. An 18 kt report gives 9 kt. To match the report exactly, set 100% and uncheck Surface. DCS calculates the wind at 1,600 ft. The preview gives a rough estimate because DCS can more than double surface speeds there.'),
         ('Limit Each Layer', 'Set separate maximum speeds in knots for the surface, 2,000 m and 8,000 m. Only the surface limit starts enabled. Manual entries use m/s and skip the multiplier. Apply Limits to Current Winds reduces existing speeds above the selected limits. Opening a mission or loading a preset preserves its values. Preferences stay on this computer.'),
         ('Save Your Conditions', 'Apply the preview to the mission and export a MIZ. The report does not change the mission date or time. Conditions are a snapshot taken when you applied them.')), 11, 'weather')
    yield FLY, Topic('Standard Mission Options',
        'These are the DCS Mission Editor options that travel with your exported MIZ. Use them for external views, labels, assists, realism, map permissions and other pilot preferences.',
        (('Enforce a Value', 'Find the option, check Enforce, then set its value. To disable external views for the mission, enforce External views and set it to Off. An enforced zero or Off still overrides a pilot preference.'),
         ('Allow Pilot Preferences', 'Clear Enforce to leave that choice to the pilot. DCS can ignore overrides when the pilot selects “No force from mission, use mine”. Check the enforced count before exporting.')), 14, 'options')
    yield FLY, Topic('Zeus Commands Workshop',
        'Prepare F10 map marker commands for the mission you are flying. Copying a command only places text on your clipboard.',
        (('Find a Unit', 'Choose a side or category and search by nickname, role or template. Era pool shows units in the current edited rosters. Other database entries depend on which groups the running mission registered.'),
         ('Copy and Use', 'Click a row to copy it, or press Enter for the first search match. In DCS, create an F10 marker, paste one command, check the side and position, then remove the marker to run it.'),
         ('Explore Map Commands', 'Browse mission requests, support, signals and help. Read each command’s requirements. Some commands use mission logic regardless of marker position. Recent keeps your last commands for this mission.')), 12, 'zeus')
    from tti.mission_guide import GUIDE
    dynamic_convoys = getattr(model,'dynamic_convoys',False)
    for chapter in GUIDE:
        yield 'TTI SP Mission – Features Guide', Topic(
            'Kneeboard Workshop' if chapter.page == 15 else chapter.title,
            chapter.lead, chapter.steps,
            10 if chapter.title=='Move ground convoys' and dynamic_convoys else chapter.page,
            section={'Move mission zones':'Check and Manage Zones', 'Air defense zones':'Home Airfield Defenses',
                     'Native DCS JTAC (9-line)':'Mission Settings', 'Troops in Contact':'Troops in Contact',
                     'Move reference points':'Blue Bases', 'Move support tracks':'Tankers',
                     'Move CPS air spawns':'Enemy CAP', 'Move carrier routes':'Carriers',
                     'Move ground convoys':'Convoys' if dynamic_convoys else 'Convoy Settings & Rosters'}.get(chapter.title,''),
            step_shots=((1, chapter.image, chapter.caption),))
    yield SAVE, Topic('Export New MIZ',
        'Choose this for a self-contained mission you can fly or share. The original .miz stays intact.',
        (('Use Embedded Settings', 'Open Mission Overview and clear Use External Lua Settings in DCS. This keeps the edited Lua settings inside the MIZ. Leave completed-zone persistence off if you want to fly with standard DCS file restrictions.'),
         ('Check the Result', 'Review Changes, run Validate Mission and resolve errors. Verify that you have a playable slot and that the expected era is active.'),
         ('Write a New Copy', 'Click Export New MIZ and give the copy a new filename. Open that copy in DCS. For a final check, reopen it in the configurator and compare the recap with your original choices.'),
         ('When to Export Again', 'Use a new MIZ after changing player slots or starts, AI payloads, liveries, zones, wind control, weather, time or standard DCS options. External settings alone cannot carry these changes.')), 0, 'export-summary', step_shots=((2, 'changes', 'Review edits before exporting'), (4, 'exported', 'Check the saved status')))

    folder = r'%USERPROFILE%\Saved Games\DCS\TTI SP Mission Settings'
    if model is None:
        details = (('Example Folder', folder + '\nOpen a mission to see its required path and filenames.'),)
    elif model.source.issue:
        details = (('External loading unavailable', model.source.issue + '\nUse embedded settings with Export New MIZ.'),)
    else:
        details = (('Required folder for this mission', model.source.directory +
                    ('\nThis loader specifies a manual directory. Use that path exactly.' if model.source.manual else '')),
                   (f'Required files  •  {len(model.scripts)}', '\n'.join(sorted(model.scripts))))
    yield SAVE, Topic('Saved Games',
        'Use external Lua files to tune TTI settings between flights. All missions reading the same folder share its settings. Opening a MIZ here reads its embedded configuration, so keep a backup of any external edits.',
        (('1   Prepare the Loader', 'Read DCS File Access first. In Mission Overview, select Use External Lua Settings in DCS and review the required folder. With the default loader use your active profile, such as DCS or DCS.openbeta.'),
         *details,
         ('2   Export the Lua Files', r'Choose File → Export Lua to Saved Games. Select the parent profile folder, for example %USERPROFILE%\Saved Games\DCS. The app creates the settings folder. Back up and move any existing settings folder first. You can also export to an empty staging directory and copy the entire settings folder into place.'),
         ('3   Fly the Companion MIZ', 'Save the companion mission when prompted. Fly that copy so DCS reads the external files. Keep every listed Lua file directly in the required folder. Missing files or an extra nested folder can prevent initialization.'),
         ('4   Switch Back', 'To stop using external settings, clear the checkbox and export a new MIZ. Saving completed mission zones is a separate option.')), 0, 'saved')
    yield SAVE, Topic('DCS File Access',
        'Only prepare this for trusted missions and trusted Lua files. Desanitizing DCS gives mission scripts access to your filesystem. Standard embedded settings work with the default protections.',
        (('1   Review the DCS Folder', r'Close DCS and its updater. Use Mission Overview → DCS File Access or Edit → App Settings → General → DCS World. Check the path to Scripts\MissionScripting.lua and the backup folder. Opening a mission or choosing a folder does not enable file access.'),
         ('2   Load Settings from Saved Games', 'The default loader uses lfs.writedir() to find the profile and loadfile to read your trusted Lua files. Clear Include progress saving if you only need external settings. Enable File Access backs up the original and comments out the lfs restriction.'),
         ('3   Save Progress', 'Leave Include progress saving checked to allow io.open as well. This lets scripts read and write files. The Configurator leaves the os restriction intact. Your mission settings still control whether TTI loads external files or saves completed zones.'),
         ('4   Restore the Previous File', 'These permissions apply to every mission in the installation and stay enabled after closing this app. Before multiplayer or running an untrusted mission, close DCS and choose Restore Backup. Any earlier custom permissions remain. Check again after DCS updates. A changed file or mismatched backup will not be overwritten. Integrity Check compatibility is unverified.')))
    yield SAVE, Topic('Persistence',
        'Resume ground operations across sessions. TTI records completed mission-zone IDs only. Aircraft positions, ammunition and the rest of the battlefield reset.',
        (('Enable Progress Saving', 'Complete the lfs and io steps in DCS File Access. Under General Mission Settings → Mission Settings, enable Save completed mission zones between sessions (tti_enableMissionZonePersistence). Run Validate Mission to check older script overrides.'),
         ('Fly and Verify', 'Export the MIZ, or update your external Lua settings if you use the companion mission. Complete a zone. After a successful save, check the active DCS profile for this file. The directory uses the internal mission name.\n\n' + r'%USERPROFILE%\Saved Games\DCS\TTI_SP_PERSISTENCE\<mission name>\completed_mission_zones.lua'),
         ('Troubleshoot or Restart', r'Look for TTI SP PERSIST in Logs\dcs.log if the file is missing. Check folder permissions. To reset progress, close DCS and move the save file to a backup location. Do this before reusing zone numbers for a different layout.')), 3, 'general')
    yield 'Optional Setup', Topic('Choosing an export',
        'For a first flight, use embedded settings and a new MIZ. You can change the setup later without replacing your original download.',
        (('A Self-Contained Flight', 'Clear Use External Lua Settings in DCS. Turn off Save completed mission zones between sessions if you use standard DCS file protections. Choose Export New MIZ and give the copy a unique name. This path needs no system changes.'),
         ('A Shared Settings Folder', 'Use File → Export Lua to Saved Games when you want several compatible missions to read one set of Lua options. Prepare DCS File Access first. Enable the external loader and export a companion MIZ for each map.'),
         ('A Persistent Campaign', 'The persistence switch saves completed ground-zone numbers. It works with either source of settings. It needs additional file access. Back up progress before reorganizing a map.'),
         ('A New Kneeboard Only', 'Open the original, leave Mission Settings selected in Kneeboard Workshop and click Export New MIZ. Choose a new name. The two images refresh even if the edit count is zero.')), 0,'overview')
    yield 'Optional Setup', Topic('Custom unit pools',
        'A roster lists the templates TTI may spawn. Editing a display name or photo in a data pack has no effect on what DCS spawns.',
        (('Start with One Pool', 'In Air-to-Ground Missions choose Ground Unit Spawn Pools. Pick the mission era and pool, then check its side. For a flight, use Air-to-Air Missions → Aircraft Spawn Pools. The era browser can differ from Current Mission Era.'),
         ('Choose a Compatible Template', 'Select a candidate and compare the role, side, template ID and DCS unit type. Move it into the roster. Leave at least one working choice in every active pool. Keep a record of the original lineup.'),
         ('Test a Specific Unit', 'In a temporary copy, narrow a compatible pool to one entry if the mission permits. Export New MIZ, launch it and request that mission type. Confirm the spawned group, then restore the full roster in your working copy.'),
         ('If a Unit Is Missing', 'Check the coalition, era, domain and role of the pool. Check the database in the loaded MIZ. Use Add Mod Aircraft for a modded aircraft. For other groups, see Custom templates.')),5,'ground','Ground Unit Spawn Pools')
    yield 'Optional Setup', Topic('Custom templates',
        'For mission authors only. Work in a copy and install the required mod or asset pack in DCS first. For a community aircraft, use Player Aircraft → Add Mod Aircraft first. The manual steps below are for other units and custom groups.',
        (('Confirm the Unit Type', 'Place the unit in a separate DCS test mission and confirm it loads. Use its exact DCS type ID and check which players need the dependency. A nickname from the unit browser can differ from the ID.'),
         ('Follow the Existing Family', 'For a Blue ground example, inspect TTI_DatabaseSpawning_Blue_Ground_SP.lua. The entry TTI_GroundUnit("blue_ar_aav7", "AAV7") pairs a unique template key with a unit type. Follow the same role prefix and table structure, with an unused key and index.'),
         ('Check Registration', 'Keep the correct side and domain. Aircraft use their own group templates with units, routes and payloads. Follow registration and era checks for the target mission. Replace the associated script in a test MIZ and preserve its load order.'),
         ('Verify Both Stages', 'Reopen the MIZ. Check that the new template appears in a compatible pool. Add it and validate. Fly a test and examine the DCS log. A listed template alone cannot confirm that DCS has the mod or can spawn it.')),5,'ground')
    yield 'Optional Setup', Topic('Blue Bullseye',
        'Bullseye is a shared reference point for Blue. Moving it changes the origin for Blue Bullseye calls. It leaves the home field, distance bands, Red bullseye and aircraft starts in place.',
        (('Place the Target on the Map', 'Open Mission Map Editor → Blue Bullseye. Click the map to place the orange target or drag it to adjust. Drag the background to pan, scroll to zoom and use Reset View to fit the start, zones and target.'),
         ('Check the Range and Coordinates', 'The yellow diamond marks the start. Distance in nautical miles and coordinates update as you drag. For precise placement, select the start, an airfield or a mission zone, or enter DCS X (north) and Y (east) in metres. The point stays fixed if a carrier moves.'),
         ('Apply and Verify', 'Choose Apply Position before leaving the section. Review Mission Overview → Changes and the second kneeboard page. Choose Restore Original to cancel. Export New MIZ and check the Blue point in the DCS Mission Editor.'),
         ('Keep Map Edits Local', 'Presets and the external Lua folder omit bullseye edits. If the control is unavailable, check the Blue coalition point in the editor. The configurator only modifies an existing unambiguous position.')),10,'bullseye','Blue Bullseye')
    yield 'Optional Setup', Topic('Weather & Navigation',
        'Open Kneeboard Workshop and choose 2 Weather & Navigation. Select Enlarge for a closer look. This snapshot uses the edited mission weather and starting references.',
        (('Read the Weather', 'Check the mission clock, temperature, visibility, cloud base and QNH. Winds show where the wind comes from in degrees and speed in knots. The upper layers are at 2,000 and 8,000 metres. These values describe the MIZ at export.'),
         ('Identify the Start', 'The main reference is mainBlueAirbase or the selected carrier at mission start. A single identifiable player airfield can supply an estimate when the zone is missing. A parking spot or separate helicopter reference can be different.'),
         ('Choose the Right Format', 'DDM uses degrees and decimal minutes. DMS uses degrees, minutes and seconds. DD uses signed decimal degrees. MGRS gives the grid square and two five-digit values. UTM lists zone, hemisphere, easting and northing.'),
         ('Check Before Use', 'If the kneeboard shows “Projection unavailable,” look up the coordinates on the F10 map. Carrier positions and external settings can change after export.')),15,'navigation')
    for title, filename in [('Photo credits', 'Photo credits.txt'), ('Player aircraft photos', 'Player-aircraft-photos.txt')]:
        yield CREDITS, Topic(title, 'Sources and attributions for the bundled artwork.', report=filename)
    for title, filename in [('Audit', 'AUDIT.txt'), ('Catalogue coverage', 'Catalogue coverage.txt')]:
        yield DEV, Topic(title, 'Bundled development snapshot. Use Validate Mission for checks on the open MIZ.',
                         report=filename, developer=True)
