from __future__ import annotations

import argparse
import copy
import re
import zlib
from pathlib import Path
import xml.etree.ElementTree as ET


RACES = ("american", "british_africa", "german", "afrika_korps")
SALVAGE_ABILITY = r"abilities\races\common\buildings\salvage_emplacement_common"
INFANTRY_WITHDRAW_ABILITY = r"abilities\races\common\buildings\withdraw_infantry"
VEHICLE_WITHDRAW_ABILITY = r"abilities\races\british\building\withdraw_and_refit_tanks_uk"
HQ_PATHS = (
    Path(r"ebps\races\american\buildings\production\hq_us.xml"),
    Path(r"ebps\races\german\buildings\production\hq_ger.xml"),
    Path(r"ebps\races\afrika_korps\buildings\production\hq_ak.xml"),
    Path(r"ebps\races\british_africa\buildings\production\hq_africa_uk.xml"),
)


def signed_crc32(text: str) -> str:
    value = zlib.crc32(text.encode("utf-8"))
    if value >= 2**31:
        value -= 2**32
    return str(value)


def add_abilities(root: ET.Element, relative: Path, abilities: tuple[str, ...]) -> bool:
    changed = False
    for variant_index, variant in enumerate(root.findall("variant")):
        extensions = variant.find("list[@name='extensions']")
        if extensions is None:
            continue

        ability_ext = None
        for extension in extensions.findall("template_reference"):
            if extension.get("value") == r"ebpextensions\ability_ext":
                ability_ext = extension
                break

        if ability_ext is None:
            ability_ext = ET.Element(
                "template_reference",
                {
                    "name": "exts",
                    "value": r"ebpextensions\ability_ext",
                    "List.ItemID": signed_crc32(f"{relative}:ability_ext:{variant_index}"),
                },
            )
            ET.SubElement(ability_ext, "list", {"name": "abilities"})
            extensions.append(ability_ext)

        ability_list = ability_ext.find("list[@name='abilities']")
        if ability_list is None:
            ability_list = ET.SubElement(ability_ext, "list", {"name": "abilities"})

        existing = {
            item.get("value")
            for item in ability_list.findall("instance_reference")
            if item.get("name") == "ability"
        }
        for ability in abilities:
            if ability in existing:
                continue
            ET.SubElement(
                ability_list,
                "instance_reference",
                {
                    "name": "ability",
                    "value": ability,
                    "List.ItemID": signed_crc32(f"{relative}:{ability}:{variant_index}"),
                    "List.ListAction": "Append",
                },
            )
            changed = True

    return changed


def load_source_or_override(reference_root: Path, output_root: Path, relative: Path) -> ET.ElementTree:
    override = output_root / relative
    source = override if override.exists() else reference_root / relative
    parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True))
    return ET.parse(source, parser=parser)


def write_tree(tree: ET.ElementTree, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    ET.indent(tree, space="\t")
    tree.write(destination, encoding="utf-8", xml_declaration=False, short_empty_elements=True)


def is_recyclable_building(path: Path, text: str) -> bool:
    lowered = str(path).lower()
    filename = path.name.lower()
    if (
        "\\production\\" in lowered
        or "base_defense" in lowered
        or filename.startswith("base_")
        or filename.startswith("tw_base_")
    ):
        return False
    if "salvage_" in text.lower():
        return False
    if not re.search(r'<enum name="unit_type" value="(?:building|emplacement)"', text):
        return False
    return bool(
        re.search(
            r'<float name="(?:manpower|fuel|munition)" value="(?!0(?:\.0+)?")[0-9.]+"',
            text,
        )
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--reference-root",
        type=Path,
        default=Path(r"E:\daima\CoH3\_coh3_reference\ReferenceAttributes\instances"),
    )
    parser.add_argument(
        "--project-root",
        type=Path,
        default=Path(r"C:\Users\ASUS\Documents\PVE_MINI_MOD"),
    )
    args = parser.parse_args()

    output_root = args.project_root / "assets" / "attrib" / "instances"
    changed_buildings: list[Path] = []

    for race in RACES:
        race_root = args.reference_root / "ebps" / "races" / race
        search_roots = (race_root / "buildings" / "defensive", race_root / "emplacements")
        for search_root in search_roots:
            if not search_root.exists():
                continue
            for source in search_root.rglob("*.xml"):
                relative = source.relative_to(args.reference_root)
                text = source.read_text(encoding="utf-8")
                if not is_recyclable_building(relative, text):
                    continue
                tree = load_source_or_override(args.reference_root, output_root, relative)
                if add_abilities(tree.getroot(), relative, (SALVAGE_ABILITY,)):
                    write_tree(tree, output_root / relative)
                    changed_buildings.append(relative)

    changed_hqs: list[Path] = []
    for relative in HQ_PATHS:
        tree = load_source_or_override(args.reference_root, output_root, relative)
        if add_abilities(
            tree.getroot(),
            relative,
            (INFANTRY_WITHDRAW_ABILITY, VEHICLE_WITHDRAW_ABILITY),
        ):
            write_tree(tree, output_root / relative)
            changed_hqs.append(relative)

    print(f"Added salvage ability to {len(changed_buildings)} building blueprints")
    for item in changed_buildings:
        print(f"  salvage: {item}")
    print(f"Added withdraw abilities to {len(changed_hqs)} headquarters blueprints")
    for item in changed_hqs:
        print(f"  withdraw: {item}")


if __name__ == "__main__":
    main()
