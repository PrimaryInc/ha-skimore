# Skimore user guide

## The card

- **Resort** drop-down at the top; the choice is remembered in your browser. **NO / EN** switches language.
- **Piste map**: tap to enlarge, tap again to zoom.
- **Live video** and **webcams** open in a popup.
- **Show closed** adds closed lifts and slopes to the lists.
- **Buy ski pass** opens the resort's own shop. No payment happens inside Home Assistant.

## Opening hours during the season

Checked every hour for the Skimore resorts:

- **Dated holiday lists** in a resort's news replace the calendar's hours.
- **Notices** that mention other hours or a closure show **Check opening hours** on the card.
- **Calendar changes** to an upcoming date raise a Home Assistant notification. This covers Strandafjellet too.

Reading free text is a best guess: it can miss a notice or flag one needlessly, and it cannot see
Facebook posts or signs.

## Sensors

For each resort: `sensor.skimore_<resort>_status`, `_lifts`, `_slopes` and `_message`.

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
