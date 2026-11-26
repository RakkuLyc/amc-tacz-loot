#!/usr/bin/env python3
"""Reads the user's rarity structures (.nbt, world "Loot eu") and builds docs/ammo_rarity.json,
docs/attachments_rarity.json and the GUN_LEVELS block of tools/gen_loot.py.

Files (26 Nov 2026), all in one folder:
  guns: pistols, rifles, shotguns, smgs, snipers, machinegun, heavy (category = file)   ammo: ammo
  attachments: attachments + miras (sights and scopes)   healing: cura (LesRaisins and First Aid; prints HEAL_LEVEL)
User's rule (17 Nov 2026): the level is the concrete color ABOVE the chest (light gray Common, lime Uncommon, light blue
Rare, magenta Epic, yellow Legendary, orange Mythic); chest with nothing above = unrated ("Sem raridade").
Double chest (26 Nov 2026, user): the two chests count as ONE block, the concrete above either of them counts for both.
blue_concrete (26 Nov 2026) is a new level, "Muito raro" (Very rare), between Rare and Epic, used only by the healing items
(cura.nbt); any unknown color on a chest WITH items stops the script.
The level names are written in Portuguese (Comum, Incomum, Raro, Épico, Lendário, Mítico, Sem raridade) because
tools/gen_loot.py reads them.
Usage: python3 -I tools/att_from_nbt.py <structures folder>           (dry run: prints what would change)
       python3 -I tools/att_from_nbt.py <structures folder> --write   (rewrites the two docs/*.json)
The GUN_LEVELS and HEAL_LEVEL blocks are only printed: paste them into tools/gen_loot.py."""
import glob, gzip, json, os, struct, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # project root: writes into docs/ from any folder

MAX_NBT = 256 << 20     # decompression limit (256 MB): a normal structure has a few KB
COL = {"light_gray_concrete": "Comum", "lime_concrete": "Incomum", "light_blue_concrete": "Raro", "magenta_concrete": "Épico",
       "yellow_concrete": "Lendário", "orange_concrete": "Mítico", "blue_concrete": "Muito raro"}
GUN_FILES = {"pistols": "pistol", "smgs": "smg", "rifles": "rifle", "shotguns": "shotgun", "machinegun": "mg",
             "snipers": "sniper", "heavy": "rpg"}
ID_KEYS = ("GunId", "AmmoId", "AttachmentId")
HEAL_KEYS = ("ConsumableId",)
LEVEL_ORDER = ["Comum", "Incomum", "Raro", "Muito raro", "Épico", "Lendário", "Mítico", "Sem raridade"]


def parse(path):
    with gzip.open(path) as f: b = f.read(MAX_NBT + 1)
    if len(b) > MAX_NBT: sys.exit("%s: larger than %d MB uncompressed (suspicious file)" % (path, MAX_NBT >> 20))
    pos = [0]
    def r(fmt):
        n = struct.calcsize(fmt); v = struct.unpack_from(fmt, b, pos[0]); pos[0] += n; return v[0]
    def s():
        n = r(">H"); v = b[pos[0]:pos[0] + n].decode("utf-8", "replace"); pos[0] += n; return v
    def pl(t):
        if t in (1, 2, 3, 4, 5, 6): return r(">" + {1: "b", 2: "h", 3: "i", 4: "q", 5: "f", 6: "d"}[t])
        if t == 7: n = r(">i"); pos[0] += n; return None
        if t == 8: return s()
        if t == 9: it = r(">b"); n = r(">i"); return [pl(it) for _ in range(n)]
        if t == 10:
            d = {}
            while True:
                tt = r(">b")
                if tt == 0: return d
                k = s(); d[k] = pl(tt)
        if t == 11: n = r(">i"); return [r(">i") for _ in range(n)]
        if t == 12: n = r(">i"); return [r(">q") for _ in range(n)]
        raise ValueError(t)
    t = r(">b"); s(); return pl(t)


def read_levels(path, full=False):
    """{id: level} of one structure (id without the namespace unless `full`). Handles double chests (left/right pair = one block)."""
    d = parse(path); name = os.path.basename(path)
    pal = [p["Name"].replace("minecraft:", "") for p in d["palette"]]
    grid = {tuple(b["pos"]): pal[b["state"]] for b in d["blocks"]}
    chests = {tuple(b["pos"]): b for b in d["blocks"] if pal[b["state"]] == "chest"}
    props = lambda b: d["palette"][b["state"]].get("Properties", {})
    def partner(pos):
        b = chests[pos]; t = props(b).get("type", "single")
        if t == "single": return None
        ax = (1, 0, 0) if props(b)["facing"] in ("north", "south") else (0, 0, 1)   # pair lies across the facing
        c = [q for q in (tuple(a + s * k for a, k in zip(pos, ax)) for s in (1, -1))
             if q in chests and props(chests[q]).get("type") not in (None, "single", t)]
        if len(c) != 1: sys.exit("%s: double chest at %s has no unique partner" % (name, pos))
        return c[0]
    seen, res = set(), {}
    for pos in sorted(chests):
        if pos in seen: continue
        group = [pos] + ([partner(pos)] if partner(pos) else []); seen.update(group)
        colors = {grid[(x, yy, z)] for x, y, z in group for yy in range(y + 1, d["size"][1])
                  if grid.get((x, yy, z)) not in (None, "air")}
        items = [it for q in group for it in chests[q].get("nbt", {}).get("Items", [])]
        if not items:
            continue
        if len(colors) > 1: sys.exit("%s: chest block %s has more than one color above: %s" % (name, group, sorted(colors)))
        c = next(iter(colors), None)
        if c is not None and c not in COL: sys.exit("%s: color %s above %s is not a known level (items present)" % (name, c, group))
        lv = COL[c] if c else "Sem raridade"
        for it in items:
            cd = it.get("components", {}).get("minecraft:custom_data", {})
            k = next((k for k in ID_KEYS + HEAL_KEYS if k in cd), None)
            if k is not None: i = cd[k]
            elif it["id"].startswith("firstaid:"): i = it["id"]          # First Aid items are plain items
            else: sys.exit("%s: item without an id key in %s: %s" % (name, group, it["id"]))
            if not full: i = i.split(":")[1]
            if i in res and res[i] != lv: sys.exit("%s: %s appears with two levels (%s, %s)" % (name, i, res[i], lv))
            res[i] = lv
    return res


def load_all(folder):
    """All the levels the generator needs: (guns {id: (category, level)}, ammo {id: level}, attachments {id: level},
    healing {namespace:id: level})."""
    need = list(GUN_FILES) + ["ammo", "attachments", "miras", "cura"]
    miss = [n for n in need if not os.path.isfile(os.path.join(folder, n + ".nbt"))]
    if miss: sys.exit("folder without %s.nbt: %s (nothing written)" % (".nbt, ".join(miss), folder))
    guns = {}
    for f, cat in GUN_FILES.items():
        for i, lv in read_levels(os.path.join(folder, f + ".nbt")).items():
            if i in guns: sys.exit("gun %s in two files" % i)
            guns[i] = (cat, lv)
    ammo = read_levels(os.path.join(folder, "ammo.nbt"))
    att = read_levels(os.path.join(folder, "attachments.nbt"))
    for i, lv in read_levels(os.path.join(folder, "miras.nbt")).items():
        if i in att: sys.exit("attachment %s in attachments.nbt and miras.nbt" % i)
        att[i] = lv
    return guns, ammo, att, read_levels(os.path.join(folder, "cura.nbt"), full=True)


def check_catalog(guns, ammo, att, cat):
    bad = [("gun", i) for i in guns if i not in cat["guns"]] + [("ammo", i) for i in ammo if i not in cat["ammo"]] \
        + [("attachment", i) for i in att if i not in cat["attachments"]]
    if bad: sys.exit("ids not in docs/tacz_catalog.json: %s" % bad)
    for i, (c, _) in guns.items():
        t = cat["guns"][i]["type"]
        if {"dmr": "rifle"}.get(t, t) != c: sys.exit("gun %s is in the %s file but is type %s in TACZ" % (i, c, t))


def heal_levels_block(heal):
    out = ["HEAL_LEVEL = dict("]
    for kind, pre in (("lr", "lrtactical"), ("fa", "firstaid")):
        items = ", ".join('%s="%s"' % (i.split(":")[1], lv) for i, lv in heal.items() if i.startswith(pre + ":"))
        out.append("    %s=dict(%s)," % (kind, items))
    return "\n".join(out + [")"])


def gun_levels_block(guns):
    out = ["GUN_LEVELS = {"]
    for c in ("pistol", "smg", "rifle", "shotgun", "mg", "sniper", "rpg"):
        parts = []
        for lv in LEVEL_ORDER:
            g = [i for i, (cc, l) in guns.items() if cc == c and l == lv]
            if g: parts.append('%s="%s"' % (lv, " ".join(g)))
        out.append('    "%s": dict(%s),' % (c, ", ".join(parts)))
    return "\n".join(out + ["}"])


def main(folder, write):
    cat = json.load(open(os.path.join(ROOT, "docs/tacz_catalog.json"), encoding="utf-8"))
    guns, ammo, att, heal = load_all(folder); check_catalog(guns, ammo, att, cat)
    old_a = {r["id"]: r for r in json.load(open(os.path.join(ROOT, "docs/ammo_rarity.json"), encoding="utf-8"))}
    old_t = {r["id"]: r for r in json.load(open(os.path.join(ROOT, "docs/attachments_rarity.json"), encoding="utf-8"))}
    new_a = sorted(({"id": i, "level": lv} for i, lv in ammo.items()), key=lambda r: r["id"])
    new_t = sorted(({"id": i, "family": old_t[i]["family"] if i in old_t else cat["attachments"][i]["type"], "level": lv}
                    for i, lv in att.items()), key=lambda r: (r["family"], r["id"]))
    for what, old, new in (("ammo", old_a, {r["id"]: r for r in new_a}), ("attachments", old_t, {r["id"]: r for r in new_t})):
        print("%s: %d -> %d | new: %s | removed: %s | level changed: %d" % (
            what, len(old), len(new), sorted(set(new) - set(old)), sorted(set(old) - set(new)),
            sum(1 for i in new if i in old and old[i]["level"] != new[i]["level"])))
    for what, lst in (("ammo", new_a), ("attachments", new_t)):
        cnt = {}
        for r in lst: cnt[r["level"]] = cnt.get(r["level"], 0) + 1
        print("  %s by level: %s" % (what, {k: cnt[k] for k in LEVEL_ORDER if k in cnt}))
    print("\n" + gun_levels_block(guns) + "\n\n" + heal_levels_block(heal) + "\n")
    if not write:
        print("dry run: nothing written (use --write)"); return
    for name, lst in (("ammo_rarity", new_a), ("attachments_rarity", new_t)):
        with open(os.path.join(ROOT, "docs/%s.json" % name), "w", encoding="utf-8") as f:
            json.dump(lst, f, ensure_ascii=False, indent=1); f.write("\n")
    print("written: docs/ammo_rarity.json, docs/attachments_rarity.json")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--write"]
    if len(args) != 1 or not os.path.isdir(args[0]): sys.exit(__doc__)
    main(args[0], "--write" in sys.argv)
