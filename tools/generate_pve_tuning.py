from __future__ import annotations

import argparse
import math
import re
import zlib
from pathlib import Path
import xml.etree.ElementTree as ET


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
POPULATION_EXT = r"ebpextensions\population_ext"
SQUAD_POPULATION_EXT = r"sbpextensions\squad_population_ext"
SALVAGE_ABILITY = r"abilities\races\common\buildings\salvage_emplacement_common"
VEHICLE_WITHDRAW_ABILITY = (
    r"abilities\races\british\building\withdraw_and_refit_tanks_uk"
)
PRIEST_RELATIVE = Path(
    r"ebps\races\british_africa\vehicles\priest_africa_uk.xml"
)
OBICE_210_RELATIVE = Path(
    r"ebps\races\german\emplacements\tw_howitzer_obice_210_ger.xml"
)
BROKEN_PRIEST_ALTERNATE_SUA = (
    r"art\armies\american\vehicles\m7b1_priest\body\chassis\chassis"
)
TANKHUNTER_SPECIALIST_RELATIVE = Path(
    r"sbps\races\german\infantry\specialist\panzergrenadier_tankhunter_specialist_ger.xml"
)
BROKEN_MOUNTAIN_ZEAL_ABILITY = (
    r"abilities\races\german\infantry\mountain_zeal_squad_ger"
)
BROKEN_STOCK_INSTANCE_REFS: dict[Path, frozenset[str]] = {
    Path(r"ebps\races\german\vehicles\specialist\armored_car_222_specialist_ger.xml"): frozenset(
        {
            r"ebps\races\american\vehicles\m20_utility_car_us",
            r"sbps\races\american\vehicles\m20_utility_car_us",
        }
    ),
    PRIEST_RELATIVE: frozenset(
        {
            r"attachments\attachment_lists\races\british_africa\vehicles\priest_africa",
            r"ebps\races\british_africa\wrecks\priest_wreck_africa_uk",
            r"ebps\races\british_africa\weapons\explosive_weapons\heavy_artillery\w_25pdr_priest_dummy_africa_uk",
            r"ebps\races\british\weapons\explosive_weapons\heavy_artillery\w_25pdr_priest_uk",
            r"ebps\races\british\weapons\explosive_weapons\heavy_artillery\w_25pdr_priest_ap_uk",
        }
    ),
    Path(r"ebps\races\american\team_weapons\tw_howitzer_105mm_us.xml"): frozenset(
        {
            r"upgrade\american\campaign\company\infantry\active_unlocks\c_infantry_unlock_105mm_howitzer_core_us",
            r"upgrade\american\campaign\company\infantry\active_unlocks\specialization_unlocks\c_infantry_105mm_howitzer_cost_reduction_us",
            r"upgrade\american\campaign\company\infantry\active_unlocks\specialization_unlocks\c_infantry_105mm_howitzer_zero_in_us",
        }
    ),
    Path(r"ebps\races\german\emplacements\tw_howitzer_obice_210_ger.xml"): frozenset(
        {
            r"upgrade\german\battlegroups\italian_artillery\cut\italian_artillery_obice_210_emplacement_ger",
        }
    ),
    Path(r"sbps\races\american\infantry\ranger_us.xml"): frozenset(
        {
            r"abilities\races\american\infantry\c_infantry_rangers_recon_training_fow_detection_us",
        }
    ),
    Path(r"ebps\races\afrika_korps\vehicles\halftrack_towed_88mm_ak.xml"): frozenset(
        {
            r"attachments\attachment_lists\races\afrika_korps\vehicles\halftrack_logistics_ak",
        }
    ),
    Path(r"sbps\races\german\infantry\gebirgsjagers_ger.xml"): frozenset(
        {
            r"abilities\races\german\veterancy\mountain\flare_gebirgsjagers_vet_ger",
            BROKEN_MOUNTAIN_ZEAL_ABILITY,
        }
    ),
    Path(r"ebps\races\british_africa\infantry\canadian_heavy_infantry_africa_uk.xml"): frozenset(
        {
            r"ebps\races\british\weapons\explosive_weapons\grenade\w_hand_mortar_flare_canadian_uk",
        }
    ),
    Path(r"ebps\races\british\infantry\canadian_heavy_infantry_uk.xml"): frozenset(
        {
            r"ebps\races\british\weapons\explosive_weapons\grenade\w_hand_mortar_flare_canadian_uk",
        }
    ),
    **{
        Path(relative): frozenset({BROKEN_MOUNTAIN_ZEAL_ABILITY})
        for relative in (
            r"sbps\races\german\infantry\grenadier_ger.xml",
            r"sbps\races\german\infantry\jaeger_ger.xml",
            r"sbps\races\german\infantry\panzergrenadier_ger.xml",
            r"sbps\races\german\infantry\pioneer_ger.xml",
            r"sbps\races\german\infantry\stormtrooper_ger.xml",
            str(TANKHUNTER_SPECIALIST_RELATIVE),
        )
    },
}


def signed_crc32(text: str) -> str:
    value = zlib.crc32(text.encode("utf-8"))
    return str(value - 2**32 if value >= 2**31 else value)


def parser() -> ET.XMLParser:
    return ET.XMLParser(target=ET.TreeBuilder(insert_comments=True))


def load_tree(source: Path) -> ET.ElementTree:
    return ET.parse(source, parser=parser())


class PopulationResolver:
    """Resolve stock population values through parent_pbg inheritance."""

    FIELD_NAMES = ("personnel_pop", "vehicle_pop", "medic_pop")

    def __init__(self, reference_root: Path) -> None:
        self.reference_root = reference_root
        self._roots: dict[Path, ET.Element] = {}
        self._values: dict[tuple[Path, str, str], float] = {}
        self._extension_ids: dict[tuple[Path, str, str], str | None] = {}

    def _root(self, relative: Path) -> ET.Element | None:
        if relative not in self._roots:
            source = self.reference_root / relative
            if not source.exists():
                return None
            self._roots[relative] = ET.parse(source).getroot()
        return self._roots[relative]

    @staticmethod
    def _variant(root: ET.Element, variant_name: str) -> ET.Element | None:
        variants = root.findall("variant")
        for variant in variants:
            if variant.get("name") == variant_name:
                return variant
        for variant in variants:
            if variant.get("name") == "default":
                return variant
        return variants[0] if variants else None

    def value(
        self,
        relative: Path,
        variant_name: str,
        field_name: str,
        resolving: set[tuple[Path, str, str]] | None = None,
    ) -> float:
        key = (relative, variant_name, field_name)
        if key in self._values:
            return self._values[key]
        if resolving is None:
            resolving = set()
        if key in resolving:
            return 0
        resolving.add(key)

        root = self._root(relative)
        variant = self._variant(root, variant_name) if root is not None else None
        value = 0.0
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
                try:
                    value = float(field.get("value", ""))
                except ValueError:
                    value = 0.0
            else:
                parent = variant.find("instance_reference[@name='parent_pbg']")
                parent_value = parent.get("value", "") if parent is not None else ""
                if parent_value:
                    value = self.value(
                        Path(parent_value + ".xml"),
                        variant_name,
                        field_name,
                        resolving,
                    )

        resolving.remove(key)
        self._values[key] = value
        return value

    def variant_values(self, relative: Path, variant_name: str) -> dict[str, float]:
        return {
            field_name: self.value(relative, variant_name, field_name)
            for field_name in self.FIELD_NAMES
        }

    def extension_item_id(
        self,
        relative: Path,
        variant_name: str,
        extension_name: str,
        resolving: set[tuple[Path, str, str]] | None = None,
    ) -> str | None:
        """Resolve the list-item identity used by an inherited extension."""
        key = (relative, variant_name, extension_name)
        if key in self._extension_ids:
            return self._extension_ids[key]
        resolving = set() if resolving is None else resolving
        if key in resolving:
            return None
        resolving.add(key)

        item_id: str | None = None
        root = self._root(relative)
        variant = self._variant(root, variant_name) if root is not None else None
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
        self._extension_ids[key] = item_id
        return item_id


def write_tree(tree: ET.ElementTree, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    ET.indent(tree, space="\t")
    tree.write(destination, encoding="utf-8", xml_declaration=False)


def find_or_add_extension(
    variant: ET.Element,
    extension_name: str,
    relative: Path,
    variant_index: int,
    resolver: PopulationResolver,
) -> ET.Element | None:
    extensions = variant.find("list[@name='extensions']")
    if extensions is None:
        # Some stock SP/TWP variants inherit their entire extension list and
        # therefore contain no local <list>. Create one so the override is
        # explicit instead of silently falling back to the parent's value.
        extensions = ET.SubElement(variant, "list", {"name": "extensions"})
    for extension in extensions.findall("template_reference"):
        if extension.get("value") == extension_name:
            return extension
    inherited_item_id = resolver.extension_item_id(
        relative,
        variant.get("name", "default"),
        extension_name,
    )
    item_id = inherited_item_id or signed_crc32(
        f"{relative}:{extension_name}:{variant_index}"
    )
    attributes = {
        "name": "exts" if extension_name.startswith("ebp") else "squadexts",
        "value": extension_name,
        "List.ItemID": item_id,
    }
    if inherited_item_id is not None:
        # Essence list inheritance is keyed by item ID. Without the matching
        # parent ID this becomes a second extension and the stock value wins.
        attributes["List.ParentItemID"] = inherited_item_id
    extension = ET.Element("template_reference", attributes)
    extensions.append(extension)
    return extension


def set_float(extension: ET.Element, name: str, value: int) -> bool:
    field = extension.find(f"float[@name='{name}']")
    if field is None:
        ET.SubElement(
            extension,
            "float",
            {"name": name, "value": str(value), "overrideParent": "True"},
        )
        return True
    changed = field.get("value") != str(value) or field.get("overrideParent") != "True"
    field.set("value", str(value))
    field.set("overrideParent", "True")
    return changed


def set_infantry_entity_pop(
    root: ET.Element,
    relative: Path,
    resolver: PopulationResolver,
) -> bool:
    changed = False
    for variant_index, variant in enumerate(root.findall("variant")):
        extension = find_or_add_extension(
            variant, POPULATION_EXT, relative, variant_index, resolver
        )
        if extension is not None:
            field = extension.find("float[@name='personnel_pop']")
            # Stock explicitly uses zero-pop infantry EBPs for medics, dummy
            # weapon crews, and emplacement-internal helpers. Preserve those
            # zeros; charging them causes invisible background population.
            explicitly_zero = False
            if field is not None and "value" in field.attrib:
                try:
                    explicitly_zero = float(field.get("value", "")) == 0
                except ValueError:
                    pass
            changed |= set_float(
                extension,
                "personnel_pop",
                0 if explicitly_zero else 1,
            )
    return changed


def clear_squad_extra_pop(
    root: ET.Element,
    relative: Path,
    resolver: PopulationResolver,
) -> bool:
    changed = False
    for variant_index, variant in enumerate(root.findall("variant")):
        extension = find_or_add_extension(
            variant, SQUAD_POPULATION_EXT, relative, variant_index, resolver
        )
        if extension is not None:
            changed |= set_float(extension, "personnel_pop", 0)
    return changed


def has_positive_squad_extra_pop(root: ET.Element) -> bool:
    for extension in root.findall(
        f".//template_reference[@value='{SQUAD_POPULATION_EXT}']"
    ):
        field = extension.find("float[@name='personnel_pop']")
        if field is None:
            continue
        try:
            if float(field.get("value", "0")) > 0:
                return True
        except ValueError:
            continue
    return False


def discount_population(
    root: ET.Element,
    multiplier: float,
    minimum: int = 1,
) -> tuple[bool, int]:
    changed = False
    values_changed = 0
    for extension in root.findall(
        f".//template_reference[@value='{POPULATION_EXT}']"
    ):
        for field_name in ("personnel_pop", "vehicle_pop", "medic_pop"):
            field = extension.find(f"float[@name='{field_name}']")
            if field is None:
                continue
            try:
                old_value = float(field.get("value", "0"))
            except ValueError:
                continue
            if old_value <= 0:
                continue
            new_value = max(minimum, math.floor(old_value * multiplier))
            if old_value == new_value and field.get("overrideParent") == "True":
                continue
            field.set("value", str(new_value))
            field.set("overrideParent", "True")
            changed = True
            values_changed += 1
    return changed, values_changed


def discount_effective_population(
    root: ET.Element,
    relative: Path,
    resolver: PopulationResolver,
    multiplier: float,
    minimum: int = 1,
) -> tuple[bool, int]:
    """Write discounted explicit values, including values inherited from parents."""
    variants = root.findall("variant")
    resolved = [
        resolver.variant_values(relative, variant.get("name", "default"))
        for variant in variants
    ]
    if not any(value > 0 for values in resolved for value in values.values()):
        return False, 0

    changed = False
    values_changed = 0
    for variant_index, (variant, values) in enumerate(zip(variants, resolved)):
        extension = find_or_add_extension(
            variant, POPULATION_EXT, relative, variant_index, resolver
        )
        if extension is None:
            continue
        for field_name, old_value in values.items():
            new_value = (
                max(minimum, math.floor(old_value * multiplier))
                if old_value > 0
                else 0
            )
            if set_float(extension, field_name, new_value):
                changed = True
                if old_value > 0:
                    values_changed += 1
    return changed, values_changed


def has_positive_effective_population(
    root: ET.Element,
    relative: Path,
    resolver: PopulationResolver,
) -> bool:
    return any(
        value > 0
        for variant in root.findall("variant")
        for value in resolver.variant_values(
            relative, variant.get("name", "default")
        ).values()
    )


def has_positive_entity_population(root: ET.Element) -> bool:
    for extension in root.findall(
        f".//template_reference[@value='{POPULATION_EXT}']"
    ):
        for field_name in ("personnel_pop", "vehicle_pop", "medic_pop"):
            field = extension.find(f"float[@name='{field_name}']")
            if field is None:
                continue
            try:
                if float(field.get("value", "0")) > 0:
                    return True
            except ValueError:
                continue
    return False


def set_team_weapon_entity_pop_zero(
    root: ET.Element,
    relative: Path,
    resolver: PopulationResolver,
) -> bool:
    changed = False
    for variant_index, variant in enumerate(root.findall("variant")):
        extension = find_or_add_extension(
            variant, POPULATION_EXT, relative, variant_index, resolver
        )
        if extension is None:
            continue
        for field_name in ("personnel_pop", "vehicle_pop", "medic_pop"):
            changed |= set_float(extension, field_name, 0)
    return changed


def add_ability(
    root: ET.Element,
    relative: Path,
    ability: str,
    resolver: PopulationResolver,
) -> bool:
    changed = False
    for variant_index, variant in enumerate(root.findall("variant")):
        ability_ext = find_or_add_extension(
            variant,
            r"ebpextensions\ability_ext",
            relative,
            variant_index,
            resolver,
        )
        if ability_ext is None:
            continue
        ability_list = ability_ext.find("list[@name='abilities']")
        if ability_list is None:
            ability_list = ET.SubElement(ability_ext, "list", {"name": "abilities"})
        if any(
            item.get("value") == ability
            for item in ability_list.findall("instance_reference")
        ):
            continue
        ET.SubElement(
            ability_list,
            "instance_reference",
            {
                "name": "ability",
                "value": ability,
                "List.ItemID": signed_crc32(
                    f"{relative}:{ability}:{variant_index}"
                ),
                "List.ListAction": "Append",
            },
        )
        changed = True
    return changed


def is_campaign(relative: Path) -> bool:
    return "campaign" in {part.lower() for part in relative.parts}


def is_recyclable_building(
    relative: Path,
    resolver: PopulationResolver,
    resolving: set[Path] | None = None,
) -> bool:
    lowered = str(relative).lower()
    filename = relative.name.lower()
    if (
        "\\production\\" in lowered
        or "base_defense" in lowered
        or filename.startswith("base_")
        or filename.startswith("tw_base_")
    ):
        return False
    if relative == OBICE_210_RELATIVE:
        return True

    resolving = set() if resolving is None else resolving
    if relative in resolving:
        return False
    resolving.add(relative)
    root = resolver._root(relative)
    if root is None:
        resolving.remove(relative)
        return False

    text = ET.tostring(root, encoding="unicode")
    is_direct_target = bool(
        re.search(r'<enum name="unit_type" value="(?:building|emplacement)"', text)
        and re.search(
            r'<float name="(?:manpower|fuel|munition)" value="(?!0(?:\.0+)?")[0-9.]+"',
            text,
        )
    )
    if is_direct_target or SALVAGE_ABILITY in text:
        resolving.remove(relative)
        return True

    for parent in root.findall("variant/instance_reference[@name='parent_pbg']"):
        parent_value = parent.get("value", "")
        parent_name = Path(parent_value).name.lower()
        is_bunker_family = any(
            marker in parent_name
            for marker in ("bunker", "strong_point", "fighting_position")
        )
        if parent_value and is_bunker_family and is_recyclable_building(
            Path(parent_value + ".xml"), resolver, resolving
        ):
            resolving.remove(relative)
            return True

    resolving.remove(relative)
    return False


def is_recyclable_team_weapon(
    root: ET.Element,
) -> bool:
    """Return true for team-weapon entities that are static build sites.

    Most team weapons are portable/recrewable guns and should only receive the
    population-zero override.  A small number of artillery entities live in
    the team_weapons tree despite being constructed as emplacements; those
    entities expose both the building/emplacement unit type and a
    construction_ext and can safely use the normal emplacement salvage.
    """
    text = ET.tostring(root, encoding="unicode")
    return bool(
        re.search(r'<enum name="unit_type" value="(?:building|emplacement)"', text)
        and re.search(
            r'<template_reference[^>]+value="ebpextensions\\construction_ext"',
            text,
        )
    )


def is_vehicle_factory(relative: Path, text: str) -> bool:
    lowered = str(relative).lower()
    if "\\buildings\\production\\" not in lowered:
        return False
    if relative.name.lower().startswith("hq_"):
        return False
    return bool(re.search(r'value="sbps\\races\\[^"\\]+\\vehicles\\', text))


def is_defensive_population_target(relative: Path) -> bool:
    lowered = str(relative).lower()
    return (
        "base_defense" not in lowered
        and (
            "\\buildings\\defensive\\" in lowered
            or "\\emplacements\\" in lowered
        )
    )


def sanitize_known_stock_validation_issues(
    root: ET.Element,
    relative: Path,
) -> int:
    removed = 0
    if str(relative).lower() == str(PRIEST_RELATIVE).lower():
        for extension in root.findall(
            ".//template_reference[@value='ebpextensions\\entity_blueprint_ext']"
        ):
            for field in list(extension.findall("file[@name='alternate_sua']")):
                if field.get("value", "").lower() == BROKEN_PRIEST_ALTERNATE_SUA:
                    extension.remove(field)
                    removed += 1

    broken_values = BROKEN_STOCK_INSTANCE_REFS.get(relative, frozenset())
    if broken_values:
        lowered_values = {value.lower() for value in broken_values}
        for parent in root.iter():
            for child in list(parent):
                if (
                    child.tag == "instance_reference"
                    and child.get("value", "").lower() in lowered_values
                ):
                    parent.remove(child)
                    removed += 1
    return removed


def main() -> None:
    cli = argparse.ArgumentParser()
    cli.add_argument(
        "--reference-root",
        type=Path,
        default=Path(r"E:\daima\CoH3\_coh3_reference\ReferenceAttributes\instances"),
    )
    cli.add_argument(
        "--project-root",
        type=Path,
        default=Path(r"E:\daima\CoH3\PVE_MINI_TUNING"),
    )
    cli.add_argument(
        "--guid",
        default="6d2c757d3a314c30848317fc666b40d9",
    )
    args = cli.parse_args()

    output_root = args.project_root / "assets" / "attrib" / "instances"
    population_resolver = PopulationResolver(args.reference_root)
    trees: dict[Path, ET.ElementTree] = {}
    reasons: dict[Path, set[str]] = {}

    def edit(relative: Path) -> ET.ElementTree:
        if relative not in trees:
            trees[relative] = load_tree(args.reference_root / relative)
        return trees[relative]

    def mark(relative: Path, reason: str) -> None:
        reasons.setdefault(relative, set()).add(reason)

    for race in RACES:
        # Every infantry model costs exactly one population. Squad-level flat
        # population is cleared so a six-model squad costs six population.
        infantry_ebps = args.reference_root / "ebps" / "races" / race / "infantry"
        if infantry_ebps.exists():
            for source in infantry_ebps.rglob("*.xml"):
                relative = source.relative_to(args.reference_root)
                if is_campaign(relative):
                    continue
                tree = edit(relative)
                if set_infantry_entity_pop(
                    tree.getroot(), relative, population_resolver
                ):
                    mark(relative, "infantry-entity-pop=1")

        for category in ("infantry", "team_weapons"):
            squad_root = args.reference_root / "sbps" / "races" / race / category
            if not squad_root.exists():
                continue
            for source in squad_root.rglob("*.xml"):
                relative = source.relative_to(args.reference_root)
                if is_campaign(relative):
                    continue
                tree = edit(relative)
                if clear_squad_extra_pop(
                    tree.getroot(), relative, population_resolver
                ):
                    mark(relative, "squad-extra-pop=0")

        # A few emplacement and scripted squad-size blueprints carry their own
        # fixed squad population outside the normal infantry/team-weapon trees.
        # Only override files that actually declare a positive value.
        for category in ("emplacements", "squad_size_variants"):
            squad_root = args.reference_root / "sbps" / "races" / race / category
            if not squad_root.exists():
                continue
            for source in squad_root.rglob("*.xml"):
                relative = source.relative_to(args.reference_root)
                if is_campaign(relative):
                    continue
                source_tree = load_tree(source)
                if (
                    category == "emplacements"
                    and not has_positive_squad_extra_pop(source_tree.getroot())
                ):
                    continue
                tree = edit(relative)
                if clear_squad_extra_pop(
                    tree.getroot(), relative, population_resolver
                ):
                    mark(relative, "special-squad-extra-pop=0")

        vehicle_root = args.reference_root / "ebps" / "races" / race / "vehicles"
        if vehicle_root.exists():
            for source in vehicle_root.rglob("*.xml"):
                relative = source.relative_to(args.reference_root)
                if is_campaign(relative) or relative in UNUSED_BROKEN_VEHICLES:
                    continue
                tree = edit(relative)
                changed, count = discount_effective_population(
                    tree.getroot(), relative, population_resolver, 0.5
                )
                if changed:
                    mark(relative, f"vehicle-pop-half({count})")

        team_weapon_root = (
            args.reference_root / "ebps" / "races" / race / "team_weapons"
        )
        if team_weapon_root.exists():
            for source in team_weapon_root.rglob("*.xml"):
                relative = source.relative_to(args.reference_root)
                if is_campaign(relative):
                    continue
                tree = edit(relative)
                if is_recyclable_team_weapon(tree.getroot()):
                    if add_ability(
                        tree.getroot(),
                        relative,
                        SALVAGE_ABILITY,
                        population_resolver,
                    ):
                        mark(relative, "team-weapon-static-salvage")
                if not has_positive_effective_population(
                    tree.getroot(), relative, population_resolver
                ):
                    continue
                if set_team_weapon_entity_pop_zero(
                    tree.getroot(), relative, population_resolver
                ):
                    mark(relative, "team-weapon-entity-pop-zero")

        race_ebps = args.reference_root / "ebps" / "races" / race
        for category in ("buildings", "emplacements"):
            search_root = race_ebps / category
            if not search_root.exists():
                continue
            for source in search_root.rglob("*.xml"):
                relative = source.relative_to(args.reference_root)
                if is_campaign(relative) or relative in UNUSED_BROKEN_DEFENSIVE:
                    continue
                text = source.read_text(encoding="utf-8")
                if is_defensive_population_target(relative):
                    tree = edit(relative)
                    changed, count = discount_effective_population(
                        tree.getroot(), relative, population_resolver, 0.5
                    )
                    if changed:
                        mark(relative, f"defense-pop-half({count})")
                if is_recyclable_building(relative, population_resolver):
                    tree = edit(relative)
                    if add_ability(
                        tree.getroot(),
                        relative,
                        SALVAGE_ABILITY,
                        population_resolver,
                    ):
                        mark(relative, "building-salvage")
                if is_vehicle_factory(relative, text):
                    tree = edit(relative)
                    if add_ability(
                        tree.getroot(),
                        relative,
                        VEHICLE_WITHDRAW_ABILITY,
                        population_resolver,
                    ):
                        mark(relative, "vehicle-withdraw")

    for relative, tree in trees.items():
        sanitized = sanitize_known_stock_validation_issues(tree.getroot(), relative)
        if sanitized:
            mark(relative, f"stock-validation-sanitize({sanitized})")

    # This directory is fully generator-owned. Remove overrides that were
    # required by an older rule but are no longer needed, otherwise stale XML
    # continues overriding stock data after regeneration.
    for existing in output_root.rglob("*.xml"):
        relative = existing.relative_to(output_root)
        if relative not in reasons:
            existing.unlink()

    for relative, tree in trees.items():
        if relative in reasons:
            write_tree(tree, output_root / relative)

    attrib_root = args.project_root / "assets" / "attrib"
    attrib_root.mkdir(parents=True, exist_ok=True)
    index = (
        f'<mod guid="{args.guid}" '
        'locdb_path="..\\locdb\\PVE_MINI_TUNING.locdb" '
        'override_instances="True">\n</mod>\n'
    )
    (attrib_root / "PVE_MINI_TUNING.xml").write_text(index, encoding="utf-8")

    counts: dict[str, int] = {}
    for file_reasons in reasons.values():
        for reason in file_reasons:
            key = reason.split("(", 1)[0]
            counts[key] = counts.get(key, 0) + 1
    print(f"Generated {len(reasons)} override files")
    for key in sorted(counts):
        print(f"  {key}: {counts[key]}")


if __name__ == "__main__":
    main()
