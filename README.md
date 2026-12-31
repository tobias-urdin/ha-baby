# HA Baby

A Home Assistant integration that tracks baby feeds, diaper changes and naps.

- Pick the amount (mL) and type (breast milk or formula), then press **Log feed**.
- Log a wet, dirty or wet and dirty diaper with one press.
- When the baby wakes up, pick how long the nap was and press **Log nap**. The start is worked out
  for you.
- See when each last happened and how long ago, plus totals for the day.
- Graph feeds, diapers and naps per day, for as far back as you have logged.
- Made a mistake? **Undo last entry** removes the latest one. Press again to go further back.

Everything is stored locally in Home Assistant and survives restarts.

## Installation

Requires Home Assistant 2025.6 or newer.

### From a public GitHub repository

The Marketplace and HACS can only read public repositories.

- **Home Assistant 2026.11 or newer:** go to **Settings > Marketplace**, select **Add from link**
  and enter `https://github.com/tobias-urdin/ha-baby`. Connect your GitHub account if asked, then
  open **HA Baby** and select **Install**.
- **Older versions, with HACS:** add the same address as a custom repository of type *Integration*,
  then download **HA Baby**.

Publish a GitHub release for each version (matching `version` in `manifest.json`) so that updates
are offered.

### From a private repository or a local checkout

1. Install the **Terminal & SSH** app in Home Assistant. In its configuration, add your public SSH
   key under `authorized_keys`, set the SSH port to `22` under **Network**, and start it.
2. Run this from the root of your checkout. Run it again to update.

   ```sh
   COPYFILE_DISABLE=1 tar -C custom_components --exclude=__pycache__ -cf - ha_baby |
     ssh root@homeassistant.local 'mkdir -p /config/custom_components &&
       cd /config/custom_components && rm -rf ha_baby && tar -xf -'
   ```

### Then

Restart Home Assistant, then go to **Settings > Devices & services > Add integration**, choose
**HA Baby** and enter the baby's name. Add the integration again for each additional baby.

> Deleting a baby from Home Assistant also deletes its log.

## Entities

Entity IDs start with the name you entered, for example `sensor.alice_last_feed`.

| Entity | Description |
| --- | --- |
| `number.*_feed_amount` | Amount for the next feed, 5–500 mL in steps of 5 |
| `select.*_feed_type` | Type of the next feed: `breastmilk` or `formula` |
| `button.*_log_feed` | Log a feed with the selected amount and type |
| `button.*_log_wet_diaper` | Log a wet diaper |
| `button.*_log_dirty_diaper` | Log a dirty diaper |
| `button.*_log_wet_and_dirty_diaper` | Log a diaper that was both |
| `number.*_nap_duration` | Length of the nap to log, 5–480 minutes in steps of 5 |
| `button.*_log_nap` | Log a nap of the selected length that ended just now |
| `button.*_undo_last_entry` | Remove the most recently logged entry |
| `sensor.*_last_feed` | Time of the last feed |
| `sensor.*_time_since_last_feed` | Hours since the last feed |
| `sensor.*_last_feed_amount` | Amount of the last feed |
| `sensor.*_last_feed_type` | Type of the last feed |
| `sensor.*_last_diaper_change` | Time of the last diaper change |
| `sensor.*_last_diaper_type` | Type of the last diaper: `wet`, `dirty` or `both` |
| `sensor.*_time_since_last_diaper_change` | Hours since the last diaper change |
| `sensor.*_last_nap_start` | Time the last nap started |
| `sensor.*_last_nap_end` | Time the last nap ended |
| `sensor.*_last_nap_duration` | Length of the last nap, in hours |
| `sensor.*_time_since_last_nap` | Hours since the last nap ended |
| `sensor.*_amount_today` | Total amount fed today |
| `sensor.*_breast_milk_today` | Breast milk fed today |
| `sensor.*_formula_today` | Formula fed today |
| `sensor.*_feeds_today` | Number of feeds today |
| `sensor.*_diaper_changes_today` | Number of diaper changes today |
| `sensor.*_wet_diapers_today` | Wet diapers today, including those that were both |
| `sensor.*_dirty_diapers_today` | Dirty diapers today, including those that were both |
| `sensor.*_naps_today` | Number of naps today |
| `sensor.*_nap_time_today` | Total length of today's naps, in hours |

"Today" starts at midnight in Home Assistant's time zone. A nap that crosses midnight counts in full
on the day it ended.

## Dashboard

Add a section to a dashboard, edit it in YAML and paste this. Replace `alice` with your baby's name.
The log buttons show how long ago they were last pressed, so you can see that a press worked.

```yaml
type: grid
cards:
  - type: heading
    heading: Alice
    icon: mdi:baby-face-outline
  - type: tile
    entity: sensor.alice_time_since_last_feed
    name: Since last feed
  - type: tile
    entity: sensor.alice_time_since_last_diaper_change
    name: Since last diaper
  - type: tile
    entity: sensor.alice_time_since_last_nap
    name: Since last nap
  - type: tile
    entity: sensor.alice_nap_time_today
    name: Nap time today
  - type: tile
    entity: number.alice_feed_amount
    name: Amount
    features:
      - type: numeric-input
        style: buttons
    grid_options:
      columns: full
  - type: tile
    entity: select.alice_feed_type
    name: Type
    features:
      - type: select-options
    grid_options:
      columns: full
  - type: tile
    entity: button.alice_log_feed
    name: Log feed
    vertical: true
    tap_action:
      action: perform-action
      perform_action: button.press
      target:
        entity_id: button.alice_log_feed
    grid_options:
      columns: full
      rows: 2
  - type: tile
    entity: button.alice_log_wet_diaper
    name: Wet
    vertical: true
    tap_action:
      action: perform-action
      perform_action: button.press
      target:
        entity_id: button.alice_log_wet_diaper
    grid_options:
      columns: 4
      rows: 2
  - type: tile
    entity: button.alice_log_dirty_diaper
    name: Dirty
    vertical: true
    tap_action:
      action: perform-action
      perform_action: button.press
      target:
        entity_id: button.alice_log_dirty_diaper
    grid_options:
      columns: 4
      rows: 2
  - type: tile
    entity: button.alice_log_wet_and_dirty_diaper
    name: Both
    vertical: true
    tap_action:
      action: perform-action
      perform_action: button.press
      target:
        entity_id: button.alice_log_wet_and_dirty_diaper
    grid_options:
      columns: 4
      rows: 2
  - type: tile
    entity: number.alice_nap_duration
    name: Nap duration
    features:
      - type: numeric-input
        style: buttons
    grid_options:
      columns: full
  - type: tile
    entity: button.alice_log_nap
    name: Log nap
    vertical: true
    tap_action:
      action: perform-action
      perform_action: button.press
      target:
        entity_id: button.alice_log_nap
    grid_options:
      columns: full
      rows: 2
  - type: entities
    entities:
      - entity: sensor.alice_last_feed
        name: Last feed
        format: time
      - entity: sensor.alice_last_feed_amount
        name: Last feed amount
      - entity: sensor.alice_last_feed_type
        name: Last feed type
      - entity: sensor.alice_last_diaper_change
        name: Last diaper change
        format: time
      - entity: sensor.alice_last_diaper_type
        name: Last diaper type
      - entity: sensor.alice_last_nap_start
        name: Last nap start
        format: time
      - entity: sensor.alice_last_nap_duration
        name: Last nap duration
      - entity: sensor.alice_amount_today
        name: Amount today
      - entity: sensor.alice_feeds_today
        name: Feeds today
      - entity: sensor.alice_diaper_changes_today
        name: Diaper changes today
      - entity: sensor.alice_naps_today
        name: Naps today
      - entity: button.alice_undo_last_entry
        name: Undo last entry
```

## Graphs

Add another section with this YAML for daily graphs of the last two weeks.

```yaml
type: grid
cards:
  - type: statistics-graph
    title: Milk per day
    chart_type: bar-stack
    period: day
    days_to_show: 14
    stat_types:
      - change
    entities:
      - entity: sensor.alice_breast_milk_today
        name: Breast milk
      - entity: sensor.alice_formula_today
        name: Formula
  - type: statistics-graph
    title: Diapers per day
    chart_type: bar
    period: day
    days_to_show: 14
    stat_types:
      - change
    entities:
      - entity: sensor.alice_wet_diapers_today
        name: Wet
      - entity: sensor.alice_dirty_diapers_today
        name: Dirty
  - type: statistics-graph
    title: Feeds per day
    chart_type: bar
    period: day
    days_to_show: 14
    stat_types:
      - change
    entities:
      - entity: sensor.alice_feeds_today
        name: Feeds
  - type: statistics-graph
    title: Nap time per day
    chart_type: bar
    period: day
    days_to_show: 14
    stat_types:
      - change
    entities:
      - entity: sensor.alice_nap_time_today
        name: Nap time
  - type: statistics-graph
    title: Naps per day
    chart_type: bar
    period: day
    days_to_show: 14
    stat_types:
      - change
    entities:
      - entity: sensor.alice_naps_today
        name: Naps
  - type: history-graph
    title: Time between feeds
    hours_to_show: 48
    entities:
      - entity: sensor.alice_time_since_last_feed
        name: Since last feed
```

- The daily graphs use Home Assistant's long-term statistics, which are never deleted. The first
  bar appears within an hour of installing.
- "Time between feeds" rises until the next feed, so each peak is one gap. It uses the regular
  history, which Home Assistant keeps for 10 days by default.
- A graph counts an entry on the day it was logged. If you use `time` to log something for an
  earlier day, the log is right but that day's bar does not change.

## Actions

Use these in automations, scripts, NFC tags or physical buttons.

| Action | Fields (all optional) |
| --- | --- |
| `ha_baby.log_feed` | `amount`, `feed_type`, `time`, `config_entry_id` |
| `ha_baby.log_diaper_change` | `diaper_type`, `time`, `config_entry_id` |
| `ha_baby.log_nap` | `duration` (minutes), `time`, `config_entry_id` |
| `ha_baby.undo_last_entry` | `config_entry_id` |

`amount`, `feed_type` and `duration` default to what is selected in the entities, and `time` defaults
to now. Set `time` to log something you forgot. For a nap, `time` is when it ended. `config_entry_id` chooses the baby and is only needed when
more than one is set up.

```yaml
action: ha_baby.log_feed
data:
  amount: 120
  feed_type: formula
  time: "2026-01-31 03:15:00"
```

### Example: remind me after three hours

```yaml
triggers:
  - trigger: numeric_state
    entity_id: sensor.alice_time_since_last_feed
    above: 3
actions:
  - action: notify.notify
    data:
      message: It has been over three hours since Alice's last feed.
```

## Development

```sh
uv venv --python 3.14
uv pip install -r requirements_test.txt
.venv/bin/pytest
```
