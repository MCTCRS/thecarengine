#!/usr/bin/env python3
"""Static validation for The Car Engine datapack/resource pack (Minecraft Java 26.4)."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
errors: list[str] = []
json_files = sorted(
    p for base in (ROOT / "data", ROOT / "assets", ROOT / "resource-pack" / "assets")
    if base.exists() for p in base.rglob("*.json")
)

def fail(message: str) -> None:
    errors.append(message)

def load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        fail(f"{path.relative_to(ROOT)}: invalid JSON: {exc}")
        return None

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
    namespace, sep, name = identifier.partition(":")
    if not sep:
        namespace, name = "minecraft", identifier
    return (ROOT / "assets" / namespace / "models" / (name + ".json")).is_file()

for path in sorted((ROOT / "assets").rglob("*.json")):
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
                namespace, sep, name = source["resource"].partition(":")
                if not sep:
                    namespace, name = "minecraft", source["resource"]
                texture = ROOT / "assets" / namespace / "textures" / (name + ".png")
                if not texture.is_file():
                    fail(f"{path.relative_to(ROOT)}: missing atlas texture {source['resource']}")

if errors:
    print("Validation failed:")
    for error in errors:
        print(f" - {error}")
    sys.exit(1)

print(f"Validated {len(json_files)} JSON files, {len(function_files)} functions, and both 26.4 pack manifests.")
