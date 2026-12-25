# Skimore user guide

## The card

- **Resort** drop-down at the top, grouped into ski resorts, climbing and sled rental; the choice is remembered in your browser.
- **EN | NO** switches language.
- **Piste map**: tap to enlarge, tap again to zoom.
- **Live video** and **webcams** open in a popup.
- **Show closed** adds closed lifts and slopes to the lists.
- When a resort is closed, all its lifts and slopes show as closed, even if the source still lists some as open.
- Climbing and sled rental cards show hours, messages and prices, with a **Buy ticket** button.
- **Buy ski pass** opens the resort's own shop. No payment happens inside Home Assistant.

## Opening hours during the season

Checked every hour for the Skimore resorts:

- **Dated holiday lists** in a resort's news replace the calendar's hours.
- **Notices** that mention other hours or a closure show **Check opening hours** on the card.
- **Calendar changes** to an upcoming date raise a Home Assistant notification. This covers Strandafjellet too.

Reading free text is a best guess: it can miss a notice or flag one needlessly, and it cannot see
Facebook posts or signs.

## Sensors

For each ski resort: `sensor.skimore_<resort>_status`, `_lifts`, `_slopes` and `_message`. Climbing and sled
rental have `_status` and `_message` only.

## Phone alert when hours change

```yaml
triggers:
  - trigger: event
    event_type: skimore_hours_changed
actions:
  - action: notify.mobile_app_your_phone
    data:
      title: "Opening hours changed: {{ trigger.event.data.name }}"
      message: "{{ trigger.event.data.changes | length }} date(s) changed"
```

## Change which resorts you follow

**Settings → Devices & services → Skimore → Configure**.
