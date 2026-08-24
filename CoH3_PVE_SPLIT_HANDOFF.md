# CoH3 PvE Economy split-project handoff

Build has intentionally not been run. Open and build both projects in Essence Editor.

## Projects

- Game Mode: `E:\daima\CoH3\PVE_MINI_GAME_MODE\PVE_MINI_GAME_MODE.coh3mod`
- Tuning Pack: `E:\daima\CoH3\PVE_MINI_TUNING\PVE_MINI_TUNING.coh3mod`

The Game Mode RDO points at Tuning Pack GUID
`6d2c757d-3a31-4c30-8483-17fc666b40d9`. If the built Game Mode does not
automatically activate that pack in the lobby, select the Tuning Pack manually.

## Game Mode behavior

- Population cap: 200
- Starting resources: 3500 manpower, 1200 munitions, 800 fuel
- Starting Battlegroup/Commander points: 24
- Manpower, munitions, and fuel income: x2
- Adds the stock partisan infantry-withdraw command to all four faction HQs
- Infantry withdrawal immediately refunds 50% of the surviving fraction of the
  squad's current blueprint cost

## Tuning Pack behavior

- Every normal non-campaign infantry entity costs exactly 1 population. Stock
  zero-pop medics, dummy crews, and emplacement-internal helpers remain at 0.
- Flat squad population additions are set to 0 for infantry and team-weapon
  squads. Therefore normal squads cost exactly their current model count:
  six models = 6 population, one sniper = 1 population, and so on.
- The German 105mm emplacement squad and five scripted squad-size variants also
  have their fixed squad population additions cleared.
- Vehicle population is `floor(original * 0.5)`, with a minimum of 1. This
  applies equally to human players and AI.
- Mobile team-weapon entities cost 0 population. Their crews still cost exactly
  1 population per model, towing vehicles use the vehicle half-population rule,
  and resource costs are unchanged.
- Defensive buildings and emplacements use `floor(original * 0.5)`, with a
  minimum of 1. Their resource costs are not changed. Automatic base-defense
  entities are excluded.
- 39 purchased non-production structures/emplacements receive Relic's stock
  `salvage_emplacement_common` ability (75% refund shown by the stock tooltip).
- Automatic starting base-defense entities and faction production buildings do
  not receive building salvage, avoiding free-refund and production-loss traps.
- 13 additional non-HQ production buildings receive the British stock
  `withdraw_and_refit_tanks_uk` command. The British Armoured Platoon already
  has this command in stock data.

## Static validation already completed

- 542 generated Attribute XML overrides all parse successfully.
- 146 infantry entity-population files checked, preserving explicit stock-zero
  auxiliary entities while setting normal models to 1.
- 90 infantry/team-weapon squad-extra files checked at 0.
- 221 vehicle files checked against `floor(original * 0.5)`. Validation resolves
  the complete `parent_pbg` chain, so vehicles such as the US M3 half-track
  whose stock population exists only in a parent template are also covered.
- The unused Marmon-Herrington and Panzer I command-vehicle blueprints are
  excluded because their stock weapon references do not exist and neither has
  a normal multiplayer production entry.
- Mobile team-weapon entity population checked at an explicit 0 in every
  variant, including variants that previously inherited stock population.
- Defensive-structure population overrides checked against
  `floor(original * 0.5)`, minimum 1.
- 39 building-salvage and 13 added vehicle-withdraw buildings found.
- No HQ blueprint is overridden by the Tuning Pack.
- 43 known broken stock references are removed from 13 generated override
  files. This includes the two `Priest` `alternate_sua` fields plus the 41
  nonexistent instance references reported by Essence Editor for the 222,
  Priest, US 105mm howitzer, Rangers, towed 88mm halftrack, Canadian heavy
  infantry, and affected German infantry squads.
- The validator rejects regenerated output if any of those known broken
  instance-reference values return.

Re-run the generator and validator if stock Reference Attributes are updated:

```powershell
$env:UV_CACHE_DIR='E:\daima\CoH3\.tmp\uv-cache-coh3'
uv run --no-project E:\daima\CoH3\tools\generate_pve_tuning.py
uv run --no-project E:\daima\CoH3\tools\validate_pve_tuning.py
```

## Required in-game test

1. Start a standard-resource PvE/Skirmish match with the custom Game Mode and
   Tuning Pack active.
2. Confirm 200 cap, 3500/1200/800 resources, 24 Battlegroup points, and x2 income.
3. Check representative infantry: Riflemen = live model count, Rangers = live
   model count, sniper = 1, and a team weapon = live crew count.
4. Check representative vehicles against the expected 50% reduction.
5. Select the HQ, withdraw a full and a depleted infantry squad, and verify the
   squad leaves the battlefield and the immediate refund is sensible.
6. Build one defensive emplacement/structure, wait until out of combat, use its
   salvage command, and verify removal plus refund.
7. From each faction, select a vehicle-producing building, target a vehicle with
   Withdraw and Refit, and verify eligibility, removal, population release, and
   refund. This cross-faction reuse is the highest-risk runtime item.
