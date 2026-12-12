#!/usr/bin/env python3
"""Static validation for The Car Engine datapack/resource pack."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
errors: list[str] = []


def fail(message: str) -> None:
    errors.append(message)


def load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        fail(f"{path.relative_to(ROOT)}: invalid JSON: {exc}")
        return None


def resource_path(identifier: str, folder: str, suffix: str) -> Path:
    namespace, separator, name = identifier.partition(":")
    if not separator:
        namespace, name = "minecraft", identifier
    return ROOT / "assets" / namespace / folder / (name + suffix)


json_roots = [ROOT / "data", ROOT / "assets", ROOT / "resource-pack" / "assets"]
json_files = sorted(
    path for base in json_roots if base.exists() for path in base.rglob("*.json")
)
for path in json_files:
    load_json(path)


def check_format(path: Path, expected: int) -> None:
    value = load_json(path)
    if not isinstance(value, dict) or not isinstance(value.get("pack"), dict):
        fail(f"{path.relative_to(ROOT)}: missing pack object")
        return
    pack = value["pack"]
    if pack.get("min_format") != expected or pack.get("max_format") != expected:
        fail(f"{path.relative_to(ROOT)}: expected min_format/max_format {expected}")


check_format(ROOT / "pack.mcmeta", 129)
check_format(ROOT / "resource-pack" / "pack.mcmeta", 104)

# The root assets directory is kept as a convenient development copy. The
# distributable resource pack must contain an identical copy, not stale files.
source_assets = ROOT / "assets"
pack_assets = ROOT / "resource-pack" / "assets"
if not source_assets.is_dir() or not pack_assets.is_dir():
    fail("missing root assets/ or resource-pack/assets/ directory")
else:
    source_files = {p.relative_to(source_assets) for p in source_assets.rglob("*") if p.is_file()}
    pack_files = {p.relative_to(pack_assets) for p in pack_assets.rglob("*") if p.is_file()}
    if source_files != pack_files:
        missing = sorted(str(p) for p in source_files - pack_files)
        extra = sorted(str(p) for p in pack_files - source_files)
        if missing:
            fail("resource pack is missing mirrored assets: " + ", ".join(missing[:20]))
        if extra:
            fail("resource pack contains non-mirrored assets: " + ", ".join(extra[:20]))
    for relative in sorted(source_files & pack_files):
        if (source_assets / relative).read_bytes() != (pack_assets / relative).read_bytes():
            fail(f"resource pack asset differs from root copy: {relative.as_posix()}")

function_files = {
    p.relative_to(ROOT / "data").as_posix()[:-len(".mcfunction")]
    for p in (ROOT / "data").rglob("*.mcfunction")
}
tag_files = {
    p.relative_to(ROOT / "data").as_posix()[:-len(".json")]
    for p in (ROOT / "data").rglob("tags/function/*.json")
}
function_ref = re.compile(r"\bfunction\s+(#?)([a-z0-9_.-]+):([a-z0-9_./$()-]+)")
for path in sorted((ROOT / "data").rglob("*.mcfunction")):
    text = path.read_text(encoding="utf-8")
    for number, line in enumerate(text.splitlines(), 1):
        if line.lstrip().startswith("#"):
            continue
        if '"text"' in line and ("tellraw " in line or "title " in line):
            fail(f"{path.relative_to(ROOT)}:{number}: legacy JSON text component syntax")
        if "clickEvent" in line or "hoverEvent" in line:
            fail(f"{path.relative_to(ROOT)}:{number}: use snake_case text component event keys")
        if "hover_event" in line and "contents" in line:
            fail(f"{path.relative_to(ROOT)}:{number}: show_text hover_event uses the text field")
        if re.search(r'minecraft:item_name="\{', line) or re.search(r'minecraft:lore=\["\{', line):
            fail(f"{path.relative_to(ROOT)}:{number}: item text components must use SNBT compounds")
        for match in function_ref.finditer(line):
            is_tag, namespace, name = match.groups()
            if "$(" in name:
                continue
            resolved = f"{namespace}/tags/function/{name}" if is_tag else f"{namespace}/function/{name}"
            if resolved not in (tag_files if is_tag else function_files):
                fail(f"{path.relative_to(ROOT)}:{number}: unresolved {'function tag' if is_tag else 'function'} {namespace}:{name}")

for path in sorted((ROOT / "data").rglob("*.json")):
    obj = load_json(path)
    if not isinstance(obj, dict):
        continue
    rewards = obj.get("rewards")
    if isinstance(rewards, dict) and isinstance(rewards.get("function"), str):
        namespace, _, name = rewards["function"].partition(":")
        if f"{namespace}/function/{name}" not in function_files:
            fail(f"{path.relative_to(ROOT)}: unresolved reward function {rewards['function']}")
    if path.parts[-3:-1] == ("tags", "function") and isinstance(obj.get("values"), list):
        for value in obj["values"]:
            if not isinstance(value, str) or value.startswith("#"):
                continue
            namespace, _, name = value.partition(":")
            if f"{namespace}/function/{name}" not in function_files:
                fail(f"{path.relative_to(ROOT)}: unresolved function tag value {value}")


def model_exists(identifier: str) -> bool:
    namespace, separator, name = identifier.partition(":")
    if not separator:
        namespace, name = "minecraft", identifier
    # Vanilla builtin models are supplied by the game, not this resource pack.
    if namespace == "minecraft":
        return True
    return (source_assets / namespace / "models" / (name + ".json")).is_file()


for path in sorted(source_assets.rglob("*.json")):
    obj = load_json(path)
    if not isinstance(obj, dict):
        continue
    if path.parent.name == "items":
        def visit(value):
            if isinstance(value, dict):
                if value.get("type") == "minecraft:model" and isinstance(value.get("model"), str):
                    if not model_exists(value["model"]):
                        fail(f"{path.relative_to(ROOT)}: missing model {value['model']}")
                for child in value.values():
                    visit(child)
            elif isinstance(value, list):
                for child in value:
                    visit(child)
        visit(obj)
    if path.parent.name == "atlases":
        for source in obj.get("sources", []):
            if source.get("type") == "single" and isinstance(source.get("resource"), str):
                texture = resource_path(source["resource"], "textures", ".png")
                if not texture.is_file():
                    fail(f"{path.relative_to(ROOT)}: missing atlas texture {source['resource']}")
    if path.parent.name == "models":
        parent = obj.get("parent")
        if isinstance(parent, str) and ":" in parent and not model_exists(parent):
            fail(f"{path.relative_to(ROOT)}: missing parent model {parent}")
        textures = obj.get("textures")
        if isinstance(textures, dict):
            for key, value in textures.items():
                if not isinstance(value, str) or value.startswith("#"):
                    continue
                namespace = value.partition(":")[0] if ":" in value else "minecraft"
                if namespace != "minecraft":
                    texture = resource_path(value, "textures", ".png")
                    if not texture.is_file():
                        fail(f"{path.relative_to(ROOT)}: missing texture {value} (key {key})")

if errors:
    print("Validation failed:")
    for error in errors:
        print(f" - {error}")
    sys.exit(1)

function_count = len(function_files)
print(
    f"Validated {len(json_files)} JSON files, {function_count} functions, "
    "resource-pack asset parity, model/texture references, and both 26.4 pack manifests."
)
