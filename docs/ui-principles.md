# TTI Configurator Interface Principles

Every theme should let a pilot answer three questions at a glance. Which mission am I editing? What will this action change? How will I keep my work?

## Design for the Next Decision

- **Keep the primary action obvious.** Highlight Export New MIZ. Keep settings presets, aircraft profiles and external Lua visually secondary. Label each action by the result it produces.
- **Keep important choices visible.** A player should be able to find Mission Map Editor and Blue Bullseye without opening each dropdown. Put advanced controls one level deeper and keep them searchable.
- **Explain scope before a click.** Use “Disable Visible Slots” for a filtered bulk edit. Show the zone names before deletion. Put optional detail in a tooltip and repeat critical exclusions in the relevant workflow.
- **Distinguish a preview, a pending edit and a saved file.** On a map, show the proposed marker, the Apply Position action and the path to export. A successful export should clear the pending warning. Modified entries should still describe differences from the imported mission.
- **Keep the pilot oriented.** Pair map colors with shapes or labels. Use consistent symbols for friendly airfields and enemy spawns. Include units for distances, speeds and elevations. Preserve familiar DCS names such as CAP, SEAD and F10.
- **Offer a safe exit.** Allow cancellation before losing work. Keep the current session if saving fails. Use confirmation for consequential actions and immediate feedback for reversible ones.

## Check Each New Screen

1. At 1280 × 720, switch between the busiest pages and verify that the window stays put. Check for clipped values and unreachable actions at larger Windows text scales.
2. Navigate with Tab, Shift+Tab, Enter and Escape. Confirm that focus stays visible and that search takes the pilot to the chosen setting.
3. Try the default theme and a visually different theme. Check text, selected rows, keyboard focus and warning contrast. Verify that meaning survives without color.
4. Filter the list, apply an action and inspect the affected items. Test undo, cancellation and failed exports. Reopen a saved copy to check the result.

## TTI Classic on Develop

**TTI Classic** is the default. Keep its rounded blue panels, Inter in Compact size and natural letter spacing. **TTI Operations** remains an optional graphite theme. Preserve saved choices.

- Give everyday buttons a solid fill, medium-weight text and a 5 px corner radius. Keep **Open Mission** rounded with a shadow and **Export New MIZ** prominent. On the map, outline **Snap to Road** to show it previews a move. Highlight **Apply Position** to show it stages the edit.
- Keep community links in the footer as text. Show a pointer and underline on hover, and a visible outline for keyboard focus.
- In **Ground Mission Zones**, start with all distance rings visible and hold the scale steady while editing unless **Fit Zone in View** is enabled. Use **Focus** for one band. The inner dashed boundary and outer solid boundary correspond to the two stops on the ruler. Green squares fall in range, including both endpoints. Gray dots fall outside. For overlapping boundaries, use **Open Full Map**.
- Keep place names visually secondary to editable tracks. Use one red spawn key for routes, retain local enemy warnings when choosing a destination and show the spawn ID on hover. A coast outline is approximate. Measure from mission coordinates.
- Keep a common grid for both kneeboard pages. Read down the radio column to compare frequencies, then across to the matching callsign and channel. Check the shortest and longest supported cards at cockpit size.
- Keep the guide index available while reading. Place the action for opening a workspace beside its topic title. Show examples in context and retain the enlarge command for fine detail.

## Design reading and artwork

[Tim Brown’s 2011 typography article](https://alistapart.com/article/more-meaningful-typography/) informed the small set of reading sizes. [Richard Rutter’s 2017 article on tables](https://alistapart.com/article/web-typography-tables/) informed numeric alignment and the weight of rules between rows. [John Allsopp’s 2000 article on adapting layouts](https://alistapart.com/article/dao/) informs our narrow-window checks.

[Microsoft’s Windows slider guidance](https://learn.microsoft.com/en-us/windows/win32/uxguide/ctrl-sliders) informed the tick placement and paired numeric controls. [Axis Maps on visual hierarchy](https://www.axismaps.com/guide/visual-hierarchy) informed the separation between terrain, ranges and markers.

We reviewed [Mapbox Maki](https://github.com/mapbox/maki) and [Feather](https://github.com/feathericons/feather) for reusable map and interface symbols. The preview uses existing TTI artwork and shapes drawn in Qt. It bundles no new third-party artwork.

## References

- [Nielsen Norman Group, 10 usability heuristics](https://www.nngroup.com/articles/ten-usability-heuristics/) covers feedback, recognition and error prevention.
- [Xbox Accessibility Guideline 112](https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/112) covers predictable movement through game menus.
- [Xbox Accessibility Guideline 115](https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/115) covers error messages and destructive actions.
- [Microsoft Windows tooltips](https://learn.microsoft.com/en-us/windows/apps/develop/ui/controls/tooltips) explains which information belongs directly on screen.
