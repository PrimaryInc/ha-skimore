# Skimore

**Opening hours, lifts, slopes and piste maps for Skimore's destinations in Home Assistant.**

A Home Assistant integration with its own card, reading [skimore.no](https://www.skimore.no) and, for
Strandafjellet, [Fnugg](https://fnugg.no). Unofficial and not affiliated with Skimore.

- 🎿 Eight Skimore resorts and the partner resort Strandafjellet
- 🧗 The HUT climbing halls, Høyt & Lavt Vestfold and the sled rental
- 🚡 Which lifts and slopes are open
- 🗺️ Piste maps, webcams and live video in a popup
- 🕒 Opening hours, with holiday hours from each resort's own notices
- ⚠️ "Check opening hours" when a notice disagrees with the calendar
- 🔔 A notification when a resort changes its calendar
- 🎟️ Prices, and a button to Skimore's own shop
- 🇬🇧 🇳🇴 English and Norwegian

**[Read the user guide →](docs/GUIDE.md)**

*På norsk: Åpningstider, heiser, løyper og løypekart for Skimores skianlegg.*

## Install

1. In Home Assistant open **Settings → Marketplace** (HACS before 2026.11), choose **Custom repositories**,
   and add `https://github.com/PrimaryInc/ha-skimore` with type **Integration**.
2. Download **Skimore** and restart Home Assistant.
3. Add **Skimore** under **Settings → Devices & services** and pick your resorts.

Then add the card to a dashboard. It is registered by the integration, so no dashboard resource is needed.

```yaml
type: custom:skimore-card
# default_destination: oslo
# language: en   # or nb
```

## Development

```bash
python -m pytest tests          # needs beautifulsoup4
python3 dev/deploy_dev.py       # separate "skimore_dev" copy on a mounted config share
```

Test fixtures are excerpts of public pages, kept for testing the readers.
