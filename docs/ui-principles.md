# TTI Configurator Interface Principles

Every theme should let a pilot answer three questions at a glance. Which mission am I editing? What will this action change? How will I keep my work?

## Design for the Next Decision

- **Keep the primary action obvious.** Highlight Export new MIZ. Keep settings presets, aircraft profiles and external Lua visually secondary. Label each action by the result it produces.
- **Keep important choices visible.** A player should be able to find Mission map and Blue bullseye without opening each dropdown. Put advanced controls one level deeper and keep them searchable.
- **Explain scope before a click.** Use “Disable visible slots” for a filtered bulk edit. Show the zone names before deletion. Put optional detail in a tooltip and repeat critical exclusions in the relevant workflow.
- **Distinguish a preview, a pending edit and a saved file.** On a map, show the proposed marker, the Apply position action and the path to export. A successful export should clear the pending warning. Modified entries should still describe differences from the imported mission.
- **Keep the pilot oriented.** Pair map colors with shapes or labels. Use consistent symbols for friendly airfields and enemy spawns. Include units for distances, speeds and elevations. Preserve familiar DCS names such as CAP, SEAD and F10.
- **Offer a safe exit.** Allow cancellation before losing work. Keep the current session if saving fails. Use confirmation for consequential actions and immediate feedback for reversible ones.

## Check Each New Screen

1. At 1280 × 720, switch between the busiest pages and verify that the window stays put. Check for clipped values and unreachable actions at larger Windows text scales.
2. Navigate with Tab, Shift+Tab, Enter and Escape. Confirm that focus stays visible and that search takes the pilot to the chosen setting.
3. Try the default theme and a visually different theme. Check text, selected rows, keyboard focus and warning contrast. Verify that meaning survives without color.
4. Filter the list, apply an action and inspect the affected items. Test undo, cancellation and failed exports. Reopen a saved copy to check the result.

## References

- [Nielsen Norman Group, 10 usability heuristics](https://www.nngroup.com/articles/ten-usability-heuristics/) covers feedback, recognition and error prevention.
- [Xbox Accessibility Guideline 112](https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/112) covers predictable movement through game menus.
- [Xbox Accessibility Guideline 115](https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/115) covers error messages and destructive actions.
- [Microsoft Windows tooltips](https://learn.microsoft.com/en-us/windows/apps/develop/ui/controls/tooltips) explains which information belongs directly on screen.
