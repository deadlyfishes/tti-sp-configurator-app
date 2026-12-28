# Development

## Running and Building From Source

For interface changes, see the [design principles and test checklist](ui-principles.md).

Double-click **`run.bat`** on Windows to start the local Configurator. Run checks code, assets, bundled data, references and manuals against the last successful build. It builds automatically the first time, after relevant changes or if a required file is missing. When everything is current it opens the EXE directly, skipping pip and PyInstaller. The check works even when two branches have the same version number.

Use Python 3.12 and .NET Framework 4.8 on Windows. Close the packaged app before rebuilding. Use `run.bat --source` to run `app.py` directly. To run tests, install the requirements and `lupa`, then run `python -m unittest discover -s tests -v`.

Double-click **`build.bat`** to force a fresh package without launching the app. Both scripts verify the package in a temporary folder before replacing the generated files in `build/TTI-Mission-Configurator/`. Run recognizes a successful manual build.

The small `build/TTI-Mission-Configurator-Launcher.exe` always installs the latest public GitHub release. For unpublished builds, share **`build/TTI-Mission-Configurator-Windows.zip`** with testers. They can extract the entire folder and run `TTI-Mission-Configurator.exe` without installing Python. Keep the executable, `Documentation` and `tti_configurator_data` together. GitHub Actions also builds the app on Windows and runs the tests. This is an unsigned development build.

### Publishing an Update

Source data packs, the store catalogue and the version manifest live in `data/`. Build and update tools live in `scripts/`. The app uses `assets/` for runtime images. Archived screenshots live in `docs/assets/screenshots/`. Use `run.bat` or `build.bat` from the root as before. Installed data packs keep their existing paths.

1. Set the same numeric version in `tti/compatibility.py` and `data/versions.json`.

2. Build with `build.bat` or download the successful Windows workflow artifact. Test the ZIP. Keep the executable, Documentation and complete data folder together.

3. Create a full GitHub release with a matching tag. Attach the verified launcher and portable ZIP. Use `scripts/legacy_package.py` if you also need the compatibility ZIP for older updaters.

4. Clients use only GitHub's `/releases/latest`. Commits, standalone tags, drafts, prereleases, source archives and Actions artifacts never initiate updates. The regular Windows build does not publish a release. A missing or unverified Windows asset disables installation. Do not reuse a version to replace a released build.

## Mission Compatibility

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
