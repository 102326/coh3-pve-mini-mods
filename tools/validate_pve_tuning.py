from __future__ import annotations

import math
import re
from pathlib import Path
import xml.etree.ElementTree as ET


REFERENCE = Path(r"E:\daima\CoH3\_coh3_reference\ReferenceAttributes\instances")
PROJECT = Path(r"E:\daima\CoH3\PVE_MINI_TUNING")
OUTPUT = PROJECT / "assets" / "attrib" / "instances"
POPULATION_EXT = r"ebpextensions\population_ext"
SQUAD_POPULATION_EXT = r"sbpextensions\squad_population_ext"
SALVAGE = r"abilities\races\common\buildings\salvage_emplacement_common"
M2A1_105MM_RELATIVE = Path(
    r"ebps\races\american\team_weapons\tw_howitzer_105mm_us.xml"
)
VEHICLE_WITHDRAW = (
    r"abilities\races\british\building\withdraw_and_refit_tanks_uk"
)
PRIEST_RELATIVE = Path(
    r"ebps\races\british_africa\vehicles\priest_africa_uk.xml"
)
OBICE_210_RELATIVE = Path(
    r"ebps\races\german\emplacements\tw_howitzer_obice_210_ger.xml"
)
TANKHUNTER_SPECIALIST_RELATIVE = Path(
    r"sbps\races\german\infantry\specialist\panzergrenadier_tankhunter_specialist_ger.xml"
)
BROKEN_STOCK_INSTANCE_VALUES = {
    r"ebps\races\american\vehicles\m20_utility_car_us",
    r"sbps\races\american\vehicles\m20_utility_car_us",
    r"attachments\attachment_lists\races\british_africa\vehicles\priest_africa",
    r"ebps\races\british_africa\wrecks\priest_wreck_africa_uk",
    r"ebps\races\british_africa\weapons\explosive_weapons\heavy_artillery\w_25pdr_priest_dummy_africa_uk",
    r"ebps\races\british\weapons\explosive_weapons\heavy_artillery\w_25pdr_priest_uk",
    r"ebps\races\british\weapons\explosive_weapons\heavy_artillery\w_25pdr_priest_ap_uk",
    r"upgrade\american\campaign\company\infantry\active_unlocks\c_infantry_unlock_105mm_howitzer_core_us",
    r"upgrade\american\campaign\company\infantry\active_unlocks\specialization_unlocks\c_infantry_105mm_howitzer_cost_reduction_us",
    r"upgrade\american\campaign\company\infantry\active_unlocks\specialization_unlocks\c_infantry_105mm_howitzer_zero_in_us",
    r"abilities\races\american\infantry\c_infantry_rangers_recon_training_fow_detection_us",
    r"attachments\attachment_lists\races\afrika_korps\vehicles\halftrack_logistics_ak",
    r"abilities\races\german\veterancy\mountain\flare_gebirgsjagers_vet_ger",
    r"abilities\races\german\infantry\mountain_zeal_squad_ger",
    r"ebps\races\british\weapons\explosive_weapons\grenade\w_hand_mortar_flare_canadian_uk",
    r"upgrade\german\battlegroups\italian_artillery\cut\italian_artillery_obice_210_emplacement_ger",
}
RACES = ("american", "british", "british_africa", "german", "afrika_korps")
UNUSED_BROKEN_VEHICLES = frozenset(
    {
        Path(r"ebps\races\british\vehicles\marmon_herrington_uk.xml"),
        Path(r"ebps\races\british_africa\vehicles\marmon_herrington_africa_uk.xml"),
        Path(r"ebps\races\afrika_korps\vehicles\panzer_i_command_ak.xml"),
    }
)
UNUSED_BROKEN_DEFENSIVE = frozenset(
    {
        Path(
            r"ebps\races\german\buildings\defensive\sp\anti_tank_88mm_gun_no_sandbags_ger.xml"
        ),
    }
)
POPULATION_FIELDS = ("personnel_pop", "vehicle_pop", "medic_pop")
STANDARD_BRITISH_REPRESENTATIVES = {
    "infantry": (
        Path(r"ebps\races\british\infantry\tommy_uk.xml"),
        Path(r"ebps\races\british\infantry\sapper_uk.xml"),
    ),
    "squad": (
        Path(r"sbps\races\british\infantry\tommy_uk.xml"),
        Path(r"sbps\races\british\infantry\sapper_uk.xml"),
    ),
    "vehicle": (
        Path(r"ebps\races\british\vehicles\sherman_firefly_uk.xml"),
        Path(r"ebps\races\british\vehicles\bishop_uk.xml"),
        Path(r"ebps\races\british\vehicles\humber_uk.xml"),
    ),
    "team_weapon": (
        Path(r"ebps\races\british\team_weapons\tw_at_gun_17pdr_uk.xml"),
    ),
    "emplacement": (
        Path(r"ebps\races\british\emplacements\tw_howitzer_bl_5_5_uk.xml"),
    ),
}
STANDARD_BRITISH_INFANTRY_REGRESSIONS = {
    # These files intentionally omit value= on their local field and inherit
    # the one-person value from common infantry_parent.
    Path(r"ebps\races\british\infantry\tommy_uk.xml"): 1,
    Path(r"ebps\races\british\infantry\gurkhas_uk.xml"): 1,
    Path(r"ebps\races\british\infantry\crew_mortar_indian_uk.xml"): 1,
    # These helper entities explicitly override their population to zero.
    Path(r"ebps\races\british\infantry\medic_uk.xml"): 0,
    Path(r"ebps\races\british\infantry\crew_hmg_dummy_uk.xml"): 0,
    Path(r"ebps\races\british\infantry\crew_howitzer_base_uk.xml"): 0,
}


class PopulationResolver:
    def __init__(self, reference_root: Path) -> None:
        self.reference_root = reference_root
        self.roots: dict[Path, ET.Element] = {}
        self.values: dict[tuple[Path, str, str], float] = {}
        self.extension_ids: dict[tuple[Path, str, str], str | None] = {}

    def root(self, relative: Path) -> ET.Element | None:
        if relative not in self.roots:
            source = self.reference_root / relative
            if not source.exists():
                return None
            self.roots[relative] = ET.parse(source).getroot()
        return self.roots[relative]

    @staticmethod
    def variant(root: ET.Element, name: str) -> ET.Element | None:
        variants = root.findall("variant")
        return next(
            (variant for variant in variants if variant.get("name") == name),
            next(
                (variant for variant in variants if variant.get("name") == "default"),
                variants[0] if variants else None,
            ),
        )

    def value(
        self,
        relative: Path,
        variant_name: str,
        field_name: str,
        resolving: set[tuple[Path, str, str]] | None = None,
    ) -> float:
        key = (relative, variant_name, field_name)
        if key in self.values:
            return self.values[key]
        resolving = set() if resolving is None else resolving
        if key in resolving:
            return 0
        resolving.add(key)
        root = self.root(relative)
        variant = self.variant(root, variant_name) if root is not None else None
        result = 0.0
        if variant is not None:
            extension = variant.find(
                f"list[@name='extensions']/template_reference[@value='{POPULATION_EXT}']"
            )
            field = (
                extension.find(f"float[@name='{field_name}']")
                if extension is not None
                else None
            )
            if field is not None and "value" in field.attrib:
                result = float(field.get("value", ""))
            else:
                parent = variant.find("instance_reference[@name='parent_pbg']")
                parent_value = parent.get("value", "") if parent is not None else ""
                if parent_value:
                    result = self.value(
                        Path(parent_value + ".xml"), variant_name, field_name, resolving
                    )
        resolving.remove(key)
        self.values[key] = result
        return result

    def variant_values(self, relative: Path, variant_name: str) -> dict[str, float]:
        return {
            field_name: self.value(relative, variant_name, field_name)
            for field_name in POPULATION_FIELDS
        }

    def extension_item_id(
        self,
        relative: Path,
        variant_name: str,
        extension_name: str,
        resolving: set[tuple[Path, str, str]] | None = None,
    ) -> str | None:
        key = (relative, variant_name, extension_name)
        if key in self.extension_ids:
            return self.extension_ids[key]
        resolving = set() if resolving is None else resolving
        if key in resolving:
            return None
        resolving.add(key)

        item_id: str | None = None
        root = self.root(relative)
        variant = self.variant(root, variant_name) if root is not None else None
        if variant is not None:
            extension = variant.find(
                "list[@name='extensions']/"
                f"template_reference[@value='{extension_name}']"
            )
            if extension is not None:
                item_id = extension.get("List.ItemID")
            else:
                parent = variant.find("instance_reference[@name='parent_pbg']")
                parent_value = parent.get("value", "") if parent is not None else ""
                if parent_value:
                    item_id = self.extension_item_id(
                        Path(parent_value + ".xml"),
                        variant_name,
                        extension_name,
                        resolving,
                    )

        resolving.remove(key)
        self.extension_ids[key] = item_id
        return item_id


def population_extensions(root: ET.Element, extension: str) -> list[ET.Element]:
    return root.findall(f".//template_reference[@value='{extension}']")


def check_inherited_extension_bindings(
    relative: Path,
    output_root: ET.Element,
    resolver: PopulationResolver,
    errors: list[str],
) -> None:
    source_root = resolver.root(relative)
    if source_root is None:
        return
    source_variants = source_root.findall("variant")
    output_variants = output_root.findall("variant")
    for variant_index, (source_variant, output_variant) in enumerate(
        zip(source_variants, output_variants)
    ):
        source_extension_names = {
            extension.get("value")
            for extension in source_variant.findall(
                "list[@name='extensions']/template_reference"
            )
        }
        for extension in output_variant.findall(
            "list[@name='extensions']/template_reference"
        ):
            extension_name = extension.get("value", "")
            if not extension_name or extension_name in source_extension_names:
                continue
            inherited_id = resolver.extension_item_id(
                relative,
                output_variant.get("name", "default"),
                extension_name,
            )
            if inherited_id is None:
                continue
            item_id = extension.get("List.ItemID")
            parent_item_id = extension.get("List.ParentItemID")
            if item_id != inherited_id or parent_item_id != inherited_id:
                errors.append(
                    f"{relative} variant {variant_index}: inherited {extension_name} "
                    f"must bind to list item {inherited_id}; found "
                    f"ItemID={item_id}, ParentItemID={parent_item_id}"
                )


def check_value(
    relative: Path,
    extension: str,
    field_name: str,
    expected: float,
    errors: list[str],
) -> None:
    root = ET.parse(OUTPUT / relative).getroot()
    extensions = population_extensions(root, extension)
    if not extensions:
        errors.append(f"{relative}: missing {extension}")
        return
    for item in extensions:
        field = item.find(f"float[@name='{field_name}']")
        if field is None or float(field.get("value", "nan")) != expected:
            errors.append(f"{relative}: {field_name} is not {expected:g}")


def check_infantry_population(relative: Path, errors: list[str]) -> None:
    source_root = ET.parse(REFERENCE / relative).getroot()
    output_root = ET.parse(OUTPUT / relative).getroot()
    source_variants = source_root.findall("variant")
    output_variants = output_root.findall("variant")
    if len(source_variants) != len(output_variants):
        errors.append(f"{relative}: infantry variant count mismatch")
        return

    for variant_index, (source_variant, output_variant) in enumerate(
        zip(source_variants, output_variants)
    ):
        source_ext = source_variant.find(
            f"list[@name='extensions']/template_reference[@value='{POPULATION_EXT}']"
        )
        source_field = (
            source_ext.find("float[@name='personnel_pop']")
            if source_ext is not None
            else None
        )
        # A local field without a value is an inherited field, not an
        # explicit zero. Only an actual value="0" suppresses the normal
        # one-population infantry rule.
        explicitly_zero = False
        if source_field is not None and "value" in source_field.attrib:
            try:
                explicitly_zero = float(source_field.get("value", "")) == 0
            except ValueError:
                pass
        expected = 0 if explicitly_zero else 1

        output_ext = output_variant.find(
            f"list[@name='extensions']/template_reference[@value='{POPULATION_EXT}']"
        )
        output_field = (
            output_ext.find("float[@name='personnel_pop']")
            if output_ext is not None
            else None
        )
        actual = (
            float(output_field.get("value", "nan"))
            if output_field is not None
            else math.nan
        )
        if actual != expected:
            errors.append(
                f"{relative} variant {variant_index}: "
                f"personnel_pop is {actual:g}, expected {expected}"
            )


def check_standard_british_infantry_regressions(
    resolver: PopulationResolver, errors: list[str]
) -> None:
    """Check inheritance semantics directly against stock, independent of output."""
    for relative, expected in STANDARD_BRITISH_INFANTRY_REGRESSIONS.items():
        source = REFERENCE / relative
        if not source.exists():
            errors.append(f"standard British regression reference missing: {relative}")
            continue
        root = resolver.root(relative)
        if root is None:
            errors.append(f"standard British regression could not load: {relative}")
            continue
        variants = root.findall("variant")
        for variant in variants:
            variant_name = variant.get("name", "default")
            actual = resolver.value(relative, variant_name, "personnel_pop")
            if actual != expected:
                errors.append(
                    f"{relative} variant {variant_name}: inherited personnel_pop "
                    f"is {actual:g}, expected {expected}"
                )


def check_discounted_population(
    relative: Path,
    output_root: ET.Element,
    errors: list[str],
    multiplier: float,
    minimum: int = 1,
) -> bool:
    source_root = ET.parse(REFERENCE / relative).getroot()
    old_exts = population_extensions(source_root, POPULATION_EXT)
    new_exts = population_extensions(output_root, POPULATION_EXT)
    if len(old_exts) != len(new_exts):
        errors.append(f"{relative}: population extension mismatch")
        return False
    had_positive_population = False
    for variant_index, (old_ext, new_ext) in enumerate(zip(old_exts, new_exts)):
        for field_name in ("personnel_pop", "vehicle_pop", "medic_pop"):
            old_field = old_ext.find(f"float[@name='{field_name}']")
            if old_field is None:
                continue
            old_value = float(old_field.get("value", "0"))
            if old_value <= 0:
                continue
            had_positive_population = True
            expected = max(minimum, math.floor(old_value * multiplier))
            new_field = new_ext.find(f"float[@name='{field_name}']")
            actual = (
                float(new_field.get("value", "nan"))
                if new_field is not None
                else math.nan
            )
            if actual != expected:
                errors.append(
                    f"{relative} variant {variant_index}: "
                    f"{field_name} {old_value:g} -> {actual:g}, expected {expected}"
                )
    return had_positive_population


def check_team_weapon_population_zero(
    relative: Path,
    output_root: ET.Element,
    errors: list[str],
) -> None:
    source_root = ET.parse(REFERENCE / relative).getroot()
    source_variants = source_root.findall("variant")
    output_variants = output_root.findall("variant")
    if len(source_variants) != len(output_variants):
        errors.append(f"{relative}: team-weapon variant count mismatch")
        return
    for variant_index, variant in enumerate(output_variants):
        extension = variant.find(
            f"list[@name='extensions']/template_reference[@value='{POPULATION_EXT}']"
        )
        if extension is None:
            errors.append(
                f"{relative} variant {variant_index}: missing explicit population_ext"
            )
            continue
        for field_name in ("personnel_pop", "vehicle_pop", "medic_pop"):
            field = extension.find(f"float[@name='{field_name}']")
            actual = (
                float(field.get("value", "nan"))
                if field is not None
                else math.nan
            )
            if actual != 0:
                errors.append(
                    f"{relative} variant {variant_index}: "
                    f"{field_name} is {actual:g}, expected 0"
                )


def is_recyclable_team_weapon(root: ET.Element) -> bool:
    """Match only static, buildable team-weapon entities for salvage."""
    text = ET.tostring(root, encoding="unicode")
    return bool(
        re.search(r'<enum name="unit_type" value="(?:building|emplacement)"', text)
        and re.search(
            r'<template_reference[^>]+value="ebpextensions\\construction_ext"',
            text,
        )
    )


def check_team_weapon_salvage(
    relative: Path,
    output_root: ET.Element,
    errors: list[str],
) -> None:
    has_salvage = SALVAGE in {
        node.get("value", "") for node in output_root.iter()
    }
    should_have_salvage = is_recyclable_team_weapon(output_root)
    if should_have_salvage and not has_salvage:
        errors.append(f"{relative}: static buildable team weapon is missing salvage")
    elif not should_have_salvage and has_salvage:
        errors.append(f"{relative}: mobile team weapon must not receive salvage")


def check_effective_discounted_population(
    relative: Path,
    output_root: ET.Element,
    resolver: PopulationResolver,
    errors: list[str],
    multiplier: float,
    minimum: int = 1,
) -> None:
    output_variants = output_root.findall("variant")
    for variant_index, variant in enumerate(output_variants):
        variant_name = variant.get("name", "default")
        source_values = resolver.variant_values(relative, variant_name)
        extension = variant.find(
            f"list[@name='extensions']/template_reference[@value='{POPULATION_EXT}']"
        )
        if extension is None:
            errors.append(
                f"{relative} variant {variant_index}: missing explicit population_ext"
            )
            continue
        for field_name, old_value in source_values.items():
            expected = (
                max(minimum, math.floor(old_value * multiplier))
                if old_value > 0
                else 0
            )
            field = extension.find(f"float[@name='{field_name}']")
            actual = (
                float(field.get("value", "nan"))
                if field is not None
                else math.nan
            )
            if actual != expected:
                errors.append(
                    f"{relative} variant {variant_index}: effective "
                    f"{field_name} {old_value:g} -> {actual:g}, expected {expected}"
                )


def check_standard_british_coverage(
    resolver: PopulationResolver, errors: list[str]
) -> None:
    """Require representative standard-British outputs after regeneration."""
    race_root = REFERENCE / "ebps" / "races" / "british"
    if not race_root.exists():
        errors.append("reference standard British race directory is missing")
        return

    for category, relatives in STANDARD_BRITISH_REPRESENTATIVES.items():
        for relative in relatives:
            source = REFERENCE / relative
            output = OUTPUT / relative
            if not source.exists():
                errors.append(
                    "standard British representative reference missing: "
                    f"{relative}"
                )
                continue
            if not output.exists():
                errors.append(
                    f"standard British {category} override missing: {relative}"
                )
                continue
            output_root = ET.parse(output).getroot()
            if category == "infantry":
                check_infantry_population(relative, errors)
            elif category == "squad":
                check_value(
                    relative, SQUAD_POPULATION_EXT, "personnel_pop", 0, errors
                )
            elif category == "vehicle":
                check_effective_discounted_population(
                    relative, output_root, resolver, errors, 0.5
                )
            elif category == "team_weapon":
                check_team_weapon_population_zero(relative, output_root, errors)
            elif category == "emplacement":
                check_effective_discounted_population(
                    relative, output_root, resolver, errors, 0.5
                )
                if SALVAGE not in {
                    node.get("value", "") for node in output_root.iter()
                }:
                    errors.append(
                        "standard British emplacement is missing salvage: "
                        f"{relative}"
                    )


def check_dangling_instance_references(
    files: list[Path], errors: list[str]
) -> None:
    """Reject missing attribute instance targets while ignoring external assets."""
    attribute_roots = {
        path.name.lower() for path in REFERENCE.iterdir() if path.is_dir()
    }
    reported: set[tuple[Path, str]] = set()
    for output_file in files:
        root = ET.parse(output_file).getroot()
        for reference in root.findall(".//instance_reference"):
            value = reference.get("value", "").strip()
            parts = value.split("\\")
            if not value or len(parts) < 2 or parts[0].lower() not in attribute_roots:
                continue
            target = REFERENCE.joinpath(*parts)
            if target.suffix.lower() != ".xml":
                target = target.with_suffix(".xml")
            key = (output_file, value.lower())
            if not target.exists() and key not in reported:
                reported.add(key)
                errors.append(
                    f"{output_file.relative_to(OUTPUT)}: dangling instance "
                    f"reference {value}"
                )


def main() -> None:
    errors: list[str] = []
    resolver = PopulationResolver(REFERENCE)
    files = sorted(OUTPUT.rglob("*.xml"))
    salvage_files = 0
    vehicle_withdraw_files = 0
    categories = {
        "infantry_entity": 0,
        "squad_extra": 0,
        "special_squad_extra": 0,
        "vehicle": 0,
        "team_weapon_entity": 0,
        "defense": 0,
        "defense_discounted": 0,
        "other": 0,
    }

    for output_file in files:
        relative = output_file.relative_to(OUTPUT)
        lowered = str(relative).lower()
        try:
            output_root = ET.parse(output_file).getroot()
        except ET.ParseError as exc:
            errors.append(f"{relative}: XML parse failed: {exc}")
            continue

        check_inherited_extension_bindings(relative, output_root, resolver, errors)

        values = [node.get("value", "") for node in output_root.iter()]
        if SALVAGE in values:
            salvage_files += 1
        if VEHICLE_WITHDRAW in values:
            vehicle_withdraw_files += 1

        if lowered.startswith("ebps\\races\\") and "\\infantry\\" in lowered:
            categories["infantry_entity"] += 1
            check_infantry_population(relative, errors)
        elif lowered.startswith("sbps\\races\\") and (
            "\\infantry\\" in lowered or "\\team_weapons\\" in lowered
        ):
            categories["squad_extra"] += 1
            check_value(relative, SQUAD_POPULATION_EXT, "personnel_pop", 0, errors)
        elif lowered.startswith("sbps\\races\\") and (
            "\\emplacements\\" in lowered
            or "\\squad_size_variants\\" in lowered
        ):
            categories["special_squad_extra"] += 1
            check_value(relative, SQUAD_POPULATION_EXT, "personnel_pop", 0, errors)
        elif lowered.startswith("ebps\\races\\") and "\\vehicles\\" in lowered:
            categories["vehicle"] += 1
            check_effective_discounted_population(
                relative, output_root, resolver, errors, 0.5
            )
        elif lowered.startswith("ebps\\races\\") and "\\team_weapons\\" in lowered:
            categories["team_weapon_entity"] += 1
            check_team_weapon_population_zero(relative, output_root, errors)
            check_team_weapon_salvage(relative, output_root, errors)
        elif lowered.startswith("ebps\\races\\") and (
            "\\buildings\\defensive\\" in lowered
            or "\\emplacements\\" in lowered
        ):
            categories["defense"] += 1
            source_values = [
                resolver.variant_values(relative, variant.get("name", "default"))
                for variant in output_root.findall("variant")
            ]
            if any(
                value > 0
                for values in source_values
                for value in values.values()
            ):
                check_effective_discounted_population(
                    relative, output_root, resolver, errors, 0.5
                )
                categories["defense_discounted"] += 1
            source_root = ET.parse(REFERENCE / relative).getroot()
            resource_names = {"manpower", "munition", "fuel"}
            old_resources = [
                (node.get("name"), node.get("value"))
                for node in source_root.iter("float")
                if node.get("name") in resource_names
            ]
            new_resources = [
                (node.get("name"), node.get("value"))
                for node in output_root.iter("float")
                if node.get("name") in resource_names
            ]
            if old_resources != new_resources:
                errors.append(f"{relative}: resource cost field changed")
        else:
            categories["other"] += 1

        if relative.name.lower().startswith("hq_"):
            errors.append(f"{relative}: headquarters must not be tuning-overridden")

    expected_vehicle_files: set[Path] = set()
    for race in RACES:
        vehicle_root = REFERENCE / "ebps" / "races" / race / "vehicles"
        if not vehicle_root.exists():
            continue
        for source in vehicle_root.rglob("*.xml"):
            relative = source.relative_to(REFERENCE)
            if (
                "campaign" in {part.lower() for part in relative.parts}
                or relative in UNUSED_BROKEN_VEHICLES
            ):
                continue
            root = resolver.root(relative)
            if root is not None and any(
                value > 0
                for variant in root.findall("variant")
                for value in resolver.variant_values(
                    relative, variant.get("name", "default")
                ).values()
            ):
                expected_vehicle_files.add(relative)
    actual_vehicle_files = {
        file.relative_to(OUTPUT)
        for file in files
        if str(file.relative_to(OUTPUT)).lower().startswith("ebps\\races\\")
        and "\\vehicles\\" in str(file.relative_to(OUTPUT)).lower()
    }
    missing_vehicle_files = sorted(expected_vehicle_files - actual_vehicle_files)
    if missing_vehicle_files:
        errors.append(
            "positive-population vehicle overrides missing: "
            + "; ".join(str(path) for path in missing_vehicle_files)
        )
    unexpected_unused_files = sorted(
        path for path in UNUSED_BROKEN_VEHICLES if (OUTPUT / path).exists()
    )
    if unexpected_unused_files:
        errors.append(
            "unused broken vehicle overrides remain: "
            + "; ".join(str(path) for path in unexpected_unused_files)
        )
    unexpected_unused_defensive = sorted(
        path for path in UNUSED_BROKEN_DEFENSIVE if (OUTPUT / path).exists()
    )
    if unexpected_unused_defensive:
        errors.append(
            "unused broken defensive overrides remain: "
            + "; ".join(str(path) for path in unexpected_unused_defensive)
        )
    check_standard_british_coverage(resolver, errors)
    check_standard_british_infantry_regressions(resolver, errors)
    m2a1_output = OUTPUT / M2A1_105MM_RELATIVE
    if not m2a1_output.exists():
        errors.append(f"missing M2A1 105mm override: {M2A1_105MM_RELATIVE}")
    elif SALVAGE not in {
        node.get("value", "") for node in ET.parse(m2a1_output).getroot().iter()
    }:
        errors.append("American M2A1 105mm Howitzer is missing salvage")
    if categories["special_squad_extra"] != 6:
        errors.append(
            "special squad-extra cleanup count is "
            f"{categories['special_squad_extra']}, expected 6"
        )
    if salvage_files != 65:
        errors.append(f"salvage building count is {salvage_files}, expected 65")
    if vehicle_withdraw_files != 15:
        errors.append(
            "vehicle withdraw building count is "
            f"{vehicle_withdraw_files}, expected 15"
        )
    if categories["defense_discounted"] != 16:
        errors.append(
            "defensive-structure population discount count is "
            f"{categories['defense_discounted']}, expected 16"
        )

    upgraded_bunker_files: list[Path] = []
    for race in RACES:
        defensive_root = REFERENCE / "ebps" / "races" / race / "buildings" / "defensive"
        if not defensive_root.exists():
            continue
        for source in defensive_root.rglob("*.xml"):
            source_root = ET.parse(source).getroot()
            parent_values = [
                parent.get("value", "").lower()
                for parent in source_root.findall(
                    "variant/instance_reference[@name='parent_pbg']"
                )
            ]
            if not any(
                "bunker" in Path(parent).name or "strong_point" in Path(parent).name
                for parent in parent_values
            ):
                continue
            relative = source.relative_to(REFERENCE)
            output_file = OUTPUT / relative
            if not output_file.exists() or SALVAGE not in [
                node.get("value", "")
                for node in ET.parse(output_file).getroot().iter()
            ]:
                upgraded_bunker_files.append(relative)
    if upgraded_bunker_files:
        errors.append(
            "upgraded bunkers missing salvage: "
            + "; ".join(str(path) for path in upgraded_bunker_files)
        )

    obice_values = [
        node.get("value", "")
        for node in ET.parse(OUTPUT / OBICE_210_RELATIVE).getroot().iter()
    ]
    if SALVAGE not in obice_values:
        errors.append("Italian 210 mm Obice is missing salvage")

    priest_root = ET.parse(OUTPUT / PRIEST_RELATIVE).getroot()
    bad_priest_fields = [
        field
        for field in priest_root.findall(".//file[@name='alternate_sua']")
        if "m7b1_priest\\body\\chassis\\chassis" in field.get("value", "").lower()
    ]
    if bad_priest_fields:
        errors.append("Priest still contains the broken stock alternate_sua reference")

    remaining_broken_refs = []
    for output_file in files:
        root = ET.parse(output_file).getroot()
        for reference in root.findall(".//instance_reference"):
            value = reference.get("value", "").lower()
            if value in BROKEN_STOCK_INSTANCE_VALUES:
                remaining_broken_refs.append(
                    f"{output_file.relative_to(OUTPUT)}: {value}"
                )
    if remaining_broken_refs:
        errors.append(
            "known broken stock instance references remain: "
            + "; ".join(remaining_broken_refs)
        )
    check_dangling_instance_references(files, errors)

    print(f"override XML files: {len(files)}")
    print(f"infantry entity population files: {categories['infantry_entity']}")
    print(f"squad extra population files: {categories['squad_extra']}")
    print(f"special squad-extra cleanup files: {categories['special_squad_extra']}")
    print(f"vehicle population files: {categories['vehicle']}")
    print(f"team-weapon entity population files: {categories['team_weapon_entity']}")
    print(f"defensive-structure population files: {categories['defense']}")
    print(
        "defensive structures with positive discounted population: "
        f"{categories['defense_discounted']}"
    )
    print(f"building/recycle-only files: {categories['other']}")
    print(f"buildings with salvage: {salvage_files}")
    print(f"vehicle factories with withdraw/refit: {vehicle_withdraw_files}")

    if errors:
        print("FAILED")
        for error in errors:
            print(f"  {error}")
        raise SystemExit(1)
    print("PASS")


if __name__ == "__main__":
    main()
