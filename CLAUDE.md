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
Aid, Sophisticated Backpacks and TCT Flashlight. It also **overrides the 36 AMC tables (+ the park fountain chest, 37) with junk only**, so no useful
vanilla item is left. Themes: building, police_station, pharmacy, house, workshop, gas_station. Decorated pots get
nothing from the mod. **Park fountain chest** (`chests/park/chest`, new in AMC 2.0.0-malha-livre-e9, 5 Dec 2026, user): the SAME loot as the police station HARD chest (`PARK_TABLE`, `PARK_LOOT_FROM` in `gen_loot.py`: the junk table is a copy and the loot modifier `core_park_chest` points at `police_station/chest_hard_core`, so they cannot drift apart; not a `RATES` theme). With an older AMC the table does not exist and the modifier does nothing. Tested on a server with the e9 jar: 1000 samples of `park/chest` vs `police_station/chest_hard` equal within noise, none of the AMC scrap left. The history of every decision (13 to 18 Nov 2026) is in `docs/HISTORY.md`.

## Current state (version 1.0.0, the first public release; 18 Nov 2026)
- Versions 1.0.0 to 1.1.2 mentioned in `docs/HISTORY.md` were **internal test versions** (private releases, never downloaded by
  anyone else); their releases and tags are to be deleted before the public 1.0.0 is published (user's decision, 18 Nov 2026).
- Mod icon: `src/main/resources/icon.png` (512x512, transparent), referenced by `logoFile` in `neoforge.mods.toml`.
- **Requires** AMC 1.0.0+ (`[1.0.0,)`; the game refuses to load the mod with AMC 0.1.0, tested), TACZ 1.2.0+,
  LesRaisins 0.4.3+. **Optional**: First Aid 1.3.5+, Sophisticated Backpacks 3.26.21+ (needs NeoForge 21.1.229+), TCT
  Flashlight 5.0+. Author `RakkuLyc`, license MIT (`LICENSE`).
- **All numbers live in the top block of `tools/gen_loot.py`**; the loot values per item are summarized in `README.md`.
  Main values (per container, Luck 0, chest / hard chest): guns building 25.1% / 42.0% (since 28 Nov 2026, sum of 1/N of `GUN_ONE_IN`, each level 1.5x rarer than the previous; was 16.8% / 28.1%), police station 75.2% / 100% (3x the building, `POLICE_GUN_COMMONER`; hard chest capped at 100%), house 8.4% / 14.0% (1/3 of the building since 27 Nov 2026, `HOUSE_GUN_RARER`; no ammo or attachments in the house);
  attachments BY CATEGORY and level (`ATT_ONE_IN`, see "Attachments" below); ammo BY CALIBER LEVEL since 28 Nov 2026 (`AMMO_ONE_IN`: 1 in 9 / 15 / 27 / 36 building and workshop chests (1 to 3 stacks, `AMMO_STACKS`) since the evening of 28 Nov 2026; police station `AMMO_POLICE_ONE_IN` 3 / 5 / 9 / 12 with 1 to 5 stacks (`AMMO_POLICE_STACKS`, own pick tables `pick/ammo_<level id>_police`, `pick_name()`); earlier that day 1 in 3 / 5 / 9 / 12 everywhere, for Comum / Incomum / Raro / Épico, each level its own pool `ammo_<level id>` with `pick/ammo_<level id>`: 1 to 5 stacks, equal weight among the level's calibers; other tiers keep the old proportion to the building chest, workshop = building; any ammo building 22.3% / 32.8%, police station 56.5% / 75.6%; was one pool of 65% / 100% with weights 16/8/4/2/1.35 per caliber); ammo boxes
  1 in 20 / 30 / 40 (building, police station; 14 / 20 / 30 until 27 Nov 2026); healing (LesRaisins + First Aid, 16 items) BY LEVEL since 28 Nov 2026: `HEAL_ONE_IN` = 1 in 7 / 19 / 35 / 58 / 79 / 130 building or house chests for ANY healing item of the level (Comum / Incomum / Raro / Muito raro / Épico / Lendário), split equally: each item is its own draw with p = 1-(1-1/N)^(1/items) (`heal_items()`, `heal_item_chance()`); pharmacy `HEAL_PHARMACY_ONE_IN` = 1 in 2 / 7 / 13 / 19 / 25 / 30 chests; barrels: the level target x 0.5; until 27 Nov 2026 the N was per ITEM (21.7 / 43.5 / 70 / 100 / 150 / 200; pharmacy 1 in 21/25/25/27/50/58 per barrel), none in workshop, gas station, police station; M67/RGN/C4 9.2/4.1/4.1% in buildings (levels Incomum/Raro/Raro since 28 Nov 2026, cosmetic) (C4 1 to 4),
  2x in the police station; melee 1 in 50/50/82 (dagger, karambit, bat; bat 1 in 72 until 26 Nov 2026) everywhere except the pharmacy; milk 4% (building, house; category Rare), bread 16% (building since 28 Nov 2026, and
  (house; category Common) (the category of the food is a label only, `FOOD[...]["level"]`, no weight); workshop tools 1.0/1.0/0.05%; backpacks BY LEVEL since 28 Nov 2026 (`one_in` in `LEVEL_FAMILIES`, any item of the group and level, split equally, `family_level_chance()`): backpacks 1 in 24/48/82/120/172, upgrades Incomum 20 / Raro 40 (stack 2 + pickup) / Épico 60 / Lendário 80 (per item until 28 Nov 2026: 20.8/32/51.2/72/91.2, upgrades 26 to 79) and flashlights Incomum 1 in 20 / Raro 1 in 40 (headlamp + goggles; 10/16/16 per item until 28 Nov 2026) (houses). Barrels:
  per-item chances halved, except backpacks (same as chests); guns/ammo/attachments much rarer (RATES).
- Gun rarity (28 Nov 2026, user): `GUN_ONE_IN` = "1 in N building chests" per type AND level (any gun of that level; split EQUALLY among the guns of the level, like `ATT_ONE_IN`), levels from `GUN_LEVELS`; `gun_weights()` fails if a (type, level) has guns but no N or the reverse. Other building tiers and the house keep their old proportion to the building chest (`GUN_TIER_MULT`, capped at 100%). **Police station = building x 3** (`POLICE_GUN_COMMONER`, user 28 Nov 2026) in every tier with the same `pick/gun_default`; its hard chest (3 x 41.95%) is capped at 100% (user's choice); the old police scheme (own `pick/gun_police`, 16/8/4/2/1 weights) was removed the same day. Attachments everywhere still use `GUN_TIER_MULT` (unchanged). Calibers by level
  (`docs/ammo_rarity.json`, `AMMO_ONE_IN` (per level, since 28 Nov 2026), 22 calibers, .50 BMG 21-30 rounds; no Legendary ammo); attachments by category and level (100 items from
  `docs/attachments_rarity.json` + the `ATT_EXTRA` overlay, `ATT_ONE_IN`). Guns spawn with half a magazine (minigun 0).
- The level names in the data stay in Portuguese (Comum, Incomum, Raro, Épico, Lendário, Mítico, Sem raridade =
  Common, Uncommon, Rare, Epic, Legendary, Mythic, unrated): the generator reads them from `docs/*.json`.
- **Source of the levels (26 Nov 2026):** the user's rarity structures (concrete color above each chest; a DOUBLE chest counts
  as one block) are in `~/.local/share/ElyPrismLauncher/instances/MAZ_2.0.0/minecraft/saves/Loot eu/generated/minecraft/structures/`
  (`pistols rifles shotguns smgs snipers machinegun heavy ammo attachments miras`; `cura` and `base` hold the healing items and the
  color legend). `python3 -I tools/att_from_nbt.py <folder>` is a dry run (prints the diff and the `GUN_LEVELS` and `HEAL_LEVEL` blocks; needs `cura.nbt` too); `--write`
  rewrites `docs/ammo_rarity.json` and `docs/attachments_rarity.json`. The `.nbt` are NOT in the repository (a copy was lost once on
  19 Nov 2026; the JSON are the fallback). `blue_concrete` = the new level "Muito raro" (between Rare and Epic), only in `cura.nbt`, which sets the healing levels (`HEAL_LEVEL`). Removed from the loot on 26 Nov 2026 (not in the files): gun taurus943 (`GUN_EXCLUDED`; m1897 was removed too but the user put it back as Raro on 26 Nov 2026, see below), ammo 22wmr,
  5 lasers, muzzle_brake_cthulhu (both back on 27 Nov 2026, see "Attachments"), scopes 1866_4x/1873_6x/98k/retro_2x; new: stock_moe (Uncommon). No attachment is unrated any more.
- **Attachments (27 Nov 2026, user):** they no longer follow the gun chance. `ATT_ONE_IN` in `gen_loot.py` gives each CATEGORY and LEVEL a "1 in N building chests" for ANY item of that level in the category (not per item; the N is split equally among the items of the level):
  scopes Comum 15 / Incomum 20 / Raro 32 / Épico 43; extended magazines Comum 22 / Raro 43 / Épico 81 (65 until 28 Nov 2026) / Lendário 244 / Mítico 290; other attachments (grips, stocks, muzzles, lasers) Incomum 19 / Raro 37. The silencers stay inside "other" (Incomum).
  Each category is its OWN pool (`att_scope`, `att_mag`, `att_other`; pick tables `pick/att_<category>`, weights `ATT_PICK_TOTAL`), so one chest can have one of each; written at 1/100 per mille (`ATT_SCALE`). Other themes/tiers = the building chest N x (their gun chance / the building chest gun chance): police station 2x, hard chest 1.67x, barrels about 0.04x; NO attachments in houses even though they have guns (`ATT_EXCLUDED_THEMES`, user 27 Nov 2026). Checked exactly with the table calculator: every category and level = 1/N in the building chest, 2/N in the police station chest.
  **Overlay in code, not in the JSON:** `ATT_EXTRA` adds the 5 craftable TACZ lasers (`laser_compact/lopro/ngal/nightstick/peq6`, Raro; `laser_peq15` is not craftable and `oem_side_cover` is a handguard cover: left out) and `muzzle_brake_cthulhu` (Incomum), which the user's `.nbt` do not list; `att_items()` merges them with `docs/attachments_rarity.json` and fails if a (category, level) has items without an N or the reverse. Do NOT edit `docs/attachments_rarity.json` by hand: `tools/att_from_nbt.py --write` rewrites it (same trap as m1897). `ammo_mod_overpressure_recoil` stays out (no level).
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
  table structure, optional-mod conditions, loot modifiers, the 36 AMC tables + the park fountain (`test_park_fountain_is_the_police_hard_chest`), IDs in the catalogs, chance of each item
  = configuration, 9-slot overflow of the AMC `barrel` tables below 1 in 2,000; barrel_hard not checked since 28 Nov 2026: only 27-slot barrels get it, about 1 in 770 with ammo per level).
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
- **Category switches (27 Nov 2026, user):** every pool of the mod and of the 36 junk tables has ONE loot condition `minecraft:value_check` on the score of a fake player
  `#<name>` in the objective `amctaczloot` (`TOGGLES`, `toggle_condition()`, `gated()` in `gen_loot.py`): score <= 0 = on, >= 1 = off; no objective/player = 0 = on (read in the 1.21.1 bytecode of
  `ScoreboardValue.getFloat`). Names: armas, municao, acessorios, caixas_municao, cura, explosivos, armas_brancas, comida, ferramentas, mochilas, lanternas, lixo. In game: `/scoreboard objectives add amctaczloot dummy`, `/scoreboard players set #armas amctaczloot 1`.
  Over RCON pass each command as ONE argument (zsh splits an unquoted `$(...)`; that broke a test once). Test `Switches` checks one switch per pool and the obvious mappings.
- **Chance per item:** `python3 -I tools/sample_items.py <theme/tier> [N] [filter] [--json out.json]` (exact counts; ammo
  boxes per level `#L0/#L1/#L2`; raw `GunCurrentAmmoCount` text). Luck 0 only.
- **Real Luck** only in game: `/amcs spawn police_station abandoned_police_station` twice, far apart, and open one with
  `/effect give @s minecraft:luck infinite 2`.
- Chunks generated before an AMC change keep the old table ids; opened containers have no table: test in a new world
  or with `/amcs spawn`.
- Known unrelated warning: `Couldn't load tag minecraft:placeable ... tacz:blood_strike_1`.

## Visual rarity (client-only Java; done in this repository on 26 Nov 2026, hotbar confirmed by the user in his real instance on 26 Nov 2026; port to the Personal repository pending)
What the player sees: tooltip line "Rarity: X" + border in the level color; gradient in the slot of every rated item (inventory, chests, creative, ...) and in the hotbar.
Style chosen by the user: gradient, Comum also colored, NOT configurable. Only mod items are rated (no vanilla: bread, iron/netherite pickaxe, flint and steel are labels in the generator only).
- **Data:** `tools/gen_loot.py` writes `assets/amctaczloot/rarity.json` (`rarity_map()`, from the same data as the loot). Generic items (TACZ guns/ammo/attachments/ammo boxes, LesRaisins) are
  looked up by a `custom_data` field, the others by item id; ammo box without `Level` = level 0 (`"default"`, as TACZ reads it). Ammo boxes since 27 Nov 2026 (chances 1 in 20/30/40 chest, double in barrels): iron Raro, gold Muito raro, diamond Épico. C4 amount is 1 again since 27 Nov 2026 (it was 1 to 4 from 25 Nov). Colors: official dye-concrete hex, except Comum = WHITE concrete `CFD5D6`
  (light gray `9D9D97` was almost the slot's own gray `8B8B8B`; user: "deixar o Comum visível").
- **Names the player sees** come from `assets/amctaczloot/lang/{en_us,pt_br}.json` (`rarity.amctaczloot.level.<id>`, ids in `LEVEL_IDS`; en_us is the fallback). The Portuguese names stay only as keys of
  the data/generator (user: the public release must not show Portuguese in an English game). A new level/language needs the lang keys (a test checks en_us and pt_br).
- **Classes** (`src/main/java/com/amctaczloot/`): `AmcTaczLootClient` (`@Mod(dist = CLIENT)`, registers everything; not loaded on a dedicated server by design; `modLoader="javafml"`), `RarityData` (reads
  `rarity.json` on every resource reload, `RarityData.of(stack)`, catches errors), `RarityTable` (pure lookup + JSON, no Minecraft classes: testable without the game), `Rarity` (id + color),
  `SlotColors` (container screens), `HotbarColors` (hotbar). Missing/broken `rarity.json`: one log warning, no colors, no crash. `RarityData.of`, `SlotColors` and `HotbarColors` catch
  `RuntimeException`, log once and switch off (cosmetic, must not crash the game).
- **Slots** (`SlotColors`, `ContainerScreenEvent.Render.Background`): after the screen texture, BEFORE the items, absolute coordinates `getGuiLeft()+slot.x`; gradient alpha 0 at 3 px from the top -> 0xF2 at the bottom.
  **Sophisticated Backpacks storage is NOT colored (bytecode of Sophisticated Core 1.5.35):** its `InventoryScrollPanel` draws the slots in a scissor AFTER the event and `drawBackground` -> `drawSlotBg`
  paints an opaque slot texture over them; rows scrolled out of view keep active slots outside the panel. So on a screen with a `ScrollPanel` child only slots of the player `Inventory` are colored
  (SB upgrade slots too are left out). The user left it that way (option 1). Alternatives not done: translucent overlay in `Render.Foreground` (tints the item), `ItemDecorator` (z-order untested).
  Do NOT touch `StorageScreenBase.setSlotDecorationRenderer` (single static slot shared with other mods).
- **Hotbar** (`HotbarColors`, 9 slots + offhand): EXACTLY the inventory gradient. `RenderGuiLayerEvent.Post` of `VanillaGuiLayers.HOTBAR`, z -50: nearer than the bar sprite (z -90), farther than the items
  (about +150); the depth test is on during the HUD (`Gui.render`), so the depth buffer hides the gradient behind the item (confirmed by the user in the dev client). Earlier versions drawn BEFORE the layer
  (behind the bar sprite) looked too weak. Geometry copied from `Gui.renderItemHotbar` (1.21.1).
- **Tooltip:** `ItemTooltipEvent` adds the line at index 1; `RenderTooltipEvent.Color` sets the border (level color -> 60% brightness).
- **Verified:** build; `runServer` (all mods) starts and loot samples are normal; Python tests + `tests/java/RarityTableCheck.java` (lookup without the game; reproduced the crash of 26 Nov 2026). In game (the user):
  tooltip and slot colors in his own instance (which has InventoryProfilesNext and ImmediatelyFast), first hotbar version in his instance, final hotbar in the `runClient` dev client (no IPN/ImmediatelyFast/packs).
  **Not tested:** the FINAL hotbar with ImmediatelyFast/resource packs; other mods' own screens (JEI/EMI, TACZ gun screens); a real client WITHOUT the mod joining a server WITH it (read in the source:
  `NetworkRegistry` refuses only missing NON-optional payloads and this mod registers none).
- **Pitfalls found:** a null key in a `Map.copyOf` map throws (crashed the game: generic item without `GunId`); `pgrep -f` matches your own shell command line (use `ps -eo pid,args | grep "[p]attern"` before
  `kill`); `./gradlew runClient -Pneo_version=21.1.264` opens a test client (user `Dev`, `run/`, same mods as the server) and shares `run/` with the server, so do not run both at once.
- **Pending:** port to the Personal repository, FIRST the rarity reclassification (user, 26 Nov 2026), then the visual part. (The final hotbar was checked by the user in his real instance, with ImmediatelyFast: fine.) `docs/MODRINTH.md` (the user's own untracked file) still says "data-only (no Java code)".

## Generator (`tools/gen_loot.py`) and data
- Writes `data/amctaczloot/loot_table/<theme>/<tier>_core.json` (gun, attachment and ammo pools + one pool per item),
  `<tier>_firstaid.json`, `house/<tier>_backpacks.json`, `house/<tier>_flashlight.json`, the pick tables in `pick/`,
  one loot modifier per table, and the 36 junk tables (+ `park/chest`) in `data/abandonedmoderncity/loot_table/chests/`. Tiers chest,
  chest_hard, barrel, barrel_hard (no pot). 49 tables, 44 loot modifiers.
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
