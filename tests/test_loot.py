#!/usr/bin/env python3
"""Automated tests of the loot tables (no server and no dependencies: only the Python standard library).

Run from the project root:  python3 -m unittest -v

What is checked:
- the files in src/main/resources/data and assets/amctaczloot/rarity.json are exactly what the generator produces now (nothing edited by hand, nothing
  forgotten) and two generations in a row are identical (determinism);
- structure of every table: integer weights > 0, signs of `quality` (Luck) and zero sum in the pools with `empty`;
- the `neoforge:mod_loaded` condition on every table and loot modifier with an item from an optional mod;
- loot modifiers listed, present and pointing only at the 36 AMC tables;
- internal IDs (GunId, AmmoId, ...) exist in the catalogs; no vanilla item outside the junk and the exceptions;
  no decorated pot tables; all 36 AMC tables overridden;
- the chance of each item on disk is the one in the generator's configuration;
- rarity.json (slot colors): every item the mod can drop has exactly one valid level, and no entry is left over;
- the risk of overflowing a 9-slot container (dispensers/droppers get the `barrel` table) is below 1 in 2,000.

Limit: the tests that compare with the configuration import gen_loot itself; when refactoring the generator, the proof
that "nothing changed" is the hash of the generated files against a baseline, not these tests.
"""
import contextlib
import filecmp
import io
import json
import math
import os
import re
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import gen_loot as G  # noqa: E402

DATA = os.path.join(ROOT, "src/main/resources/data")
ASSETS = os.path.join(ROOT, "src/main/resources/assets")
OPTIONAL_MODS = ("firstaid", "sophisticatedbackpacks", "flashlight")
# Max stack of the items whose drawn amount can exceed it (checked in the jars: LesRaisins index/throwable/*.json;
# First Aid stacksTo(16)). Only used by the container overflow math.
THROWABLE_STACK = {"m67": 3, "rgn": 3, "c4": 1}
FIRSTAID_STACK = 16


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def all_tables():
    out = {}
    for dp, _, fs in os.walk(DATA):
        for f in fs:
            p = os.path.join(dp, f)
            if "/loot_table/" in p:
                out[os.path.relpath(p, DATA)] = load(p)
    return out


TABLES = all_tables()
AMC_IDS = {"%s:chests/%s/%s" % (G.AMC, th, ti) for th in G.RATES
           for ti in ("chest", "chest_hard", "barrel", "barrel_hard", "pot", "pot_hard")} | {G.AMC + ":" + G.PARK_TABLE}


class Generated(unittest.TestCase):
    def test_disk_equals_generator_and_deterministic(self):
        """What is in the repository = what the generator produces; two generations in a row are equal."""
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            for d in (a, b):
                with contextlib.redirect_stdout(io.StringIO()):
                    # write() runs check() and exits with an error if anything is wrong
                    G.write(os.path.join(d, "data"), os.path.join(d, "assets"))
            for d in (a, b):
                cmp = filecmp.dircmp(os.path.join(d, "data"), DATA)
                self.assertEqual(self._diff(cmp), [], "files differ from the repository (run gen_loot.py --write)")
                # assets/ also holds hand-written files (lang/); the generator owns only rarity.json
                self.assertTrue(filecmp.cmp(os.path.join(d, "assets", G.MOD, "rarity.json"),
                                            os.path.join(ASSETS, G.MOD, "rarity.json"), shallow=False),
                                "rarity.json differs from the repository (run gen_loot.py --write)")

    def _diff(self, cmp):
        out = cmp.left_only + cmp.right_only + cmp.diff_files + cmp.funny_files
        for name in cmp.common_files:
            if not filecmp.cmp(os.path.join(cmp.left, name), os.path.join(cmp.right, name), shallow=False):
                out.append(os.path.join(cmp.left, name))
        for sub in cmp.subdirs.values():
            out += self._diff(sub)
        return sorted(set(out))


class Structure(unittest.TestCase):
    def test_weights_and_luck_signs(self):
        for name, t in TABLES.items():
            self.assertEqual(t["type"], "minecraft:chest", name)
            for i, p in enumerate(t["pools"]):
                where = "%s pool %d" % (name, i)
                for e in p["entries"]:
                    w = e.get("weight", 1)
                    self.assertTrue(isinstance(w, int) and w > 0, "%s: peso inválido %r" % (where, w))
                    q = e.get("quality", 0)
                    if e["type"] == "minecraft:empty":
                        self.assertLessEqual(q, 0, where + ": empty with a positive quality")
                    else:
                        self.assertGreaterEqual(q, 0, where + ": item with a negative quality")
                if any(e["type"] == "minecraft:empty" for e in p["entries"]):
                    self.assertEqual(sum(e.get("quality", 0) for e in p["entries"]), 0,
                                     where + ": sum of the qualities != 0")

    def test_optional_mods_have_condition(self):
        for name, t in TABLES.items():
            s = json.dumps(t)
            mods = {c.get("modid") for c in t.get("neoforge:conditions", [])}
            for m in OPTIONAL_MODS:
                if '"%s:' % m in s:
                    self.assertIn(m, mods, "%s: item from %s without the mod_loaded condition" % (name, m))

    def test_loot_modifiers(self):
        gl = load(os.path.join(DATA, "neoforge/loot_modifiers/global_loot_modifiers.json"))
        self.assertIs(gl["replace"], False)
        folder = os.path.join(DATA, G.MOD, "loot_modifiers")
        files = {f[:-5] for f in os.listdir(folder)}
        self.assertEqual(set(e.split(":")[1] for e in gl["entries"]), files, "list != loot modifier files")
        for f in files:
            g = load(os.path.join(folder, f + ".json"))
            self.assertIn(g["conditions"][0]["loot_table_id"], AMC_IDS, f + ": target outside the AMC tables")
            ns, path = g["table"].split(":")
            t = TABLES.get(os.path.join(ns, "loot_table", path + ".json"))
            self.assertIsNotNone(t, f + ": missing table")
            self.assertEqual({c["modid"] for c in g.get("neoforge:conditions", [])},
                             {c["modid"] for c in t.get("neoforge:conditions", [])}, f + ": condition != the table's")

    def test_ids_exist_in_catalogs(self):
        lr = load(os.path.join(ROOT, "docs/lr_catalog.json"))
        known = {"GunId": G.TZ["guns"], "AmmoId": G.TZ["ammo"], "AttachmentId": G.TZ["attachments"], "ConsumableId": lr,
                 "ThrowableId": THROWABLE_STACK,
                 "MeleeWeaponId": {i for i, d in G.GEAR.items() if d["item"] == "melee"}}
        pattern = (r'(GunId|AmmoId|AttachmentId|ConsumableId|ThrowableId|MeleeWeaponId)'
                   r'\\?"?\s*:\s*\\?"[a-z]+:([a-z_0-9]+)')
        found = 0
        for name, t in TABLES.items():
            for kind, iid in re.findall(pattern, json.dumps(t)):
                found += 1
                self.assertIn(iid, known[kind], "%s: %s=%s missing from the catalog" % (name, kind, iid))
        # sanity check of the search pattern, not a correctness limit: 390 IDs on 26 Nov 2026 (was >400 before 12 items left the loot)
        self.assertGreater(found, 300, "the internal ID search found almost nothing: broken pattern?")

    def test_all_36_amc_tables_overridden(self):
        """The 36 AMC tables (6 themes x 6 tiers, fixed list here) exist as junk.

        Without one of them the AMC's vanilla loot would come back."""
        themes = ("building", "police_station", "pharmacy", "house", "workshop", "gas_station")
        tiers = ("chest", "chest_hard", "barrel", "barrel_hard", "pot", "pot_hard")
        want = {os.path.join(G.AMC, "loot_table/chests", th, ti + ".json") for th in themes for ti in tiers}
        want.add(os.path.join(G.AMC, "loot_table", "chests", "park", "chest.json"))   # park fountain (AMC 2.0.0-e9 on): 37th table
        got = {n for n in TABLES if n.startswith(os.path.join(G.AMC, "loot_table/chests") + os.sep)}
        self.assertEqual(got, want)

    def test_park_fountain_is_the_police_hard_chest(self):
        """Park fountain (5 Dec 2026): junk = the police station hard chest's, and a loot modifier pointing at the SAME mod table."""
        park = os.path.join(G.AMC, "loot_table/chests/park/chest.json")
        police = os.path.join(G.AMC, "loot_table/chests/police_station/chest_hard.json")
        self.assertEqual(TABLES[park], TABLES[police])
        glm = load(os.path.join(DATA, G.MOD, "loot_modifiers/core_park_chest.json"))
        ref = load(os.path.join(DATA, G.MOD, "loot_modifiers/core_police_station_chest_hard.json"))
        self.assertEqual(glm["table"], ref["table"])
        self.assertEqual(glm["conditions"][0]["loot_table_id"], G.AMC + ":chests/park/chest")
        self.assertNotIn("neoforge:conditions", glm)

    def test_no_pot_tables_and_vanilla_only_junk(self):
        allowed = {"minecraft:" + i for i in list(G.JUNK) + list(G.TOOLS)} | {"minecraft:bread"}
        for name, t in TABLES.items():
            if name.startswith(G.MOD + "/"):
                self.assertNotRegex(name, r"/pot(_hard)?_", "decorated pot table in the mod namespace")
            for item in re.findall(r'"name": "(minecraft:[a-z_0-9]+)"', json.dumps(t)):
                self.assertIn(item, allowed, "%s: vanilla item outside the junk" % name)


class Switches(unittest.TestCase):
    """Category switches (scoreboard): every pool has exactly one, with a known name, and the obvious pools use the right one."""

    @staticmethod
    def _switches(pool):
        return [c for c in pool.get("conditions", []) if c.get("condition") == "minecraft:value_check"]

    def test_every_pool_has_one_switch(self):
        used = set()
        for name, t in TABLES.items():
            sub = name.split(os.sep)
            if sub[0] == G.MOD and sub[2] in ("pick", "sw"):
                continue                      # sub-tables: only reached through a pool that already has its switch
            for p in t["pools"]:
                sw = self._switches(p)
                self.assertEqual(len(sw), 1, "%s: a pool without exactly one switch" % name)
                c = sw[0]
                self.assertEqual(c["range"], {"max": 0}, name)
                self.assertEqual(c["value"]["type"], "minecraft:score", name)
                self.assertEqual(c["value"]["score"], G.TOGGLE_OBJECTIVE, name)
                self.assertEqual(c["value"]["target"]["type"], "minecraft:fixed", name)
                tn = c["value"]["target"]["name"]
                self.assertTrue(tn.startswith("#") and tn[1:] in G.TOGGLES, "%s: unknown switch %s" % (name, tn))
                used.add(tn[1:])
                self._check_meaning(name, p, tn[1:])
        self.assertEqual(used, set(G.TOGGLES), "switches never used or missing")

    def _check_meaning(self, name, p, sw):
        txt = json.dumps(p["entries"])
        if name.startswith(G.AMC + os.sep):
            self.assertEqual(sw, "lixo", name)
            return
        want = None
        if "pick/gun_" in txt:
            want = "armas"
        elif "pick/att_" in txt:
            want = "acessorios"
        elif "pick/ammo_" in txt:
            want = "municao"
        elif '"tacz:ammo_box"' in txt:
            want = "caixas_municao"
        elif any(re.search(r'ConsumableId[^,}]*%s' % f, txt) for f in G.FOOD):
            want = "comida"                   # condensed milk is a LesRaisins consumable, but it is food
        elif '"firstaid:' in txt or '"lrtactical:consumable"' in txt:
            want = "cura"
        elif '"sophisticatedbackpacks:' in txt:
            want = "mochilas"
        elif '"flashlight:' in txt:
            want = "lanternas"
        elif '"lrtactical:throwable"' in txt:
            want = "explosivos"
        elif '"lrtactical:melee"' in txt:
            want = "armas_brancas"
        if want:
            self.assertEqual(sw, want, "%s: pool %s has switch %s" % (name, txt[:80], sw))


class Chances(unittest.TestCase):
    def test_each_item_chance_equals_config(self):
        """Chance of each draw on disk (Luck 0) = the generator's configuration, in every theme and tier."""
        for th in G.RATES:
            for ti in G.TIERS:
                want = {i: p / 1000 for _, i, p in G.item_chances(th, ti)}
                want.update({i: p / 1000 for i, p in G.fa_chances(th, ti)})
                for fam in G.LEVEL_FAMILIES:
                    want.update({i: p / 1000 for i, _, p in G.family_chances(fam, th, ti)})
                core = {G.pick_name(th, c): v / 1000 for c, v in G.RATES[th][ti].items()}   # key = pick table name
                got, got_core = {}, {}
                for kind in ("core", "firstaid", "backpacks", "flashlight"):
                    t = TABLES.get(os.path.join(G.MOD, "loot_table", th, "%s_%s.json" % (ti, kind)))
                    for p in (t or {"pools": []})["pools"]:
                        tot = sum(e["weight"] for e in p["entries"])
                        for e in p["entries"]:
                            if e["type"] == "minecraft:loot_table":
                                got_core[e["value"].split("pick/")[1]] = e["weight"] / tot
                            elif e["type"] == "minecraft:item":
                                got[self._item_name(e)] = e["weight"] / tot
                where = "%s/%s" % (th, ti)
                self.assertEqual(set(got), set(want), where + ": items on disk != configuration")
                self.assertEqual(set(got_core), set(core), where + ": categories on disk != configuration")
                for k in want:
                    self.assertAlmostEqual(got[k], want[k], delta=max(0.5e-5, 0.005 * want[k]),
                                           msg="%s %s" % (where, k))
                for k in core:
                    self.assertAlmostEqual(got_core[k], core[k], places=9, msg="%s [%s]" % (where, k))

    def test_families_by_level(self):
        """Families with `one_in` (backpacks, upgrades, flashlights, tool belts; 28 Nov 2026): ANY item of a group and level = 1 in N (barrels: x barrel_mult)."""
        for fam, f in G.LEVEL_FAMILIES.items():
            if "one_in" not in f:
                continue
            keys = {v for v in f["items"].values()}
            self.assertEqual(keys, {(lv, g) for g, d in f["one_in"].items() for lv in d}, fam)   # no N without items, no items without N
            for th in f["themes"]:
                for ti in G.TIERS:
                    p = {i: q / 1000 for i, _, q in G.family_chances(fam, th, ti)}
                    m = f.get("barrel_mult", G.BARREL_ITEM_MULT) if ti.startswith("barrel") else 1.0
                    for lv, g in keys:
                        none = 1.0
                        for i, v in f["items"].items():
                            if v == (lv, g):
                                none *= 1 - p[i]
                        want = m / f["one_in"][g][lv]
                        self.assertAlmostEqual(1 - none, want, delta=0.001 * want, msg="%s %s/%s %s %s" % (fam, th, ti, g, lv))

    @staticmethod
    def _item_name(e):
        s = json.dumps(e.get("functions", []))
        m = re.search(r'(?:ConsumableId|ThrowableId|MeleeWeaponId)\\?"?\s*:\s*\\?"[a-z]+:([a-z_0-9]+)', s)
        if m:
            return m.group(1)
        if e["name"] == "tacz:ammo_box":
            level = int(re.search(r"Level:(\d+)", s).group(1))
            return [k for k, d in G.AMMO_BOX.items() if d["level"] == level][0]
        return e["name"].split(":")[1]


class Rarity(unittest.TestCase):
    """assets/amctaczloot/rarity.json: the color of each slot comes from here, so every item of the loot must be in it."""
    R = load(os.path.join(ASSETS, G.MOD, "rarity.json"))

    @staticmethod
    def _custom(entry):
        """custom_data of an entry as a dict of strings (it can be a JSON object or SNBT text)."""
        out = {}
        for f in entry.get("functions", []):
            cd = f.get("components", {}).get("minecraft:custom_data")
            if isinstance(cd, dict):
                out.update({k: str(v) for k, v in cd.items()})
            elif isinstance(cd, str):
                out.update({k: v.strip('"') for k, v in re.findall(r'(\w+):("[^"]*"|\w+?)b?[,}]', cd)})
        return out

    def _lookup(self, name, cd):
        """Level index of (item id, custom_data) according to rarity.json, or None."""
        g = self.R["generic"].get(name)
        if g:
            return g["levels"].get(cd.get(g["key"]))
        return self.R["items"].get(name)

    def test_level_names_are_translated(self):
        """The player sees the level name from the language files, never the Portuguese name of the data."""
        en = load(os.path.join(ASSETS, G.MOD, "lang/en_us.json"))
        pt = load(os.path.join(ASSETS, G.MOD, "lang/pt_br.json"))
        for l in self.R["levels"]:
            k = "rarity.amctaczloot.level." + l["id"]
            self.assertIn(k, en)
            self.assertIn(k, pt)
        self.assertEqual([en["rarity.amctaczloot.level." + i] for i in G.LEVEL_IDS],
                         ["Common", "Uncommon", "Rare", "Very Rare", "Epic", "Legendary", "Mythic"])

    def test_levels_table(self):
        self.assertEqual([l["name"] for l in self.R["levels"]], list(G.LEVEL_NAMES))
        self.assertEqual([l["id"] for l in self.R["levels"]], list(G.LEVEL_IDS))
        for l in self.R["levels"]:
            self.assertRegex(l["color"], r"^[0-9A-F]{6}$")
        n = len(self.R["levels"])
        values = list(self.R["items"].values()) + [v for g in self.R["generic"].values() for v in g["levels"].values()]
        for v in values:
            self.assertTrue(isinstance(v, int) and 0 <= v < n, "level out of range: %r" % v)

    def test_every_loot_item_has_exactly_one_level_and_nothing_is_left_over(self):
        junk = {"minecraft:" + i for i in G.JUNK}
        vanilla = {"minecraft:bread"} | {"minecraft:" + i for i in G.TOOLS}   # on purpose NOT in rarity.json (see the next test)
        used, missing = set(), []
        for name, t in TABLES.items():
            if "/" + G.AMC + "/" in "/" + name:      # overridden AMC tables: junk only
                continue
            for p in t["pools"]:
                for e in p["entries"]:
                    if e["type"] != "minecraft:item" or e["name"] in junk | vanilla:
                        continue
                    cd = self._custom(e)
                    g = self.R["generic"].get(e["name"])
                    key = (e["name"], cd.get(g["key"])) if g else (e["name"], None)
                    if self._lookup(e["name"], cd) is None:
                        missing.append("%s in %s" % (key, name))
                    used.add(key)
        self.assertEqual(missing, [])
        have = {(n, None) for n in self.R["items"]} | {(n, v) for n, g in self.R["generic"].items() for v in g["levels"]}
        self.assertEqual(sorted(have - used, key=str), [], "entries in rarity.json that the loot never drops")

    def test_no_vanilla_item_has_a_rarity(self):
        """User's decision (26 Nov 2026): a looted bread or iron pickaxe looks like any other one, so no vanilla item is rated."""
        self.assertEqual([n for n in self.R["items"] if n.startswith("minecraft:")], [])
        self.assertEqual([n for n in self.R["generic"] if n.startswith("minecraft:")], [])

    def test_level_matches_the_source_data(self):
        """Spot checks of the source of each family (the full coverage is the test above)."""
        L = {n: i for i, n in enumerate(G.LEVEL_NAMES)}
        gen = self.R["generic"]
        self.assertEqual(gen["tacz:modern_kinetic_gun"]["levels"]["tacz:glock_17"], L["Comum"])
        self.assertEqual(gen["tacz:modern_kinetic_gun"]["levels"]["tacz:m1014"], L["Lendário"])
        self.assertEqual(gen["lrtactical:consumable"]["levels"]["lrtactical:ai2"], L["Muito raro"])
        self.assertEqual(gen["tacz:ammo_box"]["levels"], {"0": L["Raro"], "1": L["Muito raro"], "2": L["Épico"]})
        self.assertEqual(gen["tacz:ammo_box"]["default"], "0")      # TACZ reads a box without Level as level 0
        self.assertEqual([k for k, g in gen.items() if "default" in g], ["tacz:ammo_box"])
        self.assertEqual(self.R["items"]["firstaid:morphine_injector"], L["Lendário"])
        self.assertEqual(self.R["items"]["sophisticatedbackpacks:netherite_backpack"], L["Lendário"])


class Overflow(unittest.TestCase):
    """Number of stacks per container (exact distribution, Luck 0).

    Adds core + First Aid + backpacks + flashlights + AMC junk."""
    LIMIT = 5e-4  # 1 in 2,000 (26 Nov 2026: ammo 1-5 stacks x1.25 and C4 1-4, copied from the Personal repository; worst case police_station barrel_hard ~1 in 2,283; before: 1 in 100,000)

    def test_nine_slot_containers(self):
        # Only the AMC `barrel` tables: dispensers and droppers (the only 9-slot containers) get the barrel table, not barrel_hard (verified, see CLAUDE.md).
        # 28 Nov 2026 (user's choice): since ammo is drawn per level (up to 4 draws of 1-5 stacks), barrel_hard is about 1 in 770 and is no longer checked here;
        # it only goes into 27-slot barrels, where nothing is lost.
        for th in G.RATES:
            for ti in ("barrel",):
                d = self._dist(TABLES[os.path.join(G.AMC, "loot_table/chests", th, ti + ".json")])
                for kind in ("core", "firstaid", "backpacks", "flashlight"):
                    t = TABLES.get(os.path.join(G.MOD, "loot_table", th, "%s_%s.json" % (ti, kind)))
                    if t:
                        d = self._conv(d, self._dist(t))
                self.assertLess(sum(d[10:]), self.LIMIT, "%s/%s: chance of more than 9 stacks" % (th, ti))

    @staticmethod
    def _conv(a, b):
        r = [0.0] * (len(a) + len(b) - 1)
        for i, x in enumerate(a):
            for j, y in enumerate(b):
                r[i + j] += x * y
        return r

    def _max_stack(self, e):
        if e["name"] == "lrtactical:throwable":
            return THROWABLE_STACK[re.search(r'"ThrowableId": "lrtactical:([a-z_0-9]+)"', json.dumps(e)).group(1)]
        if e["name"].startswith("firstaid:"):
            return FIRSTAID_STACK
        return 64        # ammo always fits the caliber's stack; the other items have a stack >= the max drawn

    def _entry(self, e):
        if e["type"] == "minecraft:empty":
            return [1.0]
        if e["type"] == "minecraft:loot_table":
            ns, path = e["value"].split(":")
            return self._dist(TABLES[os.path.join(ns, "loot_table", path + ".json")])
        lo = hi = 1
        for f in e.get("functions", []):
            if f["function"] == "minecraft:set_count":
                c = f["count"]
                lo, hi = (c, c) if isinstance(c, int) else (int(c["min"]), int(c["max"]))
        d = [0.0] * 8
        for c in range(lo, hi + 1):
            d[math.ceil(c / self._max_stack(e))] += 1 / (hi - lo + 1)
        return d

    def _pool(self, p):
        tot = sum(e.get("weight", 1) for e in p["entries"])
        one = [0.0]
        for e in p["entries"]:
            d = self._entry(e)
            one += [0.0] * (len(d) - len(one))
            for i, x in enumerate(d):
                one[i] += e.get("weight", 1) / tot * x
        r = p["rolls"]
        rolls = {int(r): 1.0} if not isinstance(r, dict) else {k: 1 / (int(r["max"]) - int(r["min"]) + 1)
                                                                for k in range(int(r["min"]), int(r["max"]) + 1)}
        out = [0.0]
        for k, pk in rolls.items():
            d = [1.0]
            for _ in range(k):
                d = self._conv(d, one)
            out = [(out[i] if i < len(out) else 0) + pk * (d[i] if i < len(d) else 0)
                   for i in range(max(len(out), len(d)))]
        chance = 1.0
        for c in p.get("conditions", []):
            if c["condition"] == "minecraft:random_chance":
                chance *= c["chance"]
        return [(1 - chance) + chance * out[0]] + [chance * x for x in out[1:]]

    def _dist(self, t):
        d = [1.0]
        for p in t["pools"]:
            d = self._conv(d, self._pool(p))
        return d


if __name__ == "__main__":
    unittest.main()
