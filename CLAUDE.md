# AMC TACZ Loot — working rules and current state

## Working rules (mandatory; chosen by the user on 13 Nov 2026, same as the Abandoned Modern City project)
1. **Ask along the way**: design decisions, numbers and style belong to the user; when there is more than one solution,
   present options.
2. **Build the `.jar` after every small/medium change** (`./gradlew build` → `build/libs/`) and say what changed in it.
3. **GitHub** (`gh`): frequent, clear commits; update the repository with every testable jar (push only when the user
   asks).
4. **Iterative**: small, testable steps; at the end of each one, a summary + the recommended next step.
5. **Do not move to the next step before the user tests and approves the current one.**
6. **Documentation always up to date** (this file, `README.md`) in the same commit as the change.
The user is not a programmer: explain in plain language. The user's own global rules (`~/.claude/CLAUDE.md`) also apply.

## What it is
A loot mod whose loot is **data-only** (NeoForge 1.21.1, `modLoader="javafml"` since 26 Nov 2026: a small CLIENT-ONLY Java part in
`src/main/java/com/amctaczloot/`, `@Mod(dist = Dist.CLIENT)`, not loaded on a dedicated server by design), mod id `amctaczloot`, that adds loot to the
Abandoned Modern City (AMC) container tables (`abandonedmoderncity:chests/<theme>/<chest|barrel|pot>[_hard]`): TACZ
guns, ammo, attachments and ammo boxes; LesRaisins healing, grenades, C4 and melee weapons; optional items from First
Aid, Sophisticated Backpacks and TCT Flashlight. It also **overrides the 36 AMC tables with junk only**, so no useful
vanilla item is left. Themes: building, police_station, pharmacy, house, workshop, gas_station. Decorated pots get
nothing from the mod. The history of every decision (13 to 18 Nov 2026) is in `docs/HISTORY.md`.

## Current state (version 1.0.0, the first public release; 18 Nov 2026)
- Versions 1.0.0 to 1.1.2 mentioned in `docs/HISTORY.md` were **internal test versions** (private releases, never downloaded by
  anyone else); their releases and tags are to be deleted before the public 1.0.0 is published (user's decision, 18 Nov 2026).
- Mod icon: `src/main/resources/icon.png` (512x512, transparent), referenced by `logoFile` in `neoforge.mods.toml`.
- **Requires** AMC 1.0.0+ (`[1.0.0,)`; the game refuses to load the mod with AMC 0.1.0, tested), TACZ 1.2.0+,
  LesRaisins 0.4.3+. **Optional**: First Aid 1.3.5+, Sophisticated Backpacks 3.26.21+ (needs NeoForge 21.1.229+), TCT
  Flashlight 5.0+. Author `RakkuLyc`, license MIT (`LICENSE`).
- **All numbers live in the top block of `tools/gen_loot.py`**; the loot values per item are summarized in `README.md`.
  Main values (per container, Luck 0, chest / hard chest): guns building 16.8% / 28.1%, police station 33.6% / 56.2%;
  attachments = 1.2x guns; ammo 65% / 100% in building and police station (1 to 5 stacks), workshop 5% / 8.8%; ammo boxes
  1 in 14 / 20 / 30 (building, police station); healing (LesRaisins + First Aid, 16 items) BY LEVEL, 1 in 21.7 / 43.5 / 70 / 100 / 200 / 250 per item (Comum / Incomum / Raro / Muito raro / Épico / Lendário;
  `HEAL_ONE_IN`, `HEAL_LEVEL`; pharmacy frozen at 4.0-15%), none in workshop, gas station, police station; M67/RGN/C4 9.2/4.1/4.1% in buildings (C4 1 to 4),
  2x in the police station; melee 1 in 50/50/72 (dagger, karambit, bat) everywhere except the pharmacy; milk 4% (building, house; category Rare), bread 16%
  (house; category Common) (the category of the food is a label only, `FOOD[...]["level"]`, no weight); workshop tools 1.0/1.0/0.05%; backpacks 1 in 20.8/32/51.2/72/91.2 (upgrades 1 in 26 to 79) and flashlights 1 in 10/16/16 (houses). Barrels:
  per-item chances halved, except backpacks (same as chests); guns/ammo/attachments much rarer (RATES).
- Gun rarity: 7 categories (`GUN_CAT_ONE_IN`) x 5 levels (`GUN_LEVELS`, `LEVEL_W` 16/8/4/2/1). Calibers by level
  (`docs/ammo_rarity.json`, `AMMO_LEVEL_W`, 22 calibers, .50 BMG 21-30 rounds; no Legendary ammo); attachments by level (100 items,
  `docs/attachments_rarity.json`, `ATT_LEVEL_W`). Guns spawn with half a magazine (minigun 0).
- The level names in the data stay in Portuguese (Comum, Incomum, Raro, Épico, Lendário, Mítico, Sem raridade =
  Common, Uncommon, Rare, Epic, Legendary, Mythic, unrated): the generator reads them from `docs/*.json`.
- **Source of the levels (26 Nov 2026):** the user's rarity structures (concrete color above each chest; a DOUBLE chest counts
  as one block) are in `~/.local/share/ElyPrismLauncher/instances/MAZ_2.0.0/minecraft/saves/Loot eu/generated/minecraft/structures/`
  (`pistols rifles shotguns smgs snipers machinegun heavy ammo attachments miras`; `cura` and `base` hold the healing items and the
  color legend). `python3 -I tools/att_from_nbt.py <folder>` is a dry run (prints the diff and the `GUN_LEVELS` and `HEAL_LEVEL` blocks; needs `cura.nbt` too); `--write`
  rewrites `docs/ammo_rarity.json` and `docs/attachments_rarity.json`. The `.nbt` are NOT in the repository (a copy was lost once on
  19 Nov 2026; the JSON are the fallback). `blue_concrete` = the new level "Muito raro" (between Rare and Epic), only in `cura.nbt`, which sets the healing levels (`HEAL_LEVEL`). Removed from the loot on 26 Nov 2026 (not in the files): gun taurus943 (`GUN_EXCLUDED`; m1897 was removed too but the user put it back as Raro on 26 Nov 2026, see below), ammo 22wmr,
  5 lasers, muzzle_brake_cthulhu, scopes 1866_4x/1873_6x/98k/retro_2x; new: stock_moe (Uncommon). No attachment is unrated any more.
  **`tacz:m1897` (shotgun, Raro) is in `GUN_LEVELS` BY HAND**: it is not in the user's `.nbt` files (he forgot it), so `tools/att_from_nbt.py`'s printed `GUN_LEVELS` block does not list it; keep it when pasting that block.
- **Pre-release review (18 Nov 2026)**, branch `revisao-pre-lancamento`, not merged or pushed: bugs fixed (RCON reading
  of long replies, sampler with exact counts, tools writing `docs/` from any folder), automated tests, Gradle
  distribution checksum, dead code removed, `gen_loot.py` reorganized and translated, containers re-measured with AMC
  1.0.0, English documentation. The loot did not change (the 128 generated files are identical; only `mods.toml` changed:
  author, AMC range, version). Pending for the user: merge, push, deleting the old internal releases/tags, release 1.0.0, repository visibility, and the final
  rewrite of the commit email (needs a force push and moving the release tags).

## Verified facts (checked in the jars, the Minecraft source or in game; details in `docs/HISTORY.md`)
- Injection: `neoforge:add_table` global loot modifiers filtered by `neoforge:loot_table_id`, listed in
  `data/neoforge/loot_modifiers/global_loot_modifiers.json` (`replace:false`). The AMC tables are overridden by path;
  `mods.toml` declares `ordering="AFTER"` for the AMC.
- TACZ items are generic (`tacz:modern_kinetic_gun`, `tacz:ammo`, `tacz:attachment`, `tacz:ammo_box`) with the id in
  `minecraft:custom_data` (`GunId`, `AmmoId`, `AttachmentId`, `Level`). **Numbers another mod reads must be written as
  SNBT text**: a small JSON number becomes a byte (`5b`) and TACZ only reads `GunCurrentAmmoCount` as an integer (the
  empty-magazine bug of 1.0.0).
- LesRaisins: `lrtactical:consumable` (`ConsumableId`), `lrtactical:throwable` (`ThrowableId`), `lrtactical:melee`
  (`MeleeWeaponId`). Grenade max stack 3, C4 1. First Aid items are plain `firstaid:<id>` (max stack 16).
- Optional mods: the table AND the loot modifier need `neoforge:conditions` `mod_loaded`; without the mod the server
  starts normally and nothing from it appears (tested).
- Luck: effective weight = `floor(weight + quality*Luck)`, rolls = `rolls + floor(bonus_rolls*Luck)`; `quality` is 25%
  of the weight per level. `random_chance` ignores Luck. The console `/loot` and RCON tests are always Luck 0.
- A container with more stacks than slots keeps the first ones and loses the excess, picked at random
  (`LootTable.fill`). Dispensers and droppers (9 slots) get the AMC `barrel` table: worst case about 1 in 300,000;
  chests and barrels (27 slots) not affected in practice. Pots: `unpackLootTable(null)` (no Luck, 1 slot): left out.
- RCON (`RconClient`): the server reads one packet per network read and splits replies longer than 4096 bytes;
  `tools/rconlib.py` handles both.
- In a real chest Minecraft splits stacks into pieces over random slots (`shuffleAndSplitItems`); `/loot insert` does
  not, and it merges equal stacks.

## How to test
- **Automated tests (no server):** `python3 -m unittest -v` (`tests/test_loot.py`: files (data + rarity.json) = generator, determinism, every loot item has exactly one rarity level,
  table structure, optional-mod conditions, loot modifiers, the 36 AMC tables, IDs in the catalogs, chance of each item
  = configuration, 9-slot overflow below 1 in 2,000).
- **Java lookup test (no game; also run by `python3 -m unittest` via `tests/test_rarity_lookup.py`, skipped if javac/gson are missing):** `RarityTable` (pure logic, no Minecraft classes) is run on the real `rarity.json` by `tests/java/RarityTableCheck.java`:
  `G=$(find ~/.gradle -name 'gson-2*.jar' ! -name '*sources*' | head -1); O=$(mktemp -d); JH=/usr/lib/jvm/java-21-openjdk; $JH/bin/javac -cp $G -d $O src/main/java/com/amctaczloot/Rarity.java src/main/java/com/amctaczloot/RarityTable.java tests/java/RarityTableCheck.java && $JH/bin/java -cp $G:$O com.amctaczloot.RarityTableCheck src/main/resources/assets/amctaczloot/rarity.json`
  (prints "all passed"). Run it after ANY change to `RarityTable`/`Rarity`/`rarity.json`. Everything that touches Minecraft classes (`RarityData`, `SlotColors`, tooltip) can only be checked in game.
- **Generator:** `python3 -I tools/gen_loot.py` (preview), `--write` (rewrites the data and runs `check()`).
- **Build:** `JAVA_HOME=/usr/lib/jvm/java-21-openjdk ./gradlew build -Dorg.gradle.java.installations.paths=$JAVA_HOME`
  (the system's default Java is 27, too new for Gradle). Never ship a jar built right after a `-Pneo_version` run
  without checking `META-INF/neoforge.mods.toml` (`versionRange="[21.1.219,)"`).
- **Test server:** `run/mods/` holds the AMC 1.0.0 jar (`../AbandonedModernCity/build/libs/`), TACZ, LesRaisins, First
  Aid, Sophisticated Backpacks + Core and TCT Flashlight + Core (`run/` is not versioned). With the optional mods start
  it with `./gradlew runServer -Pneo_version=21.1.264` (same Java options); RCON on 127.0.0.1:25575, password `teste`
  (or the `AMC_RCON_PASSWORD` environment variable). Commands: `python3 -I tools/rcon.py "<command>" ...`.
  **Always stop it with `python3 -I tools/rcon.py stop`** and check that port 25575 is free (`ss -ltn`).
  **Never kill the user's Minecraft (the Prism launcher shows up as `bootstraplauncher`).**
- **Chance per item:** `python3 -I tools/sample_items.py <theme/tier> [N] [filter] [--json out.json]` (exact counts; ammo
  boxes per level `#L0/#L1/#L2`; raw `GunCurrentAmmoCount` text). Luck 0 only.
- **Real Luck** only in game: `/amcs spawn police_station abandoned_police_station` twice, far apart, and open one with
  `/effect give @s minecraft:luck infinite 2`.
- Chunks generated before an AMC change keep the old table ids; opened containers have no table: test in a new world
  or with `/amcs spawn`.
- Known unrelated warning: `Couldn't load tag minecraft:placeable ... tacz:blood_strike_1`.

## Visual rarity (client-only Java; stages 2, 3 and 4 of 5 done, 26 Nov 2026)
- Level names the PLAYER sees come from `assets/amctaczloot/lang/*.json` (`rarity.amctaczloot.level.<id>`, ids in `LEVEL_IDS`: common, uncommon, rare,
  very_rare, epic, legendary, mythic; en_us is the fallback, pt_br included). The Portuguese names stay only as keys in the data/generator (user's fix, 26 Nov 2026:
  the public release must not show Portuguese names in an English game). Any new level or language needs the lang keys (a test checks en_us and pt_br).
- `AmcTaczLootClient` (entry point, client only), `RarityData` (Minecraft side: reads `rarity.json` on every resource reload, `RarityData.of(stack)` = level or
  null, catches errors), `RarityTable` (pure lookup logic + JSON parsing, testable without the game), `Rarity` (id + color), `SlotColors` (stage 3). Stage 2 = tooltip line "Raridade: X" (`assets/amctaczloot/lang/`, `tooltip.amctaczloot.rarity`) below the item name and
  the tooltip border in the level color (gradient to 60% brightness). Missing/broken `rarity.json`: one log warning, no colors, no crash.
- Verified (26 Nov 2026): compiles; the dedicated server (`runServer`, NeoForge 21.1.264 + all mods) starts normally and loot samples are normal;
  NeoForge source: a connection is refused only for missing NON-optional network payloads (`NetworkRegistry`), and this mod registers none, so
  a player without the mod can join (read in the source, NOT tested with a real client). The tooltip itself: NOT tested in game yet.
- Stage 3 (`SlotColors`): gradient (bottom 95% -> transparent at 22% of the slot height, `fillGradient`), Comum colored, drawn in `ContainerScreenEvent.Render.Background`
  (after the screen texture, before the items; absolute coordinates: `getGuiLeft()+slot.x`). Applies to every `AbstractContainerScreen` (inventory, chests, creative, ...).
  **Sophisticated Backpacks storage is NOT colored (verified in the bytecode of Sophisticated Core 1.5.35):** its `InventoryScrollPanel` draws the slots inside a
  scissor AFTER the event and its `drawBackground` calls `drawSlotBg` (opaque slot texture) over them, and rows scrolled out of view keep active slots outside the panel.
  So on a screen with a `ScrollPanel` child only slots of the player `Inventory` are colored (SB upgrade slots too are left out). Options for later: translucent overlay in
  `Render.Foreground` (tints the item) or an `ItemDecorator` (z-order behind the item untested). Do NOT touch `StorageScreenBase.setSlotDecorationRenderer` (single static slot).
- Stage 4 (`HotbarColors`): the hotbar (9 slots + offhand) gets EXACTLY the inventory gradient (user: "deixe o degradê e as cores igual a do inventário"; the two earlier versions drawn BEHIND the bar
  with alpha 0 -> 0xFF and then 0x80 -> 0xFF were "fracas demais", the bar texture darkens them). Now `RenderGuiLayerEvent.Post` of `VanillaGuiLayers.HOTBAR`, z -50 relative to the layer: nearer than the
  bar sprite (z -90), farther than the items (about +150), depth test is on during the HUD (`Gui.render`), so the depth buffer should hide the gradient behind item pixels. HYPOTHESIS until the user sees
  it; if the gradient tints the item instead, draw the item again over it. Geometry from `Gui.renderItemHotbar`. `SlotColors` and `HotbarColors` catch `RuntimeException`, log once and switch themselves off.
  `./gradlew runClient -Pneo_version=21.1.264` opens a test client (user `Dev`, `run/`, same mods as the server; no IPN/ImmediatelyFast/resource packs). Never `kill` after `pgrep -f` of a pattern that is in your own
  shell command line (it matches the shell itself): use `ps -eo pid,args | grep "[p]attern"`.
- Comum is the WHITE concrete color `CFD5D6` (was light gray `9D9D97`, almost the slot's own gray `8B8B8B`; user: "deixar o Comum visível", 26 Nov 2026). Items without rarity still get no color.
- Next: 5 (docs: README/CLAUDE.md/Modrinth text no longer "data-only"), then port to the Personal repository.

## Generator (`tools/gen_loot.py`) and data
- Writes `data/amctaczloot/loot_table/<theme>/<tier>_core.json` (gun, attachment and ammo pools + one pool per item),
  `<tier>_firstaid.json`, `house/<tier>_backpacks.json`, `house/<tier>_flashlight.json`, the pick tables in `pick/`,
  one loot modifier per table, and the 36 junk tables in `data/abandonedmoderncity/loot_table/chests/`. Tiers chest,
  chest_hard, barrel, barrel_hard (no pot). 47 tables, 44 loot modifiers.
- Also writes `assets/amctaczloot/rarity.json` (`rarity_map()`): the 7 levels with their color (official dye-concrete hex) and the level
  of EVERY item the mod can drop, for the client-side rarity display (visual rarity, 26 Nov 2026).
  No vanilla item is rated (user's decision, 26 Nov 2026: bread and the 3 tools would show a rarity everywhere in the game; their `level` in FOOD/TOOLS stays a label).
  Generic items (`tacz:modern_kinetic_gun`, `tacz:ammo`, `tacz:attachment`, `tacz:ammo_box`, `lrtactical:*`) are keyed by the `custom_data`
  field + value, the others by item id. Levels come from the same data as the loot (`level`/`rarity` fields in GEAR, AMMO_BOX, TOOLS).
  Agreed design: gradient style, Comum also colored, not configurable, implemented here first and ported to the Personal repository later.
- Inputs in `docs/`: `tacz_catalog.json` (`tools/tacz_catalog.py <tacz.jar>`), `ammo_rarity.json` and
  `attachments_rarity.json` (`tools/att_from_nbt.py <structures folder>`), `containers.json` (preview only;
  `tools/measure_containers.py <AMC index.txt> run/world [names [offset]]`; for structures with drawn chests the file
  holds the mean of several copies: measured with AMC 1.0.0 on 18 Nov 2026), `lr_catalog.json` (reference only).
