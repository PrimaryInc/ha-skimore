# Skimore for Home Assistant (DEV)

Unofficial. Reads Skimore's public pages for eight Skimore ski destinations and the partner resort Strandafjellet (via Fnugg): status, opening hours, lifts, slopes,
piste maps, webcams, weather, messages and guest pass prices. Buying a pass opens Skimore's own shop.

Install with HACS: add `https://github.com/PrimaryInc/ha-skimore` as a custom repository (type Integration),
download it, restart Home Assistant,
add the **Skimore (DEV)** integration, then use the card `custom:skimore-card-dev`.

Tests: `python3 -m pytest -q tests` (needs beautifulsoup4).

## Keeping opening hours right during the season

Checked every hour, for the Skimore destinations:

- **Dated holiday lists** in a resort's news (any month) replace the calendar's hours.
- **Notices** in news and messages that mention other hours or a closure show
  "Check opening hours" on the card. Also listed in the status sensor's `check_hours`.
- **Calendar changes** to an upcoming date raise a Home Assistant notification and the
  event `skimore_dev_hours_changed`. This one covers Strandafjellet too.

The text reading is a best guess: it can miss a notice or flag one needlessly, and it
cannot see Facebook posts or signs.

Not affiliated with Skimore. Test fixtures are excerpts of public pages, kept for testing the readers.
