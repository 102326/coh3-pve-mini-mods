from __future__ import annotations

import csv
from pathlib import Path
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
GAME_MODE = ROOT / "PVE_MINI_GAME_MODE"
RDO = GAME_MODE / "assets/scar/winconditions/PVE_MINI_GAME_MODE.rdo"
SCAR = GAME_MODE / "assets/scar/winconditions/PVE_MINI_GAME_MODE.scar"
CSV = GAME_MODE / "assets/locdb/PVE_MINI_GAME_MODE_zh-hans.csv"
LOCDB = GAME_MODE / "assets/locdb/PVE_MINI_GAME_MODE.locdb"

TUNING_GUID = "6d2c757d-3a31-4c30-8483-17fc666b40d9"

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
        "choice_labels": (
            "1500 人力",
            "2500 人力",
            "3500 人力",
            "5000 人力",
            "7500 人力",
            "9999 人力",
        ),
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
        "choice_labels": (
            "1200 弹药",
            "1600 弹药",
            "2500 弹药",
            "4000 弹药",
            "6000 弹药",
            "9999 弹药",
        ),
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
        "choice_labels": (
            "800 油料",
            "1200 油料",
            "1600 油料",
            "2500 油料",
            "4000 油料",
            "9999 油料",
        ),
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
        "choice_labels": ("1 倍", "1.5 倍", "2 倍", "3 倍", "5 倍"),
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
        "choice_labels": ("0 点", "12 点", "24 点", "32 点"),
    },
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
}


def property_value(node: ET.Element, name: str) -> str | None:
    field = node.find(f"DataProperty[@Name='{name}']")
    return field.get("Value") if field is not None else None


def localized_id(node: ET.Element) -> int | None:
    field = node.find("DataProperty[@Name='m_feName']")
    if field is None:
        return None
    loc_key = field.find(".//DataProperty[@Name='m_locStringKey']")
    if loc_key is None:
        return None
    try:
        return int(loc_key.get("Value", ""))
    except ValueError:
        return None


def load_translations(errors: list[str]) -> dict[int, str]:
    translations: dict[int, str] = {}
    with CSV.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            try:
                translations[int(row["ID"])] = row["Text"]
            except (KeyError, TypeError, ValueError):
                errors.append("Simplified Chinese CSV contains an invalid row")
    return translations


def validate_rdo(errors: list[str], translations: dict[int, str]) -> None:
    root = ET.parse(RDO).getroot()
    if TUNING_GUID not in RDO.read_text(encoding="utf-8"):
        errors.append("Tuning Pack GUID changed or is missing")

    options_descriptor = root.find(
        ".//DataObject[@Type='WinCondition::OptionsUIDescriptor']"
    )
    if options_descriptor is None:
        errors.append("options UI descriptor is missing")
        return

    sections_property = options_descriptor.find(
        "DataProperty[@Name='m_optionSections']"
    )
    if sections_property is None:
        errors.append("options UI descriptor has no option sections")
        return

    sections = sections_property.findall(
        "DataObject[@Type='WinCondition::OptionSectionUIDescriptor']"
    )
    expected_section_keys = [f"pve_{key}" for key in EXPECTED_OPTIONS]
    actual_section_keys = [property_value(section, "m_key") for section in sections]
    if actual_section_keys != expected_section_keys:
        errors.append(
            "option sections mismatch: "
            f"expected {expected_section_keys}, found {actual_section_keys}"
        )
        return

    for section, (option_key, expected) in zip(sections, EXPECTED_OPTIONS.items()):
        section_loc_id = localized_id(section)
        if (
            section_loc_id is None
            or translations.get(section_loc_id) != expected["label"]
        ):
            errors.append(
                f"pve_{option_key} section is missing its Simplified Chinese label"
            )

        options_property = section.find("DataProperty[@Name='m_options']")
        option_nodes = (
            options_property.findall(
                "DataObject[@Type='WinCondition::EnumerationOptionUIDescriptor']"
            )
            if options_property is not None
            else []
        )
        if len(option_nodes) != 1:
            errors.append(
                f"pve_{option_key} must directly contain exactly one enumeration option; "
                f"found {len(option_nodes)}"
            )
            continue

        option = option_nodes[0]
        if property_value(option, "m_key") != option_key:
            errors.append(
                f"pve_{option_key} contains {property_value(option, 'm_key')!r}"
            )
            continue

        loc_id = localized_id(option)
        if loc_id is None or translations.get(loc_id) != expected["label"]:
            errors.append(f"{option_key} is missing its Simplified Chinese label")

        items = option.findall(
            ".//DataObject[@Type='WinCondition::OptionEnumItemUIDescriptor']"
        )
        actual_keys = [property_value(item, "m_key") for item in items]
        expected_keys = list(expected["values"])
        if actual_keys != expected_keys:
            errors.append(
                f"{option_key} choices mismatch: expected {expected_keys}, found {actual_keys}"
            )

        defaults = [
            property_value(item, "m_key")
            for item in items
            if property_value(item, "m_isDefaultValue") == "true"
        ]
        if defaults != [expected["default"]]:
            errors.append(
                f"{option_key} default mismatch: expected {expected['default']}, found {defaults}"
            )

        actual_labels = []
        for item in items:
            item_loc_id = localized_id(item)
            actual_labels.append(translations.get(item_loc_id) if item_loc_id else None)
        if tuple(actual_labels) != expected["choice_labels"]:
            errors.append(
                f"{option_key} Chinese choice labels mismatch: {actual_labels}"
            )


def validate_scar(errors: list[str]) -> None:
    text = SCAR.read_text(encoding="utf-8")
    required = {
        "Setup_GetWinConditionOptions",
        "Options_GetOption",
        "enum_value",
        "enum_items",
        "g_PvEPopulationCap",
        "Player_SetPopCapOverride(player, g_PvEPopulationCap)",
    }
    for option_key, expected in EXPECTED_OPTIONS.items():
        required.add(option_key)
        required.update(expected["values"])
    for token in sorted(required):
        if token not in text:
            errors.append(f"SCAR is missing {token!r}")


def validate_locdb(errors: list[str]) -> None:
    namespace = {"loc": "Localization"}
    root = ET.parse(LOCDB).getroot()
    locale = root.find(".//loc:Locale/loc:Name", namespace)
    if locale is None or locale.text != "zh-Hans":
        errors.append("LocDB locale must be zh-Hans")


def main() -> None:
    errors: list[str] = []
    translations = load_translations(errors)
    validate_rdo(errors, translations)
    validate_scar(errors)
    validate_locdb(errors)

    if errors:
        print("FAILED: custom lobby economy options")
        for error in errors:
            print(f"  {error}")
        raise SystemExit(1)

    print("PASS: custom lobby economy options")


if __name__ == "__main__":
    main()
