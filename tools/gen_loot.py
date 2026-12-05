#!/usr/bin/env python3
"""Generator of the AMC TACZ Loot loot tables.

  python3 -I tools/gen_loot.py            -> only prints the PREVIEW (expected loot per structure, Luck 0 to 3)
  python3 -I tools/gen_loot.py --write    -> deletes and rewrites src/main/resources/data/amctaczloot,
                                             src/main/resources/data/abandonedmoderncity and global_loot_modifiers.json
                                             (the generator owns these files) and src/main/resources/assets/amctaczloot/rarity.json (level
                                             and color of every item, for the client-side slot colors)

Input data (in docs/):
  tacz_catalog.json        TACZ guns, ammo and attachments (tools/tacz_catalog.py)
  ammo_rarity.json         level of each caliber (tools/att_from_nbt.py, from the user's .nbt structures)
  attachments_rarity.json  level of each attachment (tools/att_from_nbt.py; ATT_EXTRA and the silencers are an overlay in this file)
  containers.json          containers per AMC structure, used only by the PREVIEW (tools/measure_containers.py)
  (docs/lr_catalog.json, from tools/lr_catalog.py, is reference only: the generator does not read it)

How Luck works (checked in the Minecraft 1.21.1 bytecode):
  effective weight of an entry = floor(weight + quality * Luck)   (never below 0)
  rolls of a pool              = rolls + floor(bonus_rolls * Luck)
So `quality` is the lever that already responds at Luck I; `bonus_rolls` below 1 only acts from Luck II/III on.
Junk: the mod also OVERRIDES the 36 AMC tables (6 themes x chest/barrel/pot x normal/_hard)
(data/abandonedmoderncity/loot_table/chests/...) with junk only, so no useful vanilla item is left; the mod loads AFTER
the AMC (mods.toml, ordering AFTER).
Decorated pots get no prizes: Minecraft calls unpackLootTable(null) on them (no Luck) and, if a table produces more
stacks than slots, fills until the slots run out and LOSES the rest, picked at random (LootTable.fill: "Tried to
over-fill a container"); a pot has 1 slot, so an item from this mod would compete with the AMC's.
"""
import json, math, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "src/main/resources/data")
ASSETS = os.path.join(ROOT, "src/main/resources/assets")   # client-side files (rarity.json), see rarity_map()
AMC = "abandonedmoderncity"
MOD = "amctaczloot"

# =====================================================================================================================
# NUMBERS (everything that can be tuned lives here, down to the "=" line at the end of the block).
#
# Two ways of writing a chance, matching how the user gave the numbers (both stay in use):
#   - in ‰ (per mille) per container, at Luck 0: 92 = 9.2%    -> RATES, FOOD, GEAR, TOOLS
#   - "1 in N" chests: 14 = 1/14 = 7.1%                       -> GUN_ONE_IN, ATT_ONE_IN, AMMO_BOX, LEVEL_FAMILIES
# In the RATES categories the rest (1000 - sum) is the `empty` entry: the container gets nothing from that category.
# =====================================================================================================================
PER_MILLE = 1000          # scale of the chances in ‰
LUCK_QUALITY = 0.25       # each Luck level multiplies the chance of each category by (1 + 0.25 * Luck)
TIERS = ("chest", "chest_hard", "barrel", "barrel_hard")
LUCKS = (0, 1, 2, 3)      # Luck levels shown in the preview
# rolls per tier: (rolls, bonus_rolls).  floor(bonus*Luck): 0.34 adds 1 roll only at Luck III; 0.2 only at Luck V
ROLLS = {"chest": (1, 0.2), "chest_hard": (1, 0.34), "barrel": (1, 0.0), "barrel_hard": (1, 0.0)}

# chance (‰) per roll of each category, per theme and tier.  gun = gun (no ammo with it),
# ammo = ammo (own pool, 1 to 3 stacks), att_<category> = attachments, one pool per category (computed below from ATT_ONE_IN).
# LesRaisins healing, First Aid, food, equipment etc. are NOT here: each item has its own chance per container.
RATES = {
    # GUNS: since 28 Nov 2026 only the PROPORTION of each gun number below to the building chest's is used (GUN_TIER_MULT); the building chest itself
    # is the sum of 1/N of GUN_ONE_IN. History: BUILDING (17 Nov 2026, "Option A, keep 16.8%"): the user's categories (old GUN_CAT_ONE_IN) add up to 16.84% guns per
    # chest (was 12%); the other tiers go up by the same factor (16.84/12 = 1.404).
    # Attachments: see ATT_ONE_IN (27 Nov 2026); they keep this tier's proportion to the building chest.
    "building":       {"chest": dict(gun=168, ammo=650),          # 1 gun in 5.95 chests; ammo in 65%
                       "chest_hard": dict(gun=281, ammo=1000),    # 1 gun in 3.6 hard chests; ammo 100%
                       "barrel": dict(gun=6, ammo=78),
                       "barrel_hard": dict(gun=10, ammo=142)},
    # POLICE STATION (17 Nov 2026): the chance of ALL guns is 2x the building's (same split by category and level; chest
    # 33.6%, hard 56.2%, barrels 1.2% / 2.0%). Attachments = 2x the building's (same proportion as the guns).
    # Ammo = the SAME chance as the building. 22 Nov 2026 (copied from the Personal repository on 26 Nov 2026): all ammo
    # chances x1.25 (65 / 100 / 7.8 / 14.2%; workshop 5 / 8.8 / 1.9 / 3.8%); hard chest capped at 100%.
    "police_station": {"chest": dict(gun=336, ammo=650),          # 1 gun in 3 chests; ammo as in the building (65%)
                       "chest_hard": dict(gun=562, ammo=1000),    # 56.2%; ammo as in the building (100%)
                       "barrel": dict(gun=12, ammo=78),
                       "barrel_hard": dict(gun=20, ammo=142)},
    "pharmacy":       {"chest": dict(), "chest_hard": dict(),
                       "barrel": dict(), "barrel_hard": dict()},
    "house":          {"chest": dict(), "chest_hard": dict(),
                       "barrel": dict(), "barrel_hard": dict()},
    "workshop":       {"chest": dict(ammo=50), "chest_hard": dict(ammo=88),
                       "barrel": dict(ammo=19), "barrel_hard": dict(ammo=38)},
    "gas_station":    {"chest": dict(), "chest_hard": dict(),
                       "barrel": dict(), "barrel_hard": dict()},
}
# independent draws per container roll (healing, food etc. have one pool per item)
CORE_POOLS = (("gun",), ("att_scope",), ("att_mag",), ("att_other",), ("att_silencer",), ("ammo",))

# GUN RARITY (28 Nov 2026, user): "1 in N building chests" for EACH category AND level, like the attachments (ATT_ONE_IN): the N is the chance of
# ANY gun of that level in that category, split EQUALLY among the guns of the level, so a level with many guns is not more common than one with few.
# Replaces the scheme of 17-27 Nov 2026: one N per category (pistol 25, smg 29, rifle 42, shotgun 42, mg 70, sniper 60, rpg 65) split among the guns
# by a weight per level (Comum 16, Incomum 8, Raro 4, Épico 2, Lendário 1), which made e.g. the 13 Raro rifles 3x more common than the one Comum rifle.
# The building chest gun chance is the sum of 1/N (about 25.1% since the second version, was 16.84%); the other containers keep the proportion they had to the building
# chest (GUN_TIER_MULT, below RATES), capped at 100%.
# 28 Nov 2026, second version (user approved, "option B"): each level is GUN_LEVEL_STEP times rarer than the previous level the type has; the starting
# N of each type was chosen by Claude for about 25% of building chests with a gun (1 in 4) and this share of the guns found: pistols 31%, SMGs 20%,
# rifles 16%, shotguns 15%, snipers 9%, machine guns 6%, launchers 3%. First version of the same day (replaced): pistols 30/35/42/57, SMGs 46/51/58/72,
# rifles 64/69/76/91, shotguns 64/69/76/91/111, machine guns 118/133/153, snipers 82/87/94/109, launchers 109 (36.85% of building chests).
GUN_LEVEL_STEP = 1.5   # documentation only: the numbers below are already rounded (start x 1.5, x 2.25, ...)
GUN_ONE_IN = {
    "pistol":  {"Comum": 31, "Incomum": 46, "Raro": 70, "Épico": 105},
    "smg":     {"Comum": 48, "Incomum": 72, "Raro": 108, "Épico": 162},
    "rifle":   {"Comum": 60, "Incomum": 90, "Raro": 135, "Épico": 202},
    "shotgun": {"Comum": 69, "Incomum": 104, "Raro": 155, "Épico": 233, "Lendário": 349},
    "mg":      {"Raro": 141, "Épico": 212, "Lendário": 317},
    "sniper":  {"Comum": 107, "Incomum": 160, "Raro": 241, "Épico": 361},
    "rpg":     {"Épico": 133},
}
# POLICE STATION (user, 28 Nov 2026, after testing the buildings): every gun type and level POLICE_GUN_COMMONER times more common than in the building,
# in every tier, with the same pick table (pick/gun_default); the police station hard chest (3 x 41.95%) is capped at 100% (user's choice). Before this,
# for a few hours of the same day, the police station kept the old scheme (N per category split by a weight per level 16/8/4/2/1; 33.6 / 56.2 / 1.2 / 2.0%).
POLICE_GUN_COMMONER = 3
GUN_TYPE_MERGE = {"dmr": "rifle"}
GUN_WEIGHT_TOTAL = 10_000_000  # sum of the gun weights in the pick table (only the proportion matters)
# level -> guns. 26 Nov 2026: reclassified from the user's structures (pistols, rifles, shotguns, smgs, snipers, machinegun and
# heavy .nbt; tools/att_from_nbt.py prints this block). The gun that is NOT in the files (taurus943) was
# removed from the loot by the user: GUN_EXCLUDED. `m1897` (shotgun, Raro) is NOT in the files either: the user forgot it and asked for it
# on 26 Nov 2026, so it is written here by hand (the block printed by att_from_nbt.py does not have it).
# The 7 rarity levels in order (index = the number written in rarity.json) and the color of each one (hex RGB): the
# official Minecraft dye-concrete colors, the same ones the user used above the chests in his structures. Names in Portuguese,
# as in the data. Used only by the client-side slot colors (rarity_map).
LEVEL_NAMES = ("Comum", "Incomum", "Raro", "Muito raro", "Épico", "Lendário", "Mítico")
# Stable ids of the levels (same order): the client shows the name through the language files (rarity.amctaczloot.level.<id>), so the
# player sees it in the game language (English by default); `LEVEL_NAMES` (Portuguese) stay the keys of the data.
LEVEL_IDS = ("common", "uncommon", "rare", "very_rare", "epic", "legendary", "mythic")
# Comum is the WHITE dye-concrete color (CFD5D6), not light gray (9D9D97): the light gray is almost the same as the inventory slot (8B8B8B) and the
# gradient was invisible (user, 26 Nov 2026: "deixar o Comum visível").
LEVEL_COLORS = ("CFD5D6", "80C71F", "3AB3DA", "3C44AA", "C74EBD", "FED83D", "F9801D")
GUN_LEVELS = {
    "pistol": dict(Comum="glock_17 cz75", Incomum="b93r m1911 lonetrail m9a4 tec_9", Raro="p320 rhino357 hk_mk23", Épico="deagle deagle_golden timeless50 taurus500"),
    "smg": dict(Comum="hk_mp7a1", Incomum="hk_mp5a5", Raro="uzi vector45 p90", Épico="ump45"),
    "rifle": dict(Comum="m1866", Incomum="g36k m4a1 qbz_95 aug", Raro="hk_g3 m16a4 m16a1 ak47 type_81 scar_l qbz_191 fn_fal mcx_spear_lt sks_tactical mk18 ak12 urgi", Épico="scar_h hk416d hcar qr_24 ak74m scar_mk20 mk14 spr15hb"),
    "shotgun": dict(Comum="db_short", Incomum="db_long", Raro="m870 m1897", Épico="spas_12 aa12", Lendário="m1014"),
    "mg": dict(Raro="m249 rpk", Épico="fn_evolys pkm", Lendário="minigun"),
    "sniper": dict(Comum="springfield1873 svd", Incomum="m700 kar98", Raro="ai_awp mrad", Épico="m95 m107 hm50b"),
    "rpg": dict(Épico="m320 rpg7"),
}
GUN_EXCLUDED = ("taurus943",)   # craftable in TACZ but out of the loot (user, 26 Nov 2026); taurus943 was the only user of 22wmr
# AMMO ALREADY IN THE GUN (user's request, 16 Nov 2026): every gun spawns with GUN_SPAWN_AMMO_FRACTION of a full
# magazine (TACZ ammo_amount), rounded UP (magazine of 1 -> 1; 17 -> 9), except those in GUN_SPAWN_AMMO_EXCLUDED
# (minigun: no magazine size defined; spawns with 0).
GUN_SPAWN_AMMO_FRACTION = 0.5
GUN_SPAWN_AMMO_EXCLUDED = ("minigun",)

# AMMO (user's choices, 14-17 Nov 2026): the amount per stack is proportional to the caliber's max stack, with 9mm as
# the reference (24 to 50 rounds). Which caliber drops: weight by the LEVEL the user gave (tacz_ammo.nbt ->
# docs/ammo_rarity.json). A gun does NOT come with ammo: ammo is a separate draw.
AMMO_REF = ("9mm", 24, 50)
# AMMO BY LEVEL (user, 28 Nov 2026, "the same system as the guns"): "1 in N building chests" per LEVEL of the caliber (docs/ammo_rarity.json),
# each level its OWN draw (pool), so one container can have ammo of several levels; when a level comes, AMMO_STACKS stacks (1 to 5) of calibers
# of that level, each stack a caliber drawn with the SAME chance among the level's calibers. Other tiers keep the proportion their old ammo
# chance had to the building chest's (hard chest 1.54x, barrels 0.12x / 0.22x); police station and workshop = the building (as before).
# Replaces (17-27 Nov 2026): one ammo pool (65% of building chests) whose stacks drew a caliber by a weight per level 16/8/4/2/1.35.
# 28 Nov 2026, later (user): building (and workshop) 9 / 15 / 27 / 36 with 1 to 3 stacks; the police station keeps the previous 3 / 5 / 9 / 12 and 1 to 5 stacks
# (AMMO_POLICE_ONE_IN, AMMO_POLICE_STACKS; its own pick tables pick/ammo_<level>_police via pick_name()).
AMMO_ONE_IN = {"Comum": 9, "Incomum": 15, "Raro": 27, "Épico": 36}
AMMO_POLICE_ONE_IN = {"Comum": 3, "Incomum": 5, "Raro": 9, "Épico": 12}
AMMO_LEVEL_KEY = dict(zip(("Comum", "Incomum", "Raro", "Muito raro", "Épico", "Lendário", "Mítico"), LEVEL_IDS))   # pool/table names
# Each time a container "gets ammo" (RATES[...]["ammo"]) there are AMMO_STACKS caliber draws (1 to 3 stacks; the same
# caliber can repeat), each stack at AMMO_SIZE of the original size (9mm 24-50). User's request (15 Nov 2026, option C):
# 1 to 3 stacks at the ORIGINAL size. Consequence: with 2.0 stacks per hit on average, the TOTAL rounds per container
# doubles compared with 1 stack; to keep the total, lower the ammo chance in RATES (x0.5). When a container is opened
# Minecraft splits the stacks into pieces spread over the slots (shuffleAndSplitItems).
AMMO_STACKS = (1, 3)   # 28 Nov 2026 (user): was (1, 5) since 22 Nov 2026 (Personal) / 26 Nov 2026 (public); the police station keeps (1, 5)
AMMO_POLICE_STACKS = (1, 5)
AMMO_SIZE = 1.0
CORE_POOLS = tuple(_g for _g in CORE_POOLS if _g != ("ammo",)) + tuple(("ammo_" + AMMO_LEVEL_KEY[_lv],) for _lv in AMMO_ONE_IN)
# .50 BMG: user's request, 17 Nov 2026 (was 12-25, proportional to the stack of 30)
AMMO_RANGE_OVERRIDE = {"50bmg": (21, 30)}

# ATTACHMENTS (27 Nov 2026, user): they no longer follow the gun chance. Each CATEGORY has its own chance per LEVEL, "1 in N" building
# chests: the chance that the container has ANY attachment of that level in that category (not per item: the N is shared by all the items of
# the level, which are drawn with equal weight). Categories: scope (docs family "scopes"), mag (extended magazines), other (grips, stocks,
# muzzles, lasers) and, only where ATT_SILENCER is set, silencer. Every category is its own pool, so a chest can have one of each.
# The other themes/tiers keep their old proportion to the building chest (the gun chance ratio: police station x2, hard chest x1.67,
# barrels x0.04), computed in the RATES loop below. The level of each item comes from docs/attachments_rarity.json (tools/att_from_nbt.py,
# the user's .nbt) PLUS the overlay below (att_items()): the .nbt does not list them, and att_from_nbt.py --write would erase a hand edit.
ATT_ONE_IN = {
    "scope": {"Comum": 15, "Incomum": 20, "Raro": 32, "Épico": 43},
    "mag": {"Comum": 22, "Raro": 43, "Épico": 81, "Lendário": 244, "Mítico": 290},
    "other": {"Incomum": 19, "Raro": 37},
}
# Added to the loot on 27 Nov 2026 (id -> (family, level)): the 5 craftable TACZ lasers (laser_peq15 is not craftable and oem_side_cover is a
# handguard cover: left out) = Raro, and the muzzle brake that was removed on 26 Nov 2026 = Incomum.
ATT_EXTRA = {"laser_compact": ("laser", "Raro"), "laser_lopro": ("laser", "Raro"), "laser_ngal": ("laser", "Raro"),
             "laser_nightstick": ("laser", "Raro"), "laser_peq6": ("laser", "Raro"),
             "muzzle_brake_cthulhu": ("muzzle", "Incomum")}
# The 9 attachments that reduce the gun noise = the ones with a "silence" field in the TACZ data (checked in tacz-neoforge-1.21.1-1.2.0.jar).
SILENCERS = ("muzzle_silencer_knight_qd", "muzzle_silencer_mirage", "muzzle_silencer_phantom_s1", "muzzle_silencer_ptilopsis",
             "muzzle_silencer_sg", "muzzle_silencer_socom_rc1", "muzzle_silencer_ursus", "muzzle_silencer_vulture",
             "muzzle_silencer_wraith")
# {level: N} of the silencers as a category of their own, or None (they stay among the "other" attachments, Incomum).
ATT_SILENCER = None
if ATT_SILENCER:
    ATT_ONE_IN["silencer"] = ATT_SILENCER
ATT_SCALE = 100            # the attachment pools use 1/100 of a per mille (a barrel has about 6 per mille of scopes: whole per mille is too coarse)
ATT_PICK_TOTAL = 10_000_000  # sum of the weights of a pick/att_<category> table (only the proportion matters)

# HEALING BY LEVEL (LesRaisins and First Aid; user, 26 Nov 2026, from his structure cura.nbt: concrete color above each
# chest). Each item is an INDEPENDENT draw with its own chance, "1 in N" chests, by LEVEL (like the melee weapons: no shared
# weight, an item's chance does not depend on the others). Same table for LesRaisins and First Aid, the same in every theme and
# container type (barrels: x BARREL_ITEM_MULT), except the pharmacy (HEAL_PHARMACY_ONE_IN). The level of each
# item comes from cura.nbt (tools/att_from_nbt.py prints HEAL_LEVEL); blue_concrete = "Muito raro", a level between Raro and Épico.
# Before (until 26 Nov 2026) the chance of each item was typed by hand in ‰ (history of the old values in docs/HISTORY.md).
# Comum/Incomum keep the EXACT old values (4.6% and 2.3%); Raro 1 in 70 (user's proposal), Muito raro 1 in 100, Épico 1 in 200,
# Lendário 1 in 250 (user: "adjust the Legendary to 1 in 250").
# 27 Nov 2026 (user): Épico 200 -> 150, Lendário 250 -> 200 (buildings and houses; PENDING the user's approval of the simulation).
# 28 Nov 2026 (user, "the same system as the guns and the ammo"): HEAL_ONE_IN is now "1 in N chests" for ANY healing item of the LEVEL (LesRaisins +
# First Aid + healing families such as the Personal vaccine), split equally among the items of the level. Each item is still its own draw (First Aid
# and the vaccine are optional mods with their own tables), so each item gets p = 1 - (1 - 1/N)^(1/items) and the level as a whole is exactly 1/N
# (heal_item_chance). Barrels: the level target x BARREL_ITEM_MULT. Values until 27 Nov 2026 (per ITEM): 21.7 / 43.5 / 70 / 100 / 150 / 200.
HEAL_ONE_IN = {"Comum": 7, "Incomum": 19, "Raro": 35, "Muito raro": 58, "Épico": 79, "Lendário": 130}
HEAL_LEVEL = dict(
    lr=dict(vaseline="Comum", ibuprofen="Incomum", amoxycillin="Comum", goldenstar="Comum", blood_pack="Incomum",
            carfak="Raro", ai2="Muito raro", cms="Muito raro", surv12="Épico"),
    fa=dict(plaster="Comum", bandage="Comum", adrenaline_injector="Comum", painkillers="Comum", morphine="Épico",
            defibrillator="Raro", morphine_injector="Lendário"))
# Themes WITHOUT healing items (LesRaisins and First Aid), user's request on 16 Nov 2026. Condensed milk (food) stays.
HEAL_EXCLUDED_THEMES = ("workshop", "gas_station", "police_station")
# PHARMACY, healing BY LEVEL (user, 27 Nov 2026; before: the values frozen from before the reclassification, up to 15% per item):
# "1 in N BARRELS" per item, by level; the chest is twice as likely (N x BARREL_ITEM_MULT, i.e. 1 in N/2: "the chests have the rarity
# reduced by half"). Same table for LesRaisins and First Aid. Barrels and hard barrels = 1 in N; chests and hard chests = 1 in N/2.
# 28 Nov 2026 (user): the pharmacy has its own fixed "1 in N CHESTS" per level (any item of the level, same split as HEAL_ONE_IN), no longer derived from a
# barrel value; barrels = the chest target x BARREL_ITEM_MULT; hard variants = normal. Until 27 Nov 2026: per ITEM, 1 in 21/25/25/27/50/58 per barrel.
HEAL_PHARMACY_ONE_IN = {"Comum": 2, "Incomum": 7, "Raro": 13, "Muito raro": 19, "Épico": 25, "Lendário": 30}

# FOOD: chance per container (‰) and amount; themes=None = every theme. Bread is vanilla (an explicit exception from the
# user) and only in houses. 17 Nov 2026: milk 8% -> 4%, bread 20% -> 16% and 4-12 -> 1-5 (chest; barrel = half).
# `level` (user's request, 26 Nov 2026): rarity CATEGORY of the item, a label only. The chance stays the one in `p` (the
# generator does not read `level`): milk Rare (still 4% = 1 in 25), bread Common (still 16% = 1 in 6.25).
FOOD = dict(condensed_milk=dict(p=40, lo=1, hi=3, themes=("building", "house"), level="Raro"),
            bread=dict(p=160, lo=1, hi=5, themes=("building", "house"), level="Comum"))   # building too since 28 Nov 2026 (user)

# FIRST AID (optional; separate table with neoforge:mod_loaded): chance of EACH item by LEVEL (HEAL_LEVEL["fa"], HEAL_ONE_IN
# above; before 26 Nov 2026 typed by hand: plaster 7.5% "very common", bandage/adrenaline/painkillers 4.6%, defibrillator 2.1%,
# morphine 1.0%, morphine injector 0.5%). The pharmacy has its own table by level (HEAL_PHARMACY_ONE_IN, 27 Nov 2026).
# amount per stack (user's request: plaster 4-14 and bandage 2-10; the max stack of both in First Aid is 16)
FA_COUNT = dict(plaster=(4, 14), bandage=(2, 10), painkillers=(1, 1), morphine=(1, 1), morphine_injector=(1, 1),
                adrenaline_injector=(1, 1), defibrillator=(1, 1))

# LESRAISINS EQUIPMENT (grenades, C4 and melee weapons), user's request on 16 Nov 2026: chance of EACH item per
# container, based on the LesRaisins healing chances (already x0.5): Common = 9.2% (M67), Uncommon = 4.1% (RGN, mean of
# the healing Uncommon items), C4 = 4.1% as well (was 3.0% = midpoint between Uncommon and Rare; same as the RGN since
# 25 Nov 2026), Rare = 2.0% each (Dagger, Karambit; same as SURV12). M67 always 3 to 5, RGN 2 to 4 and C4 always 1
# (1 to 4 only from 25 to 27 Nov 2026; user: back to 1, non-stackable) (grenade max stack = 3: Minecraft splits the excess into
# another stack). The detonator is NOT included: the C4 gives it when thrown (confirmed by the user in game). No
# smoke/flash/molotov/flash shield. All copied from the Personal repository on 26 Nov 2026 (only items that already exist here).
# MELEE WEAPONS BY LEVEL (user, 25 Nov 2026, Personal repository): 1 in N chests per item. Incomum = dagger, karambit;
# Raro = baseball bat. (Before: dagger/karambit 2.0% = 1 in 50, bat 1.5% = 1 in 66.7.) Barrels: half (BARREL_ITEM_MULT).
# 26 Nov 2026 (user): Raro 72 -> 82 (the baseball bat). The user also set Épico 124 and Lendário 180; they only matter for the katanas of the Personal repository.
MELEE_ONE_IN = {"Incomum": 50, "Raro": 82}
# `level` = rarity LABEL (only used by the slot colors, assets/amctaczloot/rarity.json; the chance stays in `p`): by the
# chance of the item (9.2% Comum, 4.1% Incomum, 2.0% Incomum/Raro as in MELEE_ONE_IN).
def _melee(level):
    """A melee weapon of `level`: its chance comes from MELEE_ONE_IN[level], so the level and the chance cannot drift apart."""
    return dict(item="melee", key="MeleeWeaponId", p=PER_MILLE / MELEE_ONE_IN[level], lo=1, hi=1, level=level)


# 28 Nov 2026 (user, cosmetic: the chances do not change): M67 Comum -> Incomum, RGN and C4 Incomum -> Raro.
GEAR = dict(m67=dict(item="throwable", key="ThrowableId", p=92, lo=3, hi=5, level="Incomum"),
            rgn=dict(item="throwable", key="ThrowableId", p=41, lo=2, hi=4, level="Raro"),
            c4=dict(item="throwable", key="ThrowableId", p=41, lo=1, hi=1, level="Raro"),
            dagger=_melee("Incomum"), karambit=_melee("Incomum"), baseball_bat=_melee("Raro"))
GEAR_EXCLUDED_THEMES = ("pharmacy",)
# THROWABLES (M67, RGN, C4) only in the building and the police station (user's request, 18 Nov 2026); melee weapons
# stay in every theme except the pharmacy.
THROWABLE_THEMES = ("building", "police_station")
# Multiplier per theme and item type (user's request, 16 Nov 2026): in the police station the THROWABLE chances double.
GEAR_THEME_MULT = {"police_station": {"throwable": 2.0}}

# BARRELS (user's request, 16 Nov 2026): in the barrel and barrel_hard tiers the chance of LesRaisins healing, First
# Aid, food, equipment, tools, ammo boxes and flashlights is BARREL_ITEM_MULT times the chest chance, in EVERY theme
# (including the pharmacy, which is almost all barrels). Guns, ammo and attachments have their own reduction (RATES);
# backpacks have their own barrel_mult (LEVEL_FAMILIES).
BARREL_ITEM_MULT = 0.5

# TACZ AMMO BOXES (user's request, 17 Nov 2026, "Option B, only buildings and police station, police station with the
# same chances"): empty tacz:ammo_box; the level is custom_data Level (0 iron, 1 gold, 2 diamond, as in the TACZ
# recipes;
# SNBT text so Level is an INTEGER). Chance of EACH box per chest ("1 in N", the same numbers as the backpacks:
# 27 Nov 2026 (user): iron 20, gold 30, diamond 40; before: 14, 20, 30); hard chest = chest. TACZ is a required dependency: no mod condition.
# `rarity` = rarity label (slot colors only; raised on 27 Nov 2026 by the user: iron Raro, gold Muito raro, diamond Épico); `level` = the TACZ box tier.
AMMO_BOX = dict(iron_ammo_box=dict(level=0, rarity="Raro", one_in=20, themes=("building", "police_station")),
                gold_ammo_box=dict(level=1, rarity="Muito raro", one_in=30, themes=("building", "police_station")),
                diamond_ammo_box=dict(level=2, rarity="Épico", one_in=40, themes=("building", "police_station")))

# LEVELED ITEMS FROM OPTIONAL MODS (Sophisticated Backpacks backpacks and TCT Flashlight flashlights; user's request,
# 17 Nov 2026; levels from the user's backpacks.nbt and flashlight.nbt structures). "1 in N" is the chance, per chest,
# of
# EACH ITEM (user's correction, 17 Nov 2026); each item is an independent draw. Houses only ("items exclusive to
# houses"); chest and hard chest equal. Each family has its own tables and loot modifiers with the neoforge:mod_loaded
# condition (mod missing = nothing happens).
# (upgrade slots, inventory slots) of each backpack, as in the user's chests
BACKPACK_COMPONENTS = {"copper_backpack": (1, 45), "iron_backpack": (2, 54), "gold_backpack": (3, 81),
                       "diamond_backpack": (5, 108), "netherite_backpack": (7, 120)}
# item -> (level, "1 in N" for EACH item per chest). 25 Nov 2026 (Personal repository, copied 26 Nov 2026): backpacks N x1.6
# (60% rarer: 13/20/32/45/57 -> 20.8/32/51.2/72/91.2; stack upgrades and advanced pickup unchanged). Backpacks: PER-ITEM values from 18 Nov 2026 (before, per level
# 9/14/20/30/54); Inception Upgrade REMOVED. barrel_mult: 18 Nov 2026, in barrels the SAME chance as in chests; the
# flashlights keep BARREL_ITEM_MULT.
# BY LEVEL since 28 Nov 2026 (user; the same system as the guns and the healing): a family with `one_in` gives each GROUP and LEVEL a "1 in N chests" for
# ANY item of that group and level, split equally (each item its own draw, p = 1-(1-1/N)^(1/items), family_level_chance()); the item tuple is then
# (level, group). Barrels: the target x barrel_mult (default BARREL_ITEM_MULT). Before, the second value was the item's own N
# (backpacks 20.8/32/51.2/72/91.2, upgrades 26/52/63/79 and pickup 29, flashlights 10/16/16).
LEVEL_FAMILIES = {
    "backpacks": dict(mod="sophisticatedbackpacks", themes=("house",), barrel_mult=1.0,
                      one_in={"backpack": {"Comum": 24, "Incomum": 48, "Raro": 82, "Épico": 120, "Lendário": 172},
                              "upgrade": {"Incomum": 20, "Raro": 40, "Épico": 60, "Lendário": 80}},
                      items={"copper_backpack": ("Comum", "backpack"), "iron_backpack": ("Incomum", "backpack"),
                             "gold_backpack": ("Raro", "backpack"), "diamond_backpack": ("Épico", "backpack"),
                             "netherite_backpack": ("Lendário", "backpack"),
                             "stack_upgrade_tier_1": ("Incomum", "upgrade"), "stack_upgrade_tier_2": ("Raro", "upgrade"),
                             "stack_upgrade_tier_3": ("Épico", "upgrade"), "stack_upgrade_tier_4": ("Lendário", "upgrade"),
                             "advanced_pickup_upgrade": ("Raro", "upgrade")}),
    "flashlight": dict(mod="flashlight", themes=("house",),
                       one_in={"light": {"Incomum": 20, "Raro": 40}},
                       items={"flashlight_off": ("Incomum", "light"), "headlamp_helmet": ("Raro", "light"),
                              "night_vision_goggles_helmet": ("Raro", "light")}),
}

# VANILLA TOOLS in the workshop (user's request, 16 Nov 2026; option A: half the chance in barrels). Chance per
# container (‰) in a chest: Rare = 1.0% (iron pickaxe and flint and steel, 40-65% durability left); Legendary = 0.05%
# (undamaged netherite pickaxe; a new class, 10x rarer than Epic).
# `level` = rarity label (slot colors only).
TOOLS = dict(iron_pickaxe=dict(p=10, dur=(0.40, 0.65), themes=("workshop",), level="Raro"),
             flint_and_steel=dict(p=10, dur=(0.40, 0.65), themes=("workshop",), level="Raro"),
             netherite_pickaxe=dict(p=0.5, dur=None, themes=("workshop",), level="Lendário"))

# JUNK: the mod overrides the 36 AMC tables (same paths) so that NO useful vanilla item is left in the containers.
# Only near-useless items go here: name -> (weight, min, max). The same list in every theme.
JUNK = dict(stick=(12, 1, 6), wheat_seeds=(10, 1, 4), beetroot_seeds=(8, 1, 4), melon_seeds=(8, 1, 4),
            pumpkin_seeds=(8, 1, 4), rotten_flesh=(10, 1, 3), bone=(8, 1, 3), paper=(8, 1, 4), bowl=(6, 1, 2),
            glass_bottle=(6, 1, 2), spider_eye=(4, 1, 1))
# how much junk per container: (chance of having any, in ‰, min, max stacks). No Luck effect (junk is not a prize).
# The _hard tiers have the same junk: the prize of the hard containers comes from the mod.
JUNK_SHAPE = {"chest": (1000, 2, 4), "chest_hard": (1000, 2, 4), "barrel": (300, 1, 2), "barrel_hard": (300, 1, 2),
              "pot": (300, 1, 1), "pot_hard": (300, 1, 1)}

# PARK FOUNTAIN (user, 5 Dec 2026): the AMC (2.0.0-malha-livre-e9 on) puts a chest in every park fountain with the table chests/park/chest (scrap only).
# Its loot = the HARD CHEST of the police station: the mod's junk (JUNK_SHAPE["chest_hard"]) replaces the AMC scrap, and the SAME table of the police
# station hard chest is added (a second loot modifier pointing at it, so the two can never drift apart). Not a RATES theme: it has only this one tier.
# With an older AMC the table never exists and the modifier does nothing.
PARK_TABLE = "chests/park/chest"
PARK_LOOT_FROM = "police_station/chest_hard"

# resolution of the per-item draws: total weight PER_MILLE x ITEM_RES (the chance p, in ‰, can be fractional:
# 0.25‰ = 0.025%)
ITEM_RES = 100
# =====================================================================================================================

# GUNS per tier (28 Nov 2026): building chest = sum of 1/N of GUN_ONE_IN; every other theme/tier keeps the proportion its RATES number had to the
# building chest's (GUN_TIER_MULT: hard chest 1.67x, barrels about 1/28 and 1/17), capped at 100%; the police station = the building x POLICE_GUN_COMMONER.
# The attachments use the old multiplier (GUN_TIER_MULT: police station 2x, hard chest 1.67x...) everywhere, so they do not change.
GUN_BUILDING_CHEST = PER_MILLE * sum(1 / _n for _d in GUN_ONE_IN.values() for _n in _d.values())
GUN_TIER_MULT = {_th: {_t: _r["gun"] / RATES["building"]["chest"]["gun"] for _t, _r in _tiers.items() if "gun" in _r}
                 for _th, _tiers in RATES.items()}
for _th, _m in GUN_TIER_MULT.items():
    for _t, _k in _m.items():
        RATES[_th][_t]["gun"] = min(PER_MILLE, round(GUN_BUILDING_CHEST * _k, 2))
for _t, _r in RATES["police_station"].items():
    _r["gun"] = min(PER_MILLE, round(RATES["building"][_t]["gun"] * POLICE_GUN_COMMONER, 2))

# WORKSHOP ammo (user, 27 Nov 2026): the same chance as the building in every tier (65 / 100 / 7.8 / 14.2%). The caliber split (pick/ammo_default,
# AMMO_ONE_IN since 28 Nov 2026) and the number of stacks (AMMO_STACKS) were already shared by every theme. Before: 5 / 8.8 / 1.9 / 3.8%.
for _t, _r in RATES["workshop"].items():
    _r["ammo"] = RATES["building"][_t]["ammo"]

# AMMO per level and tier (28 Nov 2026): the old single ammo chance becomes one draw per level, 1/N x (old chance of the tier / old building chest).
_AMMO_BASE = RATES["building"]["chest"]["ammo"]
for _name, _th in RATES.items():
    for _r in _th.values():
        if "ammo" in _r:
            _k = _r.pop("ammo") / _AMMO_BASE
            for _lv, _n in (AMMO_POLICE_ONE_IN if _name == "police_station" else AMMO_ONE_IN).items():
                _r["ammo_" + AMMO_LEVEL_KEY[_lv]] = min(PER_MILLE, round(PER_MILLE * _k / _n, 2))

# HOUSE guns (user, 27 Nov 2026): every category and level is HOUSE_GUN_RARER times rarer than in the building, in every tier: the house gun chance is
# the building's divided by this (same pick tables = same split by category and level). No ammo and no attachments with them (ATT_EXCLUDED_THEMES).
# 2 decimals in per mille (a fractional rate makes weights() use ATT_SCALE).
HOUSE_GUN_RARER = 3
ATT_EXCLUDED_THEMES = ("house",)
for _t, _r in RATES["house"].items():
    _r["gun"] = round(RATES["building"][_t]["gun"] / HOUSE_GUN_RARER, 2)

# attachments: per category, the building chest chance (ATT_ONE_IN) x this tier's GUN_TIER_MULT (its old gun proportion, uncapped),
# in every theme/tier that has guns. In per mille with 2 decimals (written with ATT_SCALE in weights()).
for _name, _th in RATES.items():
    for _t, _r in _th.items():
        if "gun" in _r and _name not in ATT_EXCLUDED_THEMES:
            _k = GUN_TIER_MULT[_name][_t]
            for _c, _lv in ATT_ONE_IN.items():
                _r["att_" + _c] = round(PER_MILLE * _k * sum(1 / _n for _n in _lv.values()), 2)
                assert _r["att_" + _c] < PER_MILLE, "attachment category above 100%"

GUN_LEVEL = {g: (cat, lv) for cat, d in GUN_LEVELS.items() for lv, gs in d.items() for g in gs.split()}
AMMO_POLICE_THEMES = ("police_station",)


def pick_name(theme, c):
    """Pick table of category `c` in `theme`: PICK[c], except the ammo of the police station (its own stacks, AMMO_POLICE_STACKS)."""
    return PICK[c] + "_police" if theme in AMMO_POLICE_THEMES and c.startswith("ammo_") else PICK[c]


def ammo_stacks(theme):
    return AMMO_POLICE_STACKS if theme in AMMO_POLICE_THEMES else AMMO_STACKS


PICK = {"gun": "gun_default", **{"ammo_" + AMMO_LEVEL_KEY[_lv]: "ammo_" + AMMO_LEVEL_KEY[_lv] for _lv in AMMO_ONE_IN}, **{"att_" + _c: "att_" + _c for _c in ATT_ONE_IN}}   # category -> pick table (pick/...)


def load(p):
    """Reads a JSON file relative to the project root."""
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return json.load(f)


TZ = load("docs/tacz_catalog.json")
CONT = load("docs/containers.json")


# ---------------------------------------------------------------- choosing the items
def eligible_guns():
    """Guns that enter the loot: those with a recipe at the gunsmith table of the TACZ default pack."""
    return {g: v for g, v in TZ["guns"].items() if v["craftable"] and g not in GUN_EXCLUDED}


def gun_weights():
    """Weight of each gun in pick/gun_default: the share of its (category, level) is 1/N (GUN_ONE_IN), split equally among the guns of that level
    (sum ~GUN_WEIGHT_TOTAL). Fails if a (category, level) has guns but no N, or the reverse."""
    guns = eligible_guns()
    for g, v in guns.items():
        assert GUN_LEVEL[g][0] == GUN_TYPE_MERGE.get(v["type"], v["type"]), \
            "level category != TACZ category: " + g
    have = {GUN_LEVEL[g] for g in guns}
    want = {(c, lv) for c, d in GUN_ONE_IN.items() for lv in d}
    assert have == want, "gun (category, level) pairs != GUN_ONE_IN: %s" % sorted(have ^ want)
    n = {}
    for g in guns:
        n[GUN_LEVEL[g]] = n.get(GUN_LEVEL[g], 0) + 1
    tot = sum(1 / v for d in GUN_ONE_IN.values() for v in d.values())
    return {g: max(1, round(GUN_WEIGHT_TOTAL / GUN_ONE_IN[GUN_LEVEL[g][0]][GUN_LEVEL[g][1]] / n[GUN_LEVEL[g]] / tot)) for g in guns}


def ammo_levels():
    """Level of each caliber (docs/ammo_rarity.json). Only calibers used by an eligible gun (7.62x25 and 6.8x51 Fury have no gun in the loot and
    were not rated). Fails if a level has calibers but no N in AMMO_ONE_IN, or the reverse."""
    rar = load("docs/ammo_rarity.json")
    ids = [r["id"] for r in rar]
    assert len(ids) == len(set(ids)) and set(ids) == {v["ammo"].split(":")[1] for v in eligible_guns().values()}, \
        "calibers in the file != calibers of the guns: run tools/att_from_nbt.py"
    lv = {r["id"]: r["level"] for r in sorted(rar, key=lambda r: r["id"])}
    assert set(lv.values()) == set(AMMO_ONE_IN), "ammo levels != AMMO_ONE_IN: %s" % sorted(set(lv.values()) ^ set(AMMO_ONE_IN))
    return lv


def ammo_range(c):
    """Min and max rounds per stack: proportional to the max stack, with 9mm as the reference (AMMO_REF)."""
    if c in AMMO_RANGE_OVERRIDE:
        return AMMO_RANGE_OVERRIDE[c]
    ref, lo9, hi9 = AMMO_REF
    base = TZ["ammo"][ref]["stack"]
    st = TZ["ammo"][c]["stack"] or 30
    lo = max(1, int(lo9 * st / base * AMMO_SIZE + 0.5))
    return lo, max(lo, int(hi9 * st / base * AMMO_SIZE + 0.5))


def att_items():
    """Every attachment of the loot: [(id, family, level, category)]. = docs/attachments_rarity.json + ATT_EXTRA, with the silencers moved to
    their own category and level when ATT_SILENCER is set. Fails if a (category, level) has items but no N in ATT_ONE_IN, or the reverse."""
    rar = load("docs/attachments_rarity.json")
    base = {r["id"]: (r["family"], r["level"]) for r in rar}
    assert len(base) == len(rar), "attachments in the file repeated"
    assert not set(base) & set(ATT_EXTRA), "ATT_EXTRA repeats an attachment of the file"
    base.update(ATT_EXTRA)
    assert set(base) <= set(TZ["attachments"]), "attachment missing from the TACZ catalog"
    assert set(SILENCERS) <= set(base), "silencer outside the loot"
    out = []
    for a, (fam, lv) in base.items():
        cat = "scope" if fam == "scopes" else "mag" if fam == "extended_mag" else "other"
        if ATT_SILENCER and a in SILENCERS:
            cat, lv = "silencer", next(iter(ATT_SILENCER))
        out.append((a, fam, lv, cat))
    have = {(c, lv) for _, _, lv, c in out}
    want = {(c, lv) for c, d in ATT_ONE_IN.items() for lv in d}
    assert have == want, "attachment (category, level) pairs != ATT_ONE_IN: %s" % sorted(have ^ want)
    return out


def att_pick_weights(cat):
    """Weight of each attachment of the category in its pick table: the share of its level is 1/N, split equally among the items of the level."""
    items = [(a, lv) for a, _, lv, c in att_items() if c == cat]
    n = {}
    for _, lv in items:
        n[lv] = n.get(lv, 0) + 1
    return {a: max(1, round(ATT_PICK_TOTAL / ATT_ONE_IN[cat][lv] / n[lv])) for a, lv in items}


# ---------------------------------------------------------------- item JSON
def custom(**kw):
    """Loot function that writes `kw` into the minecraft:custom_data component (JSON object)."""
    return {"function": "minecraft:set_components", "components": {"minecraft:custom_data": kw}}


def count(lo, hi):
    """Loot function for the amount: fixed (lo == hi) or drawn between lo and hi."""
    return {"function": "minecraft:set_count",
            "count": lo if lo == hi else {"type": "minecraft:uniform", "min": lo, "max": hi}}


def gun_spawn_ammo(g):
    """Rounds in the magazine the gun spawns with (GunCurrentAmmoCount)."""
    mag = TZ["guns"][g]["mag"]
    if g in GUN_SPAWN_AMMO_EXCLUDED or not mag:
        return 0
    return int(mag * GUN_SPAWN_AMMO_FRACTION + 0.5)


def e_gun(g):
    """Entry for a TACZ gun.

    custom_data as NBT TEXT (SNBT), not a JSON object: Minecraft turns a small JSON number into a BYTE ("5b"), and TACZ
    only reads the magazine if GunCurrentAmmoCount is an INTEGER (GunItemDataAccessor: contains(key, 3)). In SNBT "5" is
    an integer; "0b" is the boolean for the round in the chamber."""
    snbt = '{GunId:"tacz:%s",GunFireMode:"%s",GunCurrentAmmoCount:%d,HasBulletInBarrel:0b}' % (
        g, TZ["guns"][g]["fire_mode"][0], gun_spawn_ammo(g))
    return {"type": "minecraft:item", "name": "tacz:modern_kinetic_gun",
            "functions": [{"function": "minecraft:set_components", "components": {"minecraft:custom_data": snbt}}]}


def e_ammo(c):
    """Entry for a stack of caliber `c`, with the amount from ammo_range."""
    lo, hi = ammo_range(c)
    return {"type": "minecraft:item", "name": "tacz:ammo", "functions": [custom(AmmoId="tacz:" + c), count(lo, hi)]}


def e_att(a):
    """Entry for a TACZ attachment."""
    return {"type": "minecraft:item", "name": "tacz:attachment", "functions": [custom(AttachmentId="tacz:" + a)]}


def e_lr(i, lo, hi):
    """Entry for a LesRaisins consumable (healing or condensed milk)."""
    return {"type": "minecraft:item", "name": "lrtactical:consumable",
            "functions": [custom(ConsumableId="lrtactical:" + i)] + ([count(lo, hi)] if hi > 1 else [])}


def e_fa(i):
    """Entry for a First Aid item, with the amount from FA_COUNT."""
    lo, hi = FA_COUNT[i]
    return {"type": "minecraft:item", "name": "firstaid:" + i, "functions": [count(lo, hi)] if hi > 1 else []}


def e_gear(i):
    """Entry for a grenade/C4 (lrtactical:throwable) or melee weapon (lrtactical:melee)."""
    d = GEAR[i]
    return {"type": "minecraft:item", "name": "lrtactical:" + d["item"],
            "functions": [custom(**{d["key"]: "lrtactical:" + i})] + ([count(d["lo"], d["hi"])] if d["hi"] > 1 else [])}


def e_tool(i):
    """Entry for a vanilla tool; set_damage uses the fraction of durability LEFT (1.0 = undamaged)."""
    d = TOOLS[i]
    e = {"type": "minecraft:item", "name": "minecraft:" + i}
    if d["dur"]:
        e["functions"] = [{"function": "minecraft:set_damage",
                           "damage": {"type": "minecraft:uniform", "min": d["dur"][0], "max": d["dur"][1]}}]
    return e


def e_ammo_box(i):
    """Entry for an empty TACZ ammo box; Level in SNBT so it is an INTEGER."""
    return {"type": "minecraft:item", "name": "tacz:ammo_box",
            "functions": [{"function": "minecraft:set_components",
                           "components": {"minecraft:custom_data": "{Level:%d}" % AMMO_BOX[i]["level"]}}]}


def e_family_item(fam, i):
    """Entry for an item of an optional family (backpack/upgrade or flashlight); backpacks with their slots."""
    e = {"type": "minecraft:item", "name": "%s:%s" % (LEVEL_FAMILIES[fam]["mod"], i)}
    if i in BACKPACK_COMPONENTS:
        up, inv = BACKPACK_COMPONENTS[i]
        e["functions"] = [{"function": "minecraft:set_components",
                           "components": {"sophisticatedcore:number_of_upgrade_slots": up,
                                          "sophisticatedcore:number_of_inventory_slots": inv}}]
    return e


def e_item(kind, i):
    """Entry for an item with its own chance, by the kind returned by item_chances/fa_chances."""
    if kind == "tool":
        return e_tool(i)
    if kind == "box":
        return e_ammo_box(i)
    if kind == "gear":
        return e_gear(i)
    if kind == "fa":
        return e_fa(i)
    if i == "bread":
        return {"type": "minecraft:item", "name": "minecraft:bread",
                "functions": [count(FOOD["bread"]["lo"], FOOD["bread"]["hi"])]}
    if i == "condensed_milk":
        return e_lr(i, FOOD[i]["lo"], FOOD[i]["hi"])
    return e_lr(i, 1, 1)


# ---------------------------------------------------------------- tables and pools
def table(pools, cond=None):
    """Loot table of type chest; `cond` = NeoForge conditions (e.g. mod_loaded)."""
    t = {"type": "minecraft:chest", "pools": pools}
    if cond:
        t = {"neoforge:conditions": cond, **t}
    return t


def pool(entries, rolls=1, bonus=None):
    """Loot pool; bonus = bonus_rolls (left out when None)."""
    p = {"rolls": rolls, "entries": entries}
    if bonus is not None:
        p["bonus_rolls"] = bonus
    return p


# ---------------------------------------------------------------- category switches (user, 27 Nov 2026: test the loot of one category at a time)
# Every pool of the mod (and of the 36 junk tables) has ONE loot condition that reads a fake scoreboard player "#<name>" of the objective
# TOGGLE_OBJECTIVE, checked each time a container is filled: score <= 0 = on, score >= 1 = off. Without the objective or the player the score
# reads 0 (ScoreboardValue.getFloat in 1.21.1, read in the bytecode), so nothing changes until someone runs a command. In game:
#   /scoreboard objectives add amctaczloot dummy          (once per world)
#   /scoreboard players set #armas amctaczloot 1          (turns the guns off; 0 turns them back on)
TOGGLE_OBJECTIVE = "amctaczloot"
TOGGLES = ("armas", "municao", "acessorios", "caixas_municao", "cura", "explosivos", "armas_brancas", "comida", "ferramentas",
           "mochilas", "lanternas", "lixo")
CORE_TOGGLE = {"gun": "armas", "ammo": "municao"}             # the att_* pools -> "acessorios"
GEAR_TOGGLE = {"throwable": "explosivos", "melee": "armas_brancas"}   # by GEAR[...]["item"]
KIND_TOGGLE = {"lr": "cura", "fa": "cura", "food": "comida", "tool": "ferramentas", "box": "caixas_municao"}
FAMILY_TOGGLE = {"backpacks": "mochilas", "flashlight": "lanternas"}


def toggle_condition(name):
    """Loot condition of the switch `name`: passes while the score of "#name" in TOGGLE_OBJECTIVE is <= 0 (missing = 0)."""
    assert name in TOGGLES, "unknown switch " + name
    return {"condition": "minecraft:value_check",
            "value": {"type": "minecraft:score", "target": {"type": "minecraft:fixed", "name": "#" + name}, "score": TOGGLE_OBJECTIVE},
            "range": {"max": 0}}


def gated(p, name):
    """The pool `p` with the switch `name` added to its conditions (after any condition it already has)."""
    p["conditions"] = p.get("conditions", []) + [toggle_condition(name)]
    return p


def kind_toggle(kind, i):
    """Switch of an item drawn on its own (item_chances / fa_chances)."""
    return GEAR_TOGGLE[GEAR[i]["item"]] if kind == "gear" else KIND_TOGGLE[kind]


def with_w(e, w):
    """Copy of entry `e` with weight `w`."""
    return {**e, "weight": w}


def pick_tables():
    """Pick tables (what drops when the category is drawn). Name -> (JSON, condition or None)."""
    out = {}
    # the "_default" names are kept for compatibility (from when the police station had its own profile)
    out["pick/gun_default"] = (table([pool([with_w(e_gun(g), w) for g, w in gun_weights().items()])]), None)
    for lv in AMMO_ONE_IN:       # one pick table per ammo level: AMMO_STACKS stacks, each a caliber of the level with the same weight
        cals = [c for c, l in ammo_levels().items() if l == lv]
        for suffix, st in (("", AMMO_STACKS), ("_police", AMMO_POLICE_STACKS)):   # police station: its own number of stacks
            out["pick/ammo_" + AMMO_LEVEL_KEY[lv] + suffix] = (table([pool([with_w(e_ammo(c), 1) for c in cals],
                                                                           {"type": "minecraft:uniform", "min": st[0], "max": st[1]})]), None)
    for c in ATT_ONE_IN:
        out["pick/att_" + c] = (table([pool([with_w(e_att(a), w) for a, w in att_pick_weights(c).items()])]), None)
    return out


def junk_tables():
    """Overridden AMC tables, junk only. Name 'theme/tier' -> JSON (abandonedmoderncity namespace)."""
    ents = []
    for i, (w, lo, hi) in JUNK.items():
        e = {"type": "minecraft:item", "name": "minecraft:" + i, "weight": w}
        if hi > 1:
            e["functions"] = [count(lo, hi)]
        ents.append(e)
    out = {}
    for theme in RATES:
        for tier, (chance, lo, hi) in JUNK_SHAPE.items():
            p = {"rolls": lo if lo == hi else {"type": "minecraft:uniform", "min": lo, "max": hi},
                 "bonus_rolls": 0.0, "entries": ents}
            if chance < PER_MILLE:
                p["conditions"] = [{"condition": "minecraft:random_chance", "chance": chance / PER_MILLE}]
            out["%s/%s" % (theme, tier)] = table([gated(p, "lixo")])
    out[PARK_TABLE.split("chests/")[1]] = out[PARK_LOOT_FROM]      # park fountain: the junk of the police station hard chest
    return out


def item_chances(theme, tier="chest"):
    """Items with their own chance in this theme/tier: list of (kind, item, p in ‰).

    Pharmacy: healing with fixed values; barrels: x BARREL_ITEM_MULT."""
    out = []
    for i, lv in ({} if theme in HEAL_EXCLUDED_THEMES else HEAL_LEVEL["lr"]).items():
        out.append(("lr", i, heal_item_chance(theme, tier, lv)))   # barrels already included
    for i, f in FOOD.items():
        if f["themes"] is None or theme in f["themes"]:
            out.append(("food", i, f["p"]))
    for i, d in TOOLS.items():
        if theme in d["themes"]:
            out.append(("tool", i, d["p"]))
    for i, d in AMMO_BOX.items():
        if theme in d["themes"]:
            out.append(("box", i, PER_MILLE / d["one_in"]))
    if theme not in GEAR_EXCLUDED_THEMES:
        for i, d in GEAR.items():
            if d["item"] == "throwable" and theme not in THROWABLE_THEMES:
                continue
            m = GEAR_THEME_MULT.get(theme, {}).get(d["item"], 1.0)
            out.append(("gear", i, min(PER_MILLE, round(d["p"] * m, 4))))   # p may be fractional (1 in 72 = 13.889)
    if tier.startswith("barrel"):
        out = [(k, i, p if k == "lr" else p * BARREL_ITEM_MULT) for k, i, p in out]   # healing ("lr") already has its barrel value
    return out


def heal_items(theme):
    """{level: number of healing items of that level in `theme`}: LesRaisins + First Aid + LEVEL_FAMILIES marked heal=True (the Personal vaccine)."""
    n = {}
    if theme not in HEAL_EXCLUDED_THEMES:
        for lv in list(HEAL_LEVEL["lr"].values()) + list(HEAL_LEVEL["fa"].values()):
            n[lv] = n.get(lv, 0) + 1
    for f in LEVEL_FAMILIES.values():
        if f.get("heal") and theme in f["themes"]:
            for lv, _ in f["items"].values():
                n[lv] = n.get(lv, 0) + 1
    return n


def heal_item_chance(theme, tier, lv):
    """Chance (per mille, 4 decimals) of ONE healing item of level `lv`: the level as a whole is 1 in N (HEAL_PHARMACY_ONE_IN in the pharmacy,
    HEAL_ONE_IN elsewhere; x BARREL_ITEM_MULT in barrels), split equally among the level's items, each an independent draw."""
    n = (HEAL_PHARMACY_ONE_IN if theme == "pharmacy" else HEAL_ONE_IN)[lv]
    target = (BARREL_ITEM_MULT if tier.startswith("barrel") else 1.0) / n
    return round(PER_MILLE * (1 - (1 - target) ** (1 / heal_items(theme)[lv])), 4)


def fa_chances(theme, tier="chest"):
    """First Aid in this theme/tier: list of (item, p in ‰).

    Pharmacy: HEAL_PHARMACY_ONE_IN (chest = N x BARREL_ITEM_MULT); elsewhere, the chance of its level (HEAL_ONE_IN);
    barrels: x BARREL_ITEM_MULT."""
    if theme in HEAL_EXCLUDED_THEMES:
        return []
    out = []
    for i, lv in HEAL_LEVEL["fa"].items():
        out.append((i, heal_item_chance(theme, tier, lv)))   # barrels already included
    return out


def family_chances(fam, theme, tier):
    """[(item, level, item chance in ‰)] for the theme/tier ([] if the family does not apply to the theme)."""
    f = LEVEL_FAMILIES[fam]
    if theme not in f["themes"]:
        return []
    if f.get("heal"):              # a healing item: its chance comes from the healing levels (heal_item_chance, barrels included)
        return [(i, lv, heal_item_chance(theme, tier, lv)) for i, (lv, _) in f["items"].items()]
    m = f.get("barrel_mult", BARREL_ITEM_MULT) if tier.startswith("barrel") else 1.0
    if "one_in" in f:              # by level (28 Nov 2026)
        return [(i, lv, family_level_chance(fam, i, m)) for i, (lv, _) in f["items"].items()]
    return [(i, lv, PER_MILLE / n * m) for i, (lv, n) in f["items"].items()]


def family_level_chance(fam, i, mult=1.0):
    """Chance (per mille, 4 decimals) of item `i` of a by-level family: its group and level as a whole are 1 in one_in[group][level] (x `mult`
    in barrels), split equally among the items of that group and level as independent draws."""
    f = LEVEL_FAMILIES[fam]
    lv, grp = f["items"][i]
    k = sum(1 for v in f["items"].values() if v == (lv, grp))
    return round(PER_MILLE * (1 - (1 - mult / f["one_in"][grp][lv]) ** (1 / k)), 4)


def chance_pool(entry, p, rolls=1, bonus=None):
    """One independent draw: `entry` with chance p (‰, fractions allowed) or nothing.

    Luck raises the chance through `quality` (LUCK_QUALITY), as in the RATES categories. 100% chance: no `empty`."""
    w = max(1, round(p * ITEM_RES))
    q = max(1, round(w * LUCK_QUALITY))
    ents = [{**entry, "weight": w, "quality": q}]
    if w < PER_MILLE * ITEM_RES:
        ents.append({"type": "minecraft:empty", "weight": PER_MILLE * ITEM_RES - w, "quality": -q})
    return pool(ents, rolls, bonus)


def item_pool(kind, i, p):
    """Independent draw of an item from item_chances/fa_chances (with bonus_rolls 0.0, as it always was)."""
    return gated(chance_pool(e_item(kind, i), p, 1, 0.0), kind_toggle(kind, i))


def family_pool(fam, i, p):
    """Independent draw of an item from an optional family (no bonus_rolls)."""
    return gated(chance_pool(e_family_item(fam, i), p), FAMILY_TOGGLE[fam])


def weights(rates):
    """(weight, quality) per category + empty, summing to PER_MILLE at Luck 0 (x ATT_SCALE for the attachment pools) and staying about the same with Luck

    (the empty quality is minus the sum of the others)."""
    sc = ATT_SCALE if all(c.startswith("att_") for c in rates) or any(w != round(w) for w in rates.values()) else 1
    res = {}
    for c, w in rates.items():
        wi = round(w * sc)
        res[c] = (wi, max(1, round(wi * LUCK_QUALITY)))
    res["empty"] = (PER_MILLE * sc - sum(w for w, _ in res.values()), -sum(q for _, q in res.values()))
    assert res["empty"][0] >= 0, "categories above 100%%: %s" % rates
    return res


def main_tables():
    """For each theme/tier: main table (core), First Aid table and optional family tables. Name -> JSON."""
    out = {}
    for theme, tiers in RATES.items():
        for tier, rates in tiers.items():
            rolls, bonus = ROLLS[tier]
            pools = []
            for group in CORE_POOLS:
                part = {k: v for k, v in rates.items() if k in group}
                if not part:
                    continue
                ent = []
                for c, (w, q) in weights(part).items():
                    if c == "empty" and w <= 0:
                        continue          # 100% chance: no empty entry (weight 0 is not valid)
                    if c == "empty":
                        e = {"type": "minecraft:empty"}
                    else:
                        e = {"type": "minecraft:loot_table", "value": "%s:pick/%s" % (MOD, pick_name(theme, c))}
                    ent.append({**e, "weight": w, "quality": q})
                pools.append(gated(pool(ent, rolls, bonus), "acessorios" if group[0].startswith("att_") else
                                  "municao" if group[0].startswith("ammo_") else CORE_TOGGLE[group[0]]))
            for kind, i, p in item_chances(theme, tier):
                pools.append(item_pool(kind, i, p))
            out["%s/%s_core" % (theme, tier)] = table(pools)
            if not fa_chances(theme, tier):
                continue          # theme without First Aid: no table and no loot modifier
            out["%s/%s_firstaid" % (theme, tier)] = table([item_pool("fa", i, p) for i, p in fa_chances(theme, tier)],
                                                           [{"type": "neoforge:mod_loaded", "modid": "firstaid"}])
    for fam, f in LEVEL_FAMILIES.items():
        for theme in f["themes"]:
            for tier in TIERS:
                pools = [family_pool(fam, i, p) for i, _, p in family_chances(fam, theme, tier)]
                cond = [{"type": "neoforge:mod_loaded", "modid": f["mod"]}]
                out["%s/%s_%s" % (theme, tier, fam)] = table(pools, cond)
    return out


# ---------------------------------------------------------------- expected values (the same math as Minecraft)
def eff(w, q, luck):
    """Effective weight of an entry at Luck `luck` (Minecraft rule: floor(weight + quality*Luck), at least 0)."""
    return max(0, math.floor(w + q * luck))


def item_prob(p, luck):
    """Real chance of a per-item draw (the same math as Minecraft, at the resolution of chance_pool)."""
    w = max(1, round(p * ITEM_RES))
    q = max(1, round(w * LUCK_QUALITY))
    a = eff(w, q, luck)
    e = eff(PER_MILLE * ITEM_RES - w, -q, luck)
    return a / (a + e) if a + e else 0.0


def expected(theme, tier, luck):
    """Expected per container (Luck `luck`): gun, ammo, att in stacks; lr, food, gear, tool, box in draws; fa in
    units."""
    rates = RATES[theme][tier]
    rolls, bonus = ROLLS[tier]
    r = rolls + math.floor(bonus * luck)
    res = {k: 0.0 for k in ("gun", "ammo", "att", "lr", "fa", "food", "gear", "tool", "box")}
    for cat_set in CORE_POOLS:
        part = {k: v for k, v in rates.items() if k in cat_set}
        if not part:
            continue
        wq = weights(part)
        tot = sum(eff(w, q, luck) for w, q in wq.values())
        for c in part:
            p = eff(*wq[c], luck) / tot if tot else 0
            avg = sum(ammo_stacks(theme)) / 2 if c.startswith("ammo_") else 1
            res["att" if c.startswith("att_") else "ammo" if c.startswith("ammo_") else c] += r * p * avg
    for i, p0 in fa_chances(theme, tier):             # First Aid: expected units (chance x mean amount)
        res["fa"] += item_prob(p0, luck) * sum(FA_COUNT[i]) / 2
    for kind, i, p0 in item_chances(theme, tier):     # one draw per item (single roll, no bonus)
        res[kind] += item_prob(p0, luck)
    return res


def preview():
    """Prints the expected loot per structure (docs/containers.json), guns per chest and the chance of a chest having
    anything from the mod."""
    rows = []
    for name, v in CONT.items():
        th = v["theme"]
        if th not in RATES:
            continue
        rows.append((th, name, v))
    rows.sort(key=lambda r: (list(RATES).index(r[0]), -r[2]["total"]))
    print("Expected per structure (one copy): guns | ammo stacks | attachments | LesRaisins healing | "
          "First Aid healing")
    print("Luck 0 in detail; 'guns' also at Luck 1/2/3. Decorated pots get nothing from the mod.\n")
    print("%-14s %-30s %5s | %s | %-23s | %6s %6s" % ("theme", "structure", "cont.", "Luck 0: gun  ammo att  LR   FA",
                                                     "guns L0 L1 L2 L3", "LR L3", "FA L3"))
    for th, name, v in rows:
        def tot(luck):
            t = {k: 0.0 for k in ("gun", "ammo", "att", "lr", "fa", "food", "gear", "tool", "box")}
            for tier, n in v["tiers"].items():
                if tier.startswith("pot"):
                    continue
                for k, x in expected(th, tier, luck).items():
                    t[k] += n * x
            return t
        e = [tot(lk) for lk in LUCKS]
        print("%-14s %-30s %5d | %17.1f %4.1f %4.1f %4.1f %4.1f | %5.1f %4.1f %4.1f %4.1f | %5.1f %5.1f" % (
            th, name, v["total"], e[0]["gun"], e[0]["ammo"], e[0]["att"], e[0]["lr"], e[0]["fa"],
            e[0]["gun"], e[1]["gun"], e[2]["gun"], e[3]["gun"], e[3]["lr"], e[3]["fa"]))
    print("\nChests (chest + chest_hard) per gun, Luck 0 / I / II / III  (1 gun in N chests):")
    for th in ("building", "police_station"):
        cells = []
        for lk in LUCKS:
            ex = 0.0
            ch = 0
            for _, _, v in rows:
                if v["theme"] != th:
                    continue
                for tr, c in v["tiers"].items():
                    if tr.startswith("chest"):
                        ex += c * expected(th, tr, lk)["gun"]
                        ch += c
            cells.append("L%d: 1 in %.1f" % (lk, ch / ex))
        print("  %-15s %s" % (th, "   ".join(cells)))
    gun_p = []
    for tr, c in CONT["abandoned_police_station"]["tiers"].items():
        if tr.startswith("pot"):
            continue
        gun_p += [expected("police_station", tr, 0)["gun"]] * c
    dist = [1.0]
    for q in gun_p:
        dist = [(dist[k] if k < len(dist) else 0) * (1 - q) + (dist[k - 1] * q if k > 0 else 0)
                for k in range(len(dist) + 1)]
    print("Police station, Luck 0: chance of at least N guns: "
          + "  ".join("N=%d: %.0f%%" % (n, 100 * sum(dist[n:])) for n in (3, 4, 5, 6, 7, 8)))
    print("\nChance of ONE chest having at least 1 item from the mod (TACZ+LesRaisins | + First Aid), by theme and "
          "Luck:")
    for th in RATES:
        for tier in ("chest", "chest_hard"):
            cells = []
            for lk in LUCKS:
                rolls, bonus = ROLLS[tier]
                r = rolls + math.floor(bonus * lk)
                p_none = 1.0
                for group in CORE_POOLS:
                    part = {k: v for k, v in RATES[th][tier].items() if k in group}
                    if not part:
                        continue
                    wq = weights(part)
                    tot = sum(eff(w, q, lk) for w, q in wq.values())
                    p_none *= (eff(*wq["empty"], lk) / tot) ** r
                for kind, i, p0 in item_chances(th, tier):
                    p_none *= 1.0 - item_prob(p0, lk)
                p_core = 1 - p_none
                pn_fa = 1.0
                for i, p0 in fa_chances(th, tier):
                    pn_fa *= 1.0 - item_prob(p0, lk)
                p_fa = 1 - pn_fa
                cells.append("L%d %4.0f%%|%4.0f%%" % (lk, 100 * p_core, 100 * (1 - (1 - p_core) * (1 - p_fa))))
            print("  %-14s %-11s %s" % (th, tier, "   ".join(cells)))


# ---------------------------------------------------------------- writing + checks
def rarity_map():
    """Lookup file for the client (slot colors): which rarity level each item of the loot has.

    Every level comes from the same data as the loot (GUN_LEVEL, docs/*_rarity.json, HEAL_LEVEL, FOOD, GEAR, AMMO_BOX, TOOLS,
    LEVEL_FAMILIES), so the color follows the rating. Where the level also sets the chance (guns, ammo, attachments, healing outside the
    pharmacy, melee) it is the same field; for the others (grenades, ammo boxes, tools, food) the level is only a label next to a hand-typed chance.
    - "generic": TACZ and LesRaisins use one item id for many things; the real id is in minecraft:custom_data. Key = item id,
      value = {"key": the custom_data field, "levels": {value: level}, optional "default": value to use when the stack has no such field}.
    - "items": items from mods with their own id (value = level). No vanilla item (see below).
    Level = index in LEVEL_NAMES."""
    idx = {n: i for i, n in enumerate(LEVEL_NAMES)}
    lr = {"lrtactical:" + i: idx[lv] for i, lv in HEAL_LEVEL["lr"].items()}
    lr["lrtactical:condensed_milk"] = idx[FOOD["condensed_milk"]["level"]]
    generic = {
        "tacz:modern_kinetic_gun": {"key": "GunId", "levels": {"tacz:" + g: idx[GUN_LEVEL[g][1]] for g in sorted(eligible_guns())}},
        "tacz:ammo": {"key": "AmmoId", "levels": {"tacz:" + r["id"]: idx[r["level"]] for r in load("docs/ammo_rarity.json")}},
        "tacz:attachment": {"key": "AttachmentId", "levels": {"tacz:" + a: idx[lv] for a, _, lv, _c in att_items()}},
        # "default": TACZ reads an ammo box WITHOUT the Level field as level 0 (iron; AmmoBoxItemDataAccessor.getAmmoLevel, TACZ 1.2.0), so a
        # crafted iron box (no Level) must get the same rarity as a looted one ({Level:0}).
        "tacz:ammo_box": {"key": "Level", "default": "0", "levels": {str(d["level"]): idx[d["rarity"]] for d in AMMO_BOX.values()}},
        "lrtactical:consumable": {"key": "ConsumableId", "levels": lr},
    }
    for kind in ("throwable", "melee"):
        generic["lrtactical:" + kind] = {"key": "ThrowableId" if kind == "throwable" else "MeleeWeaponId",
                                         "levels": {"lrtactical:" + i: idx[d["level"]] for i, d in GEAR.items() if d["item"] == kind}}
    items = {"firstaid:" + i: idx[lv] for i, lv in HEAL_LEVEL["fa"].items()}
    # Vanilla items (bread, iron pickaxe, flint and steel, netherite pickaxe) are NOT listed (user's decision, 26 Nov 2026): the
    # client cannot tell a looted bread from any other bread, so every one in the game would get a rarity. Their `level` stays a label.
    for f in LEVEL_FAMILIES.values():
        for i, (lv, _) in f["items"].items():
            items["%s:%s" % (f["mod"], i)] = idx[lv]
    return {"levels": [{"id": i, "name": n, "color": c} for i, n, c in zip(LEVEL_IDS, LEVEL_NAMES, LEVEL_COLORS)],
            "generic": generic, "items": dict(sorted(items.items()))}


def write_json(path, obj):
    """Writes `obj` as indented JSON (2 spaces, UTF-8, trailing newline), creating the folders."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")


def write(out=OUT, assets=ASSETS):
    """Writes every table and loot modifier into `out` (default: src/main/resources/data), rarity.json into `assets`
    and runs check()."""
    base = os.path.join(out, MOD)
    amc_dir = os.path.join(out, AMC)
    for d in (base, amc_dir):
        if os.path.isdir(d):
            shutil.rmtree(d)
    gl = os.path.join(out, "neoforge/loot_modifiers/global_loot_modifiers.json")
    tables, glms = {}, {}
    for n, (t, _) in pick_tables().items():
        tables[n] = t
    for n, t in main_tables().items():
        tables[n] = t
    for n, t in tables.items():
        write_json("%s/loot_table/%s.json" % (base, n), t)
    junk = junk_tables()
    for n, t in junk.items():
        write_json("%s/loot_table/chests/%s.json" % (amc_dir, n), t)
    for n in main_tables():
        theme, rest = n.split("/")
        tier, kind = rest.rsplit("_", 1)
        g = {"type": "neoforge:add_table",
             "conditions": [{"condition": "neoforge:loot_table_id",
                             "loot_table_id": "%s:chests/%s/%s" % (AMC, theme, tier)}],
             "table": "%s:%s" % (MOD, n)}
        modid = "firstaid" if kind == "firstaid" else LEVEL_FAMILIES[kind]["mod"] if kind in LEVEL_FAMILIES else None
        if modid:
            g["neoforge:conditions"] = [{"type": "neoforge:mod_loaded", "modid": modid}]
        glms["%s_%s_%s" % (kind, theme, tier)] = g
    glms["core_park_chest"] = {"type": "neoforge:add_table",          # park fountain = police station hard chest (PARK_LOOT_FROM)
                               "conditions": [{"condition": "neoforge:loot_table_id", "loot_table_id": "%s:%s" % (AMC, PARK_TABLE)}],
                               "table": "%s:%s_core" % (MOD, PARK_LOOT_FROM)}
    for n, g in glms.items():
        write_json("%s/loot_modifiers/%s.json" % (base, n), g)
    write_json(gl, {"replace": False, "entries": ["%s:%s" % (MOD, n) for n in glms]})
    write_json(os.path.join(assets, MOD, "rarity.json"), rarity_map())
    check(base, gl, tables, glms, junk)
    print("written: %d tables, %d loot modifiers, %d overridden AMC tables (junk only)"
          % (len(tables), len(glms), len(junk)))


def check(base, gl, tables, glms, junk):
    """Consistency checks of the generated files; exits with an error if anything is wrong."""
    errs = []
    with open(gl, encoding="utf-8") as f:
        listed = json.load(f)["entries"]
    for e in listed:
        if not os.path.exists("%s/loot_modifiers/%s.json" % (base, e.split(":")[1])):
            errs.append("listed GLM does not exist: " + e)
    for n in glms:
        if "%s:%s" % (MOD, n) not in listed:
            errs.append("GLM exists but is not listed: " + n)
    amc_ids = {"%s:chests/%s/%s" % (AMC, th, ti) for th in RATES for ti in TIERS} | {"%s:%s" % (AMC, PARK_TABLE)}
    for n, g in glms.items():
        if g["table"].split(":")[1] not in tables:
            errs.append("GLM points to a missing table: " + n)
        if g["conditions"][0]["loot_table_id"] not in amc_ids:
            errs.append("target is not an AMC table: " + n)
    for n, t in tables.items():
        s = json.dumps(t)
        for mid in ["firstaid"] + [f["mod"] for f in LEVEL_FAMILIES.values()]:
            if '"%s:' % mid in s and t.get("neoforge:conditions") != [{"type": "neoforge:mod_loaded", "modid": mid}]:
                errs.append("item from mod %s in a table without the mod_loaded condition: %s" % (mid, n))
        if "pot" in n:
            errs.append("decorated pot table generated: " + n)
        for ref in [x for x in s.split('"') if x.startswith(MOD + ":pick/")]:
            if ref.split(":")[1] not in tables:
                errs.append("missing pick table: " + ref)
    # no vanilla item outside the junk list, in ANY generated table (mod + overridden AMC tables)
    allowed = {"minecraft:" + i for i in JUNK} | {"minecraft:bread"} | {"minecraft:" + i for i in TOOLS}
    for n, t in list(tables.items()) + [("amc:" + k, v) for k, v in junk.items()]:
        for name in re.findall(r'"name": "(minecraft:[a-z_0-9]+)"', json.dumps(t)):
            if name not in allowed:
                errs.append("vanilla item outside the junk list in %s: %s" % (n, name))
    # explicit list (not derived from JUNK_SHAPE): if a tier disappeared from the junk, the AMC's vanilla table would
    # come back without warning
    amc_tiers = ("chest", "chest_hard", "barrel", "barrel_hard", "pot", "pot_hard")
    expect = {"%s/%s" % (th, ti) for th in RATES for ti in amc_tiers} | {PARK_TABLE.split("chests/")[1]}
    if set(junk) != expect:
        errs.append("overridden AMC tables != the 36 AMC tables + the park fountain chest")
    for g, v in TZ["guns"].items():
        if v["ammo"].split(":")[1] not in TZ["ammo"]:
            errs.append("ammo of gun %s missing from the catalog" % g)
    if errs:
        print("\n".join("ERROR: " + e for e in errs))
        sys.exit(1)


if __name__ == "__main__":
    preview()
    if "--write" in sys.argv:
        write()
