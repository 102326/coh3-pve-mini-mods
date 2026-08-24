# Custom Lobby Resource Options Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add five independently selectable, Simplified-Chinese-localized economy dropdowns to the CoH3 PvE Mini Game Mode.

**Architecture:** Define one featured `pve_economy` option section in the Win Condition RDO and represent every setting as an enumeration. Read the selected enumeration keys once during SCAR initialization with `Setup_GetWinConditionOptions`, map only approved keys to numeric values, and fall back to the declared defaults when data is absent or invalid.

**Tech Stack:** CoH3 Essence Editor RDO serialization, CoH3 SCAR/Lua, LocDB metadata, UTF-8 Simplified Chinese CSV, Python 3 standard-library static validation.

## Global Constraints

- Work only on branch `0824-test-custom-resource-options`; never overwrite or force-push `main` or `master`.
- Modify only `PVE_MINI_GAME_MODE`, the new validator, and relevant documentation; do not change `PVE_MINI_TUNING` or its generators.
- Provide Simplified Chinese labels for the option section, every dropdown, and every selectable value; English-only lobby labels are unacceptable.
- Apply every selected value equally to human players and AI players.
- Keep population cap fixed at 200.
- Keep the Tuning Pack GUID `6d2c757d-3a31-4c30-8483-17fc666b40d9` unchanged.
- Preserve infantry withdrawal refunds, building salvage, vehicle withdrawal, and Tuning Pack population behavior.

---

## File Map

- Modify `PVE_MINI_GAME_MODE/assets/scar/winconditions/PVE_MINI_GAME_MODE.rdo`: declare the lobby option section, five enumeration dropdowns, choices, defaults, and localization references.
- Modify `PVE_MINI_GAME_MODE/assets/scar/winconditions/PVE_MINI_GAME_MODE.scar`: load, validate, map, and apply lobby selections.
- Modify `PVE_MINI_GAME_MODE/assets/locdb/PVE_MINI_GAME_MODE_zh-hans.csv`: supply all Simplified Chinese labels.
- Keep `PVE_MINI_GAME_MODE/assets/locdb/PVE_MINI_GAME_MODE.locdb` unchanged: retain and validate the existing `zh-Hans` locale declaration.
- Create `tools/validate_game_mode_options.py`: provide repeatable repository-local static validation that does not require Reference Attributes.
- Modify `README.md`: document the five configurable lobby settings and their defaults.

### Task 1: Add a failing static validator

**Files:**
- Create: `tools/validate_game_mode_options.py`

**Interfaces:**
- Consumes: the RDO, SCAR, LocDB, and `PVE_MINI_GAME_MODE_zh-hans.csv` files.
- Produces: a zero exit status and `PASS: custom lobby economy options` only when the approved schema, defaults, option mappings, and Chinese labels are present.

- [ ] **Step 1: Create the validator with the approved contract**

Define these exact option keys, enumeration item keys, defaults, numeric values, and required Chinese labels:

```python
EXPECTED_OPTIONS = {
    "starting_manpower": {
        "default": "manpower_3500",
        "values": {
            "manpower_1500": 1500,
            "manpower_2500": 2500,
            "manpower_3500": 3500,
            "manpower_5000": 5000,
            "manpower_7500": 7500,
            "manpower_9999": 9999,
        },
        "label": "初始人力",
    },
    "starting_munitions": {
        "default": "munitions_1600",
        "values": {
            "munitions_1200": 1200,
            "munitions_1600": 1600,
            "munitions_2500": 2500,
            "munitions_4000": 4000,
            "munitions_6000": 6000,
            "munitions_9999": 9999,
        },
        "label": "初始弹药",
    },
    "starting_fuel": {
        "default": "fuel_1600",
        "values": {
            "fuel_800": 800,
            "fuel_1200": 1200,
            "fuel_1600": 1600,
            "fuel_2500": 2500,
            "fuel_4000": 4000,
            "fuel_9999": 9999,
        },
        "label": "初始油料",
    },
    "income_multiplier": {
        "default": "income_2",
        "values": {
            "income_1": 1.0,
            "income_1_5": 1.5,
            "income_2": 2.0,
            "income_3": 3.0,
            "income_5": 5.0,
        },
        "label": "资源收入倍率",
    },
    "starting_command_points": {
        "default": "command_24",
        "values": {
            "command_0": 0,
            "command_12": 12,
            "command_24": 24,
            "command_32": 32,
        },
        "label": "初始战斗群技能点",
    },
}
```

The validator must parse the RDO with `xml.etree.ElementTree`, find exactly one `WinCondition::OptionSectionUIDescriptor` whose `m_key` is `pve_economy`, and find exactly five `WinCondition::EnumerationOptionUIDescriptor` objects. For every option, collect its `m_key`, child `OptionEnumItemUIDescriptor` keys, and the single item with `m_isDefaultValue="true"`; compare them to `EXPECTED_OPTIONS`.

Parse the CSV with `csv.DictReader(encoding="utf-8-sig")`. Require all five labels, section label `PvE 经济设置`, every numeric choice, `倍` for multiplier choices, and `点` for Battlegroup choices. Parse the LocDB and require locale name `zh-Hans`.

Read the SCAR as UTF-8 and require `Setup_GetWinConditionOptions`,
`Options_GetOption`, `enum_value`, `enum_items`, all five option keys, and every
enumeration key. Require that the RDO still contains the Tuning Pack GUID and
that the SCAR still contains `PVE_POPCAP = 200`.

- [ ] **Step 2: Run the validator and confirm it fails against the empty option section**

Run:

```bash
python3 tools/validate_game_mode_options.py
```

Expected: nonzero exit status with a message stating that the `pve_economy` section or five enumeration options are missing.

- [ ] **Step 3: Commit the failing validator**

```bash
git add tools/validate_game_mode_options.py
git commit -m "test: define custom lobby option contract"
```

### Task 2: Add the RDO dropdown schema and Simplified Chinese localization

**Files:**
- Modify: `PVE_MINI_GAME_MODE/assets/scar/winconditions/PVE_MINI_GAME_MODE.rdo`
- Modify: `PVE_MINI_GAME_MODE/assets/locdb/PVE_MINI_GAME_MODE_zh-hans.csv`

**Interfaces:**
- Consumes: the exact keys and choices declared by `EXPECTED_OPTIONS`.
- Produces: `options.pve_economy.<option_key>` enumeration selections for SCAR and complete `zh-Hans` lobby labels.

- [ ] **Step 1: Replace the empty RDO option section with one featured section**

Use the existing `WinCondition::OptionsUIDescriptor` object and replace:

```xml
<DataProperty Name="m_optionSections" Type="Object"/>
```

with one `WinCondition::OptionSectionUIDescriptor` having:

```xml
<DataProperty Name="m_featured" Type="Bool" Value="true"/>
<DataProperty Name="m_key" Type="String" Value="pve_economy"/>
```

Its `m_options` property must reference five `WinCondition::EnumerationOptionUIDescriptor` objects in this order:

```text
starting_manpower
starting_munitions
starting_fuel
income_multiplier
starting_command_points
```

Each enumeration object must include `#BaseTypes` with value
`WinCondition::OptionUIDescriptor#0|`, its concrete approved `m_key`, an
`m_enumItems` object containing the exact choices from `EXPECTED_OPTIONS`, an
empty localized `m_feSummaryName`, an empty localized
`m_feDescriptionTooltip`, and a localized `m_feName` using its assigned CSV ID.

Every enum item must contain its approved internal key, a localized `m_feName`, exactly one correct `m_isDefaultValue="true"` per dropdown, and `m_devOnly="false"`. Use unique unsigned 64-bit IDs for every new `DataObject` and reference each object with a matching `DataValue`. For localized strings, preserve the Game Mode GUID parts already used by the existing RDO:

```xml
<DataProperty Name="m_modPart2" Type="UInt32" Value="4114182841"/>
<DataProperty Name="m_modPart3" Type="UInt32" Value="841607499"/>
<DataProperty Name="m_modPart0" Type="UInt32" Value="358956498"/>
<DataProperty Name="m_modPart1" Type="UInt32" Value="1318114601"/>
```

Assign CSV localization IDs consecutively from 3:

```text
3  PvE 经济设置
4  初始人力
5-10  1500 人力, 2500 人力, 3500 人力, 5000 人力, 7500 人力, 9999 人力
11  初始弹药
12-17  1200 弹药, 1600 弹药, 2500 弹药, 4000 弹药, 6000 弹药, 9999 弹药
18  初始油料
19-24  800 油料, 1200 油料, 1600 油料, 2500 油料, 4000 油料, 9999 油料
25  资源收入倍率
26-30  1 倍, 1.5 倍, 2 倍, 3 倍, 5 倍
31  初始战斗群技能点
32-35  0 点, 12 点, 24 点, 32 点
```

- [ ] **Step 2: Parse the RDO and LocDB and run the validator**

Run:

```bash
xmllint --noout \
  PVE_MINI_GAME_MODE/assets/scar/winconditions/PVE_MINI_GAME_MODE.rdo \
  PVE_MINI_GAME_MODE/assets/locdb/PVE_MINI_GAME_MODE.locdb
python3 tools/validate_game_mode_options.py
```

Expected: XML parsing succeeds; the validator still fails only because the SCAR option loader and mappings do not exist yet. It must not report missing Chinese labels, wrong defaults, missing choices, or a wrong Tuning Pack GUID.

- [ ] **Step 3: Commit the lobby schema and localization**

```bash
git add \
  PVE_MINI_GAME_MODE/assets/scar/winconditions/PVE_MINI_GAME_MODE.rdo \
  PVE_MINI_GAME_MODE/assets/locdb/PVE_MINI_GAME_MODE_zh-hans.csv
git commit -m "feat: add localized economy lobby dropdowns"
```

### Task 3: Read and apply lobby selections in SCAR

**Files:**
- Modify: `PVE_MINI_GAME_MODE/assets/scar/winconditions/PVE_MINI_GAME_MODE.scar`

**Interfaces:**
- Consumes: the five enumeration tables found by `Options_GetOption` after `Setup_GetWinConditionOptions` populates the Win Condition options table.
- Produces: numeric `g_PvEManpower`, `g_PvEMunitions`, `g_PvEFuel`, `g_PvEIncomeMultiplier`, and `g_PvECommanderPoints` values used by existing setup functions.

- [ ] **Step 1: Replace fixed economy constants with defaults, maps, and mutable selected values**

Keep `PVE_POPCAP = 200`, withdrawal constants, and ability constants unchanged. Add these exact maps:

```lua
local PVE_OPTION_VALUES = {
    starting_manpower = {
        manpower_1500 = 1500,
        manpower_2500 = 2500,
        manpower_3500 = 3500,
        manpower_5000 = 5000,
        manpower_7500 = 7500,
        manpower_9999 = 9999,
    },
    starting_munitions = {
        munitions_1200 = 1200,
        munitions_1600 = 1600,
        munitions_2500 = 2500,
        munitions_4000 = 4000,
        munitions_6000 = 6000,
        munitions_9999 = 9999,
    },
    starting_fuel = {
        fuel_800 = 800,
        fuel_1200 = 1200,
        fuel_1600 = 1600,
        fuel_2500 = 2500,
        fuel_4000 = 4000,
        fuel_9999 = 9999,
    },
    income_multiplier = {
        income_1 = 1.0,
        income_1_5 = 1.5,
        income_2 = 2.0,
        income_3 = 3.0,
        income_5 = 5.0,
    },
    starting_command_points = {
        command_0 = 0,
        command_12 = 12,
        command_24 = 24,
        command_32 = 32,
    },
}

local g_PvEManpower = 3500
local g_PvEMunitions = 1600
local g_PvEFuel = 1600
local g_PvEIncomeMultiplier = 2.0
local g_PvECommanderPoints = 24
```

- [ ] **Step 2: Add defensive option loading**

Add these functions before the income and starting-value functions:

```lua
local function PvEEconomy_GetOptionValue(options, option_key, fallback)
    local option = Options_GetOption(options, option_key)
    if scartype(option) ~= ST_TABLE or option.enum_items == nil then
        return fallback
    end

    for enum_key, value in pairs(PVE_OPTION_VALUES[option_key]) do
        if option.enum_value == option.enum_items[enum_key] then
            return value
        end
    end

    return fallback
end

local function PvEEconomy_LoadLobbyOptions()
    local options = {}
    Setup_GetWinConditionOptions(options)

    g_PvEManpower = PvEEconomy_GetOptionValue(options, "starting_manpower", 3500)
    g_PvEMunitions = PvEEconomy_GetOptionValue(options, "starting_munitions", 1600)
    g_PvEFuel = PvEEconomy_GetOptionValue(options, "starting_fuel", 1600)
    g_PvEIncomeMultiplier = PvEEconomy_GetOptionValue(options, "income_multiplier", 2.0)
    g_PvECommanderPoints = PvEEconomy_GetOptionValue(options, "starting_command_points", 24)
end
```

Call `PvEEconomy_LoadLobbyOptions()` first in `PvEEconomy_OnInit`, before `PvEEconomy_ApplyIncomeModifiers()`.

- [ ] **Step 3: Apply the selected values**

Replace the fixed income constant passed to all three `Modify_PlayerResourceRate` calls with `g_PvEIncomeMultiplier`. Replace fixed starting resource and command-point constants in `PvEEconomy_SetStartingValues` with:

```lua
Player_SetResource(player, RT_Manpower, g_PvEManpower)
Player_SetResource(player, RT_Munition, g_PvEMunitions)
Player_SetResource(player, RT_Fuel, g_PvEFuel)
Player_SetResource(player, RT_Command, g_PvECommanderPoints)
```

- [ ] **Step 4: Run the complete static validator**

Run:

```bash
python3 tools/validate_game_mode_options.py
```

Expected:

```text
PASS: custom lobby economy options
```

- [ ] **Step 5: Commit SCAR behavior**

```bash
git add PVE_MINI_GAME_MODE/assets/scar/winconditions/PVE_MINI_GAME_MODE.scar
git commit -m "feat: apply selected lobby economy values"
```

### Task 4: Document and verify the completed feature

**Files:**
- Modify: `README.md`
- Verify: all files changed since `origin/main`

**Interfaces:**
- Consumes: the completed lobby option feature.
- Produces: user-facing build instructions, static evidence, and a clean test-branch delivery.

- [ ] **Step 1: Document the lobby options in README**

Add a `## Lobby Options` section after `## Projects` stating that all settings affect humans and AI, listing the five dropdowns and their defaults, and noting that population cap remains fixed at 200.

- [ ] **Step 2: Run final static verification**

Run:

```bash
python3 tools/validate_game_mode_options.py
xmllint --noout \
  PVE_MINI_GAME_MODE/PVE_MINI_GAME_MODE.coh3mod \
  PVE_MINI_GAME_MODE/assets/_default.burnproj \
  PVE_MINI_GAME_MODE/assets/mod.rdo \
  PVE_MINI_GAME_MODE/assets/scar/winconditions/PVE_MINI_GAME_MODE.rdo \
  PVE_MINI_GAME_MODE/assets/locdb/PVE_MINI_GAME_MODE.locdb
git diff --check origin/main...HEAD
git diff --quiet origin/main...HEAD -- PVE_MINI_TUNING
```

Expected: validator prints `PASS`; all XML-formatted files parse; diff check succeeds; Tuning Pack diff command exits zero.

- [ ] **Step 3: Review the exact delivery diff**

Run:

```bash
git diff --stat origin/main...HEAD
git diff origin/main...HEAD -- \
  PVE_MINI_GAME_MODE/assets/scar/winconditions/PVE_MINI_GAME_MODE.scar \
  PVE_MINI_GAME_MODE/assets/scar/winconditions/PVE_MINI_GAME_MODE.rdo \
  PVE_MINI_GAME_MODE/assets/locdb/PVE_MINI_GAME_MODE_zh-hans.csv \
  README.md \
  tools/validate_game_mode_options.py
```

Expected: only approved Game Mode behavior, Simplified Chinese localization, validation, and documentation changes appear.

- [ ] **Step 4: Commit documentation**

```bash
git add README.md
git commit -m "docs: describe custom lobby economy settings"
```

- [ ] **Step 5: Push only the test branch**

```bash
git push -u origin 0824-test-custom-resource-options
```

Expected: GitHub creates or updates only `origin/0824-test-custom-resource-options`; `origin/main` and `origin/master` remain untouched.

### Task 5: Essence Editor and in-game acceptance

**Files:**
- No source changes unless testing exposes a defect.

**Interfaces:**
- Consumes: the pushed test branch built on a Windows machine with CoH3 Essence Editor.
- Produces: runtime acceptance evidence for the lobby UI and applied economy values.

- [ ] **Step 1: Build both projects in Essence Editor**

Open and build `PVE_MINI_TUNING/PVE_MINI_TUNING.coh3mod`, then open and build `PVE_MINI_GAME_MODE/PVE_MINI_GAME_MODE.coh3mod`. Expected: no build errors and both `.sga` outputs are produced locally.

- [ ] **Step 2: Verify Simplified Chinese lobby rendering**

Open a custom PvE/Skirmish lobby in Simplified Chinese. Expected: section `PvE 经济设置`, all five Chinese dropdown names, and every choice label render without raw localization IDs or English-only text.

- [ ] **Step 3: Verify default values**

Start a match without changing the dropdowns. Expected for every human and AI player: 3500 manpower, 1600 munitions, 1600 fuel, 24 Battlegroup points, 2x income, and 200 population cap.

- [ ] **Step 4: Verify boundary selections**

Run minimum and maximum configurations. Expected: selected values match the lobby choices, including 9999 resource values, 1x and 5x income, and 0 and 32 Battlegroup points.

- [ ] **Step 5: Run regression checks**

Expected: infantry withdrawal and proportional refund, building salvage, vehicle withdrawal/refit, population discounts, and automatic Tuning Pack association still behave as in the previously accepted build.
