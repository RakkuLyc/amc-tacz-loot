# AMC TACZ Loot

A loot mod for **NeoForge 1.21.1** that fills the containers of Abandoned Modern City (AMC) with loot from **TACZ**
(guns, ammo, attachments, ammo boxes) and **LesRaisins Tactical Equipments** (healing, grenades, C4, melee weapons), plus
optional items from **First Aid**, **Sophisticated Backpacks** and **TCT Flashlight**.

The loot itself is plain data (loot tables and global loot modifiers). On top of that the mod has a small **client-only**
part that shows the rarity of each item with colors (see "Rarity display").

**Version 1.0.0**, the first public release (requires AMC 1.0.0). License: MIT (see `LICENSE`).

## Requirements

| Mod | Version | |
|---|---|---|
| NeoForge (Minecraft 1.21.1) | 21.1.219+ | required |
| Abandoned Modern City | 1.0.0+ | required |
| TACZ (Timeless and Classics Zero) | 1.2.0+ | required |
| LesRaisins Tactical Equipments | 0.4.3+ | required |
| First Aid | 1.3.5+ | optional |
| Sophisticated Backpacks (with Sophisticated Core) | 3.26.21+ | optional (needs NeoForge 21.1.229+) |
| TCT Flashlight (with TCT Core) | 5.0+ | optional |

Only the TACZ default gun pack is used (70 guns). The game refuses to load this mod with an AMC older than 1.0.0.

## Installation

1. Install the required mods above, then put `amctaczloot-1.0.0.jar` in the `mods` folder of the **server** (it holds the loot) and of the
   **clients** that should see the rarity colors. The colors only need the mod on the client; the Java part is never loaded on a dedicated
   server and the mod registers no network packets. (Joining a server that has the mod with a client that does not has not been tested.)
2. Optional mods can be added or removed at any time: their loot is behind a `neoforge:mod_loaded` condition, so
   without them nothing from them appears and nothing breaks.
3. Use a **new world**, or newly generated areas. Containers keep the loot table id they got when they were placed,
   and a container that was already opened has no loot table anymore.

## What it does

The mod adds loot to the AMC container tables (`abandonedmoderncity:chests/<theme>/<chest|barrel>[_hard]`) with
NeoForge global loot modifiers, and **overrides the AMC tables with junk only** (sticks, seeds, rotten flesh, bones,
paper, bowls, glass bottles, spider eyes), so no useful vanilla item is left: the value comes from the mods.
Decorated pots get nothing from this mod.

Chances below are **per container, at Luck 0**. "Hard" containers are the AMC containers that are hard to reach
(underground, terraces, attics). Every item is an independent draw unless noted.

| Loot | Where | Chest / hard chest |
|---|---|---|
| Guns (TACZ) | building | 25.1% / 42.0% (barrels 0.9% / 1.5%); 1 in N per type AND level, split equally among the guns of the level; each level 1.5x rarer than the previous one: |
| | | pistols Common 31, Uncommon 46, Rare 70, Epic 105; SMGs 48, 72, 108, 162; rifles 60, 90, 135, 202; shotguns 69, 104, 155, 233, Legendary 349 |
| | | machine guns Rare 141, Epic 212, Legendary 317; snipers 107, 160, 241, 361; launchers Epic 133 |
| | police station | 75.2% / 100% (3x the building in every type and level; the hard chest is capped at 100%; barrels 2.7% / 4.5%) |
| | house | 8.4% / 14.0% (1/3 of the building, every category and level; no ammo or attachments with them) |
| Attachments (TACZ), 1 in N building chests = ANY attachment of that level in the category | | |
| Scopes | building chest | Common 15, Uncommon 20, Rare 32, Epic 43 |
| Extended magazines | building chest | Common 22, Rare 43, Epic 81, Legendary 244, Mythic 290 |
| Other attachments (grips, stocks, muzzles incl. silencers, lasers) | building chest | Uncommon 19, Rare 37 |
| | other containers | same proportion to the building chest as the guns: police station 2x, hard chest 1.67x, barrels much rarer; none in houses (`ATT_EXCLUDED_THEMES`) |
| Ammo (TACZ), by caliber level | building, workshop | 1 in N per level: Common 9, Uncommon 15, Rare 27, Epic 36 (each level its own draw; 1 to 3 stacks of calibers of that level, equal chance among them) |
| | | any ammo: 22.3% / 32.8% (chest / hard chest); barrels 2.9% / 5.2% |
| | police station | Common 3, Uncommon 5, Rare 9, Epic 12, 1 to 5 stacks; any ammo 56.5% / 75.6%; barrels 8.5% / 15.1% |
| Ammo boxes (TACZ, empty): iron, gold, diamond | building, police station | 1 in 20, 1 in 30, 1 in 40 each (half in barrels) |
| Healing: LesRaisins (9 items) + First Aid (7 items, optional) | building, house | 1 in N for ANY healing item of the level, split equally among its items: Common 7, Uncommon 19, Rare 35, Very rare 58, Epic 79, Legendary 130 (barrels: half) |
| | pharmacy | the same, with its own N: Common 2, Uncommon 7, Rare 13, Very rare 19, Epic 25, Legendary 30 (barrels: half) |
| M67 (3 to 5, Uncommon), RGN (2 to 4, Rare), C4 (1, Rare); levels changed on 28 Nov 2026, chances not | building | 9.2%, 4.1%, 4.1% |
| | police station | 18.4%, 8.2%, 8.2% |
| Dagger, karambit, baseball bat | every theme except the pharmacy | 1 in 50, 1 in 50, 1 in 82 |
| Condensed milk (1 to 3) | building, house | 4% |
| Bread (1 to 5) | building, house | 16% |
| Iron pickaxe, flint and steel (worn), netherite pickaxe | workshop | 1.0%, 1.0%, 0.05% |
| Backpacks and upgrades (optional) | house | by level (any item of the level): backpacks 1 in 24 (copper), 48, 82, 120, 172 (netherite); upgrades Uncommon 20 (stack tier 1), Rare 40 (stack tier 2 + advanced pickup, about 1 in 79.5 each), Epic 60 (tier 3), Legendary 80 (tier 4) |
| Flashlight, headlamp, night vision goggles (optional) | house | by level: Uncommon (flashlight) 1 in 20; Rare (headlamp + goggles) 1 in 40, about 1 in 79.5 each |

- **Barrels** (and dispensers/droppers, which use the barrel tables): guns, attachments and ammo are much rarer
  (building barrel: guns 0.6%, ammo 7.8%); the per-item chances above are halved, except backpacks and upgrades,
  which keep the chest chance.
- **No healing items** in the workshop, gas station and police station.
- **Guns** spawn with half a magazine (rounded up), except the minigun. Gun rarity has 7 categories (pistol, SMG,
  rifle, shotgun, machine gun, sniper, explosive) and 5 levels (Common to Legendary, each level half as likely as the
  previous one). Calibers and attachments also have levels.
- **Luck** raises the chance of every prize by 25% per level (through `quality`); chests also get extra rolls at
  high Luck. The `/loot` console command does not apply Luck.

## Rarity display (client only)
Every item of the mods that the mod can drop has one of 7 rarity levels, the author's rating of the item. For guns, ammo, attachments,
healing items (the pharmacy has its own, higher table by level) and melee weapons the level also sets how often they appear in the loot; the
other items (backpacks, flashlights, grenades, ammo boxes, ...) have their own chances and the level is only the label. The player sees the level as a color:

| Level | Color | pt_br name |
|---|---|---|
| Common | white `#CFD5D6` | Comum |
| Uncommon | lime `#80C71F` | Incomum |
| Rare | light blue `#3AB3DA` | Raro |
| Very Rare | blue `#3C44AA` | Muito raro |
| Epic | magenta `#C74EBD` | Épico |
| Legendary | yellow `#FED83D` | Lendário |
| Mythic | orange `#F9801D` | Mítico |

- **Tooltip:** a line "Rarity: X" under the item name (in the level color) and a border in the same color.
- **Slots:** the slot of every rated item gets a gradient in the level color (strongest at the bottom, behind the item) in the inventory,
  chests, the creative inventory and other container screens, and in the **hotbar** (including the offhand).
- Names follow the game language: English and Brazilian Portuguese are included, other languages fall back to English.
- Not configurable. The colors are the dye-concrete colors the author uses to classify the items (Common uses white concrete so it shows on the gray slot).

Good to know:
- **Backpack storage is not colored.** The storage slots of Sophisticated Backpacks are drawn by that mod over the area where this mod draws,
  so only the slots of your own inventory (and the hotbar) are colored on a backpack screen.
- **Only items of mods are rated** (TACZ, LesRaisins, First Aid, Sophisticated Backpacks, TCT Flashlight). Vanilla items (stick, bread, tools), although some of them
  are dropped, have no rarity. The rarity belongs to the item, not to the loot: a gun you craft shows its level too.
- If `rarity.json` is missing or broken, or a drawing error happens, the game keeps running without colors (one message in the log).
- Resource packs that replace the hotbar or slot textures change how the colors look. Other mods' own screens were not tested.

## Turning categories off for testing

Every loot category has a switch read from the scoreboard each time a container is filled, so you can test one category at a
time in game, without restarting. Nothing changes until you run a command: with no scoreboard objective every category is on.

```
/scoreboard objectives add amctaczloot dummy        (once per world)
/scoreboard players set #armas amctaczloot 1        (turns the guns off)
/scoreboard players set #armas amctaczloot 0        (turns them back on)
/scoreboard objectives remove amctaczloot           (everything back on)
```

| Switch | What it controls |
|---|---|
| `#armas` | TACZ guns (and the Superb Warfare RPG in the Personal build) |
| `#municao` | TACZ ammo |
| `#acessorios` | all attachments (scopes, extended magazines, others, silencers) |
| `#caixas_municao` | TACZ ammo boxes |
| `#cura` | LesRaisins and First Aid healing |
| `#explosivos` | grenades and C4 |
| `#armas_brancas` | melee weapons |
| `#comida` | condensed milk and bread |
| `#ferramentas` | workshop tools |
| `#mochilas` | Sophisticated Backpacks backpacks and upgrades |
| `#lanternas` | TCT Flashlight items |
| `#lixo` | the junk of the 37 overridden AMC tables (36 + the park fountain) |

The switches are saved per world and apply to containers filled after the change (a container already opened keeps its items).
Example "guns only": set every switch to 1 except `#armas`.

## Tuning and regenerating

All numbers live in the block at the top of `tools/gen_loot.py`. The JSON files in `src/main/resources/data` and
`src/main/resources/assets/amctaczloot/rarity.json` (the rarity level and color of every item, for the rarity display)
are generated; do not edit them by hand.

```sh
python3 -I tools/gen_loot.py             # preview: expected loot per AMC structure, Luck 0 to 3
python3 -I tools/gen_loot.py --write     # rewrite the tables and loot modifiers (runs consistency checks)
python3 -m unittest -v                   # automated tests (no server needed; includes a Java check of the rarity lookup)
JAVA_HOME=/usr/lib/jvm/java-21-openjdk ./gradlew build -Dorg.gradle.java.installations.paths=$JAVA_HOME
                                         # builds build/libs/amctaczloot-<version>.jar (needs Java 21)
./gradlew runClient -Pneo_version=21.1.264   # test client to look at the rarity colors (same pattern: runServer)
```

Tools for a local test server (RCON on 127.0.0.1:25575; password from `AMC_RCON_PASSWORD`, default `teste`):
`tools/sample_items.py` (chance per item over N containers), `tools/rcon.py` (send commands),
`tools/measure_containers.py` (containers per structure, for the preview), and the catalog extractors
`tools/tacz_catalog.py`, `tools/lr_catalog.py`, `tools/att_from_nbt.py`. Details: `CLAUDE.md`.

## Limitations

- Loot tables draw each container independently: there is no guaranteed amount per structure, only averages.
- The AMC tables are overridden by file path; if another mod also overrides them, the result depends on load order
  (this mod declares `ordering="AFTER"` for the AMC).
- A container with more stacks than slots loses the excess (vanilla behavior). For a 9-slot dispenser/dropper the
  chance is at most about 1 in 300,000; chests and barrels (27 slots) are not affected in practice.
- Item ids of the other mods are taken from their current versions; a future version that renames items may need a
  regeneration.
