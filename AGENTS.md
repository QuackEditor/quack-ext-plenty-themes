# Working on Plenty Themes

This is a data-only Quack extension. Keep the stable theme keys in `quack.json` so updates preserve users’ selections. Quack adds the pack name to each picker label.

Edit the metadata directly in `quack.json`. To change names, colors or credits, edit `tools/import_themes.py`, or `tools/retro_themes.json` for the retro themes, and regenerate the themes and `CREDITS.md` with Python 3.10 or later. Use the source revision linked in the README.

```sh
python3 tools/import_themes.py ../plenty-themes
quack-ext check . --json
quack-ext test . --json
```

Use Quack 0.41.0 or later. Refresh the generated SDK files with `quack-ext types .`. Check the pack in Settings → Appearance → Installed themes and update the screenshots if the colors change.
