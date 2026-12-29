# Player effects

A rules game can bind hunger to a number it already uses, inflict periodic damage, assign an ability to **Act** and pay collection quests. Save the following as `effects.json` beside `numbers.json`, then restart the game. The editor includes the file when packaging a build profile. Removing it disables the system on the next launch.

This example uses the new project’s `ball_speed`. The balance values have no source. They make the changes easy to observe.

```json
{
  "health": 100,
  "hunger": {"initial": 1, "drain": 0.125, "below": 0.5, "number": "ball_speed", "multiplier": 0.5},
  "poison": {"every": 1, "duration": 3, "damage": 7},
  "ability": {
    "name": "Forage",
    "cost": {"item": "Seed", "count": 1},
    "cooldown": 3,
    "fill": 1,
    "gain": {"item": "Herb", "count": 1}
  },
  "stock": [
    {"item": "Seed", "count": 2},
    {"item": "Herb", "count": 2},
    {"item": "Coin", "count": 0}
  ],
  "quests": [
    {"title": "Herbalist", "collect": {"item": "Herb", "count": 3}, "reward": {"item": "Coin", "count": 5}}
  ]
}
```

Start a round and move. When food falls below half, the speed falls from 5 to 2.5 m/s. Poison takes 7 health at each of the first three seconds and stops at 79. Press Act (E or gamepad X by default). The player spends a Seed, fills the meter and gains a Herb. The two Herbs already carried count, so Herbalist pays five Coins. The next press works only after the cooldown. Neither waiting nor loading the round pays again.

## Table rules

Only positive `health` is required. Unknown keys and unknown item and rule names are errors. All times are seconds of play. The menu and a held clock pause the effects.

- `hunger` uses a food fraction from zero to one, initially full unless specified. Positive `drain` empties it per second. Below the positive threshold, one temporary multiplier from zero to less than one scales the named rule number. Reaching the threshold removes the penalty. Pick a number where a smaller value is valid. Reloading numbers uses the new base. The data on disk stays unchanged.
- `poison` begins at round start. The first tick occurs after `every`, then at each complete interval through `duration`. Both times and damage must be positive and at least one tick must fit. Health cannot fall below zero. The table sets no win or loss condition.
- `stock` declares every item name exactly once, including items that start at zero. Each count fits an inventory stack. Costs, gains, targets and rewards require positive counts.
- `ability` takes over Act while configured. A press costs the complete stack quantity and starts a positive cooldown. Give it a positive `fill` fraction with hunger, an item `gain`, or both. A failed press changes neither stock nor timer. The HUD shows the binding, price and availability.
- `quests` are nonrepeatable. Each has one possession objective. Starting stock, gains, costs and other rewards all update counts. Completion keeps the items and deposits the reward immediately. Titles identify paid quests across saves. Keep titles and item names stable.

The save carries the player's meter, health, remaining cooldown, inventory and paid titles. Poison follows the saved round clock. A round saved without the optional state starts with the configured stock and health on load. Changes to definitions take effect when restarting the program. Start a new round to play a changed balance from the beginning. The separate goal solver measures the authored rules without these effects.

## Engine API

For other hosts, decode `status_effects.Tables` and call `problem()` before play. Resolve `hunger.number` against the host's numbers. Use `status_effects.Poison` with `ticks(elapsed)` and `loss(before, now)` for every elapsed interval. Pass an actor's `timing.Cooldown` and an `interfaces.ItemOwner` for string keys to the ability's `try_use`. Apply the meter fill only on success. The rules game provides this integration, its own unlimited inventory, quest log and HUD. Open **Effects** in the editor to inspect the live rows.
