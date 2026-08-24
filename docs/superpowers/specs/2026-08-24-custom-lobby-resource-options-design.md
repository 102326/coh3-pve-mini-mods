# CoH3 PvE Mini Mods: Custom Lobby Resource Options

## Goal

Replace the Game Mode's fixed starting economy and population values with six
independent lobby dropdowns. The defaults retain the current manpower, income
multiplier, Battlegroup points, and population cap while changing munitions and
fuel to the user-approved 1600 values. The settings apply equally to human
players and AI players.

## Scope

Only the `PVE_MINI_GAME_MODE` project changes. The generated Attribute XML in
`PVE_MINI_TUNING` and all tuning-generation tools remain unchanged.

The Game Mode will expose these dropdowns:

| Setting | Choices | Default |
| --- | --- | --- |
| Starting manpower | 1500, 2500, 3500, 5000, 7500, 9999 | 3500 |
| Starting munitions | 1200, 1600, 2500, 4000, 6000, 9999 | 1600 |
| Starting fuel | 800, 1200, 1600, 2500, 4000, 9999 | 1600 |
| Resource income multiplier | 1x, 1.5x, 2x, 3x, 5x | 2x |
| Starting Battlegroup points | 0, 12, 24, 32 | 24 |
| Population cap | 100, 150, 200, 250, 300, 500 | 200 |

The income multiplier applies uniformly to manpower, munitions, and fuel.

## Architecture

The existing Win Condition RDO contains an empty
`WinCondition::OptionsUIDescriptor`. It will be populated with one option
section containing the six dropdowns. Each dropdown will use stable internal
option identifiers and localized user-facing labels.

The SCAR module will read the selected values through the standard CoH3 Game
Mode options mechanism. It will convert each selection to a numeric value
through a small, explicit lookup table. Keeping the mapping in one place makes
the accepted values auditable and prevents arbitrary or malformed lobby values
from being applied directly.

The selected income multiplier will be read before the one-shot income
modifiers are installed. Starting resources, Battlegroup points, and population
cap will be read before `PvEEconomy_SetStartingValues` applies them during the
module's `Start` callback.

## Defaults and Failure Handling

Every option has a fallback equal to its declared lobby default. If an option
is absent, unknown, or cannot be converted, the SCAR code will use the fallback
instead of failing match initialization.

The resulting default behavior is:

- 3500 starting manpower
- 1600 starting munitions
- 1600 starting fuel
- 2x income for manpower, munitions, and fuel
- 24 starting Battlegroup points
- 200 population cap

Infantry withdrawal refunds, building salvage, vehicle withdrawal, and all
Tuning Pack population-cost rules are outside this change. The Game Mode's
selected cap continues to be applied through `Player_SetPopCapOverride`.

## Localization

The Game Mode localization database and Simplified Chinese CSV will receive
labels for the option section, six dropdown names, and every choice. Existing
Game Mode names remain unchanged.

## Verification

Static verification must confirm:

1. All modified RDO, LocDB, project, and XML-formatted files parse successfully.
2. The SCAR file contains no remaining use of fixed economy constants where a
   lobby-selected value is required.
3. All six dropdowns contain exactly the approved choices and defaults.
4. The Tuning Pack tree is unchanged.
5. The Game Mode RDO still references Tuning Pack GUID
   `6d2c757d-3a31-4c30-8483-17fc666b40d9`.

Essence Editor and in-game verification must confirm:

1. All six dropdowns appear in a custom PvE/Skirmish lobby.
2. A match started without changing options uses the documented defaults.
3. Minimum, default, and maximum values initialize correctly.
4. The selected income multiplier affects all three resource incomes.
5. The chosen settings, including population cap, affect both human and AI
   players.
6. Existing withdrawal, refund, salvage, and population behavior still works.

## Delivery

Implementation will be committed and pushed only to branch
`0824-test-custom-resource-options`. The repository's `main` or `master` branch
must not be overwritten or force-pushed.
