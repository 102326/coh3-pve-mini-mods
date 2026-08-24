# Configurable Population Cap Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a sixth Simplified Chinese lobby dropdown that selects a 100, 150, 200, 250, 300, or 500 population cap for every human and AI player.

**Architecture:** Extend the existing `pve_economy` enumeration section and its explicit SCAR option map. Read the selected value during the existing lobby-option initialization and pass it to the existing `Player_SetPopCapOverride` call, falling back to 200 for missing or malformed data.

**Tech Stack:** CoH3 Win Condition RDO XML, SCAR/Lua, UTF-8 CSV localization, Python 3 static validator.

## Global Constraints

- Work only on `0824-test-custom-resource-options`; never overwrite or force-push `main` or `master`.
- Modify only `PVE_MINI_GAME_MODE`, its validator, documentation, and this plan; keep `PVE_MINI_TUNING` unchanged.
- Population choices are exactly 100, 150, 200, 250, 300, and 500; default is 200.
- The selected cap applies to every human and AI player through the existing all-player loop.
- All lobby-facing population labels must have Simplified Chinese localization.

---

### Task 1: Extend the static contract before production files

**Files:**
- Modify: `tools/validate_game_mode_options.py`

**Interfaces:**
- Consumes: the existing `EXPECTED_OPTIONS` schema used by `validate_rdo` and `validate_scar`.
- Produces: a `population_cap` contract with enum keys `population_100` through `population_500`.

- [ ] **Step 1: Write the failing contract**

Add this entry to `EXPECTED_OPTIONS`:

```python
"population_cap": {
    "default": "population_200",
    "values": {
        "population_100": 100,
        "population_150": 150,
        "population_200": 200,
        "population_250": 250,
        "population_300": 300,
        "population_500": 500,
    },
    "label": "人口上限",
    "choice_labels": (
        "100 人口",
        "150 人口",
        "200 人口",
        "250 人口",
        "300 人口",
        "500 人口",
    ),
},
```

Replace the required fixed token `"PVE_POPCAP = 200"` with runtime tokens `"g_PvEPopulationCap"` and `"Player_SetPopCapOverride(player, g_PvEPopulationCap)"`.

- [ ] **Step 2: Verify RED**

Run: `python3 tools/validate_game_mode_options.py`

Expected: nonzero exit with an enumeration-options mismatch because the RDO still has only five options.

- [ ] **Step 3: Commit the failing contract**

```bash
git add tools/validate_game_mode_options.py
git commit -m "test: define configurable population cap contract"
```

### Task 2: Add the localized lobby descriptor and SCAR behavior

**Files:**
- Modify: `PVE_MINI_GAME_MODE/assets/scar/winconditions/PVE_MINI_GAME_MODE.rdo`
- Modify: `PVE_MINI_GAME_MODE/assets/locdb/PVE_MINI_GAME_MODE_zh-hans.csv`
- Modify: `PVE_MINI_GAME_MODE/assets/scar/winconditions/PVE_MINI_GAME_MODE.scar`

**Interfaces:**
- Consumes: `Options_GetOption(options, "population_cap")` and the existing `PvEEconomy_GetOptionValue` helper.
- Produces: numeric `g_PvEPopulationCap`, defaulting to 200, consumed by `Player_SetPopCapOverride`.

- [ ] **Step 1: Add the RDO enumeration**

Append `10000000000000000103` to the section's `m_options` DataValue list and add one `WinCondition::EnumerationOptionUIDescriptor` with:

```text
m_key: population_cap
items, in order: population_100, population_150, population_200, population_250, population_300, population_500
default item: population_200
option label localization ID: 36
choice localization IDs, in order: 37, 38, 39, 40, 41, 42
```

Use unique DataObject IDs `10000000000000000103` through `10000000000000000123`, preserve the descriptor shape of `starting_manpower`, set every summary/tooltip localization key to 0, and retain the existing localization GUID parts for each visible `m_feName`.

- [ ] **Step 2: Add Simplified Chinese rows**

Append exactly:

```csv
36,,,,,,人口上限
37,,,,,,100 人口
38,,,,,,150 人口
39,,,,,,200 人口
40,,,,,,250 人口
41,,,,,,300 人口
42,,,,,,500 人口
```

- [ ] **Step 3: Read and apply the selected cap**

Extend `PVE_OPTION_VALUES` and mutable defaults:

```lua
population_cap = {
    population_100 = 100,
    population_150 = 150,
    population_200 = 200,
    population_250 = 250,
    population_300 = 300,
    population_500 = 500,
},

local g_PvEPopulationCap = 200
```

Load and apply it with:

```lua
g_PvEPopulationCap = PvEEconomy_GetOptionValue(options, "population_cap", 200)
Player_SetPopCapOverride(player, g_PvEPopulationCap)
```

Remove the obsolete `local PVE_POPCAP = 200` constant.

- [ ] **Step 4: Verify GREEN**

Run: `python3 tools/validate_game_mode_options.py`

Expected: `PASS: custom lobby economy options`.

- [ ] **Step 5: Commit implementation**

```bash
git add PVE_MINI_GAME_MODE/assets/scar/winconditions/PVE_MINI_GAME_MODE.rdo PVE_MINI_GAME_MODE/assets/scar/winconditions/PVE_MINI_GAME_MODE.scar PVE_MINI_GAME_MODE/assets/locdb/PVE_MINI_GAME_MODE_zh-hans.csv
git commit -m "feat: add configurable population cap"
```

### Task 3: Document, verify, and publish

**Files:**
- Modify: `README.md`

**Interfaces:**
- Consumes: the six implemented dropdowns.
- Produces: user-facing build and test documentation matching runtime defaults.

- [ ] **Step 1: Update README**

Change “five” to “six”, replace the fixed-population sentence with this option entry, and describe the Game Mode as having a configurable population cap:

```markdown
- 人口上限：100 / 150 / 200（默认）/ 250 / 300 / 500
```

- [ ] **Step 2: Run full static verification**

Run the validator, XML parsers, Python syntax checks, RDO ID/reference audit, `git diff --check`, and a scoped diff proving `PVE_MINI_TUNING` is unchanged.

Expected: validator passes, all XML files parse, every RDO ID is unique, every numeric reference resolves, diff check is clean, and Tuning Pack diff is empty.

- [ ] **Step 3: Commit documentation**

```bash
git add README.md docs/superpowers/plans/2026-08-24-configurable-population-cap.md
git commit -m "docs: describe configurable population cap"
```

- [ ] **Step 4: Push only the test branch**

Run: `git push origin 0824-test-custom-resource-options`

Expected: the remote branch advances while `origin/main` remains unchanged.

