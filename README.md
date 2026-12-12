# The Car Engine

A vehicle datapack designed to be lightweight, customizable, and multiplayer friendly.

This fork is updated for **Minecraft Java Edition 26.4**.

## Compatibility

- Minecraft Java Edition: **26.4**
- Data pack format: **129**
- Resource pack format: **104**
- Java requirement: Minecraft 26.4's bundled Java runtime (Java 25)

The datapack and resource pack are packaged separately because Java Edition uses different format ranges for each pack type.

## Install the data pack

1. Download this repository or its source archive.
2. Place the repository folder, or a ZIP containing `pack.mcmeta` and `data/` at its root, in your world's `datapacks` folder.
3. Run `/reload`, then check `/datapack list`.
4. Use the datapack's documented enable and vehicle commands in-game. The optional shortcut book can be generated with `/function tce:book`. 

## Install the resource pack

1. Open the `resource-pack/` directory.
2. ZIP its contents, not the directory wrapper. The ZIP root must contain `pack.mcmeta`, `pack.png`, and `assets/`.
3. Place the ZIP in `.minecraft/resourcepacks` and enable it in Options → Resource Packs.
4. Keep the resource pack enabled while using the datapack. Vehicle models and item visuals depend on it.

## Updating from an older TCE version

Back up your world first. Replace the old datapack with this version, install the matching resource pack, and run `/reload`. If you are updating an existing world, test vehicle spawning, driving, recoloring, pickup/relocation, and configuration input in a copy of the world before using it on a live server.

## Development checks

The repository includes automated static and runtime validation. GitHub Actions checks JSON syntax, function references, model and texture references, exact parity between the development assets and distributable resource pack, and both pack formats. It also downloads the latest stable release listed by Mojang, verifies the server JAR checksum, and starts the official dedicated server to confirm that the datapack loads. A weekly scheduled run detects when a newer stable Minecraft release requires another compatibility update.

## Important technical note

A Minecraft Java datapack does not call Java Edition's internal Java APIs directly. It uses vanilla datapack systems such as functions, commands, item components, advancements, predicates, storage, and resource-pack model definitions. This update targets the latest supported vanilla datapack/resource-pack formats rather than introducing a mod or plugin API dependency.

## Credits and license

Original datapack by the TCE team. This fork retains the upstream MIT license. See [LICENSE](LICENSE).
