package com.amctaczloot;

import java.io.IOException;
import java.io.Reader;
import java.io.StringReader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Map;

/**
 * Runs the rarity lookup (RarityTable) WITHOUT the game, on the real src/main/resources/assets/amctaczloot/rarity.json.
 * Born from a crash (26 Nov 2026): a TACZ gun without GunId made Map.get(null) throw inside the tooltip handler.
 * See "How to test" in CLAUDE.md for the command. Exit code 0 = all passed.
 */
public final class RarityTableCheck {
    private static int failures;

    private static void check(boolean ok, String what) {
        if (!ok) {
            failures++;
            System.out.println("FAIL: " + what);
        }
    }

    private static String idOf(Rarity r) {
        return r == null ? null : r.id();
    }

    public static void main(String[] args) throws IOException {
        RarityTable t;
        try (Reader r = Files.newBufferedReader(Path.of(args[0]), StandardCharsets.UTF_8)) {
            t = RarityTable.parse(r);
        }
        Map<String, String> none = Map.of();
        // custom_data of a stack, as text; a missing field answers null (like RarityData.customValue)
        java.util.function.Function<Map<String, String>, java.util.function.UnaryOperator<String>> cd = m -> m::get;

        // --- the crash: generic item WITHOUT its id field, for every generic type in the file
        for (String id : new String[]{"tacz:modern_kinetic_gun", "tacz:ammo", "tacz:attachment",
                "lrtactical:consumable", "lrtactical:throwable", "lrtactical:melee"}) {
            Rarity r = null;
            try {
                r = t.find(id, cd.apply(none));
            } catch (RuntimeException e) {
                check(false, id + " without custom_data threw " + e);
            }
            check(r == null, id + " without custom_data must have no rarity");
        }
        // --- known values
        check("legendary".equals(idOf(t.find("tacz:modern_kinetic_gun", cd.apply(Map.of("GunId", "tacz:m1014"))))), "m1014 legendary");
        check("common".equals(idOf(t.find("tacz:modern_kinetic_gun", cd.apply(Map.of("GunId", "tacz:glock_17"))))), "glock_17 common");
        check("very_rare".equals(idOf(t.find("lrtactical:consumable", cd.apply(Map.of("ConsumableId", "lrtactical:ai2"))))), "ai2 very rare");
        check("rare".equals(idOf(t.find("tacz:ammo_box", cd.apply(Map.of("Level", "1"))))), "ammo box Level 1 rare");
        // TACZ reads an ammo box without Level as level 0 (iron): same rarity as {Level:0}
        check("uncommon".equals(idOf(t.find("tacz:ammo_box", cd.apply(none)))), "ammo box without Level = iron = uncommon");
        check("uncommon".equals(idOf(t.find("tacz:ammo_box", cd.apply(Map.of("Level", "0"))))), "ammo box Level 0 uncommon");
        check("legendary".equals(idOf(t.find("firstaid:morphine_injector", cd.apply(none)))), "plain id item");
        check("legendary".equals(idOf(t.find("sophisticatedbackpacks:netherite_backpack", cd.apply(none)))), "backpack");
        // --- not rated
        check(t.find("tacz:modern_kinetic_gun", cd.apply(Map.of("GunId", "tacz:does_not_exist"))) == null, "unknown gun id");
        check(t.find("tacz:ammo_box", cd.apply(Map.of("Level", "7"))) == null, "unknown box level");
        check(t.find("minecraft:stick", cd.apply(none)) == null, "vanilla item");
        check(t.find("minecraft:bread", cd.apply(none)) == null, "bread is not rated");
        check(t.find("minecraft:air", cd.apply(none)) == null, "air");
        // --- the colors
        Rarity r = t.find("tacz:modern_kinetic_gun", cd.apply(Map.of("GunId", "tacz:m1014")));
        check(r != null && r.color() == 0xFFFED83D, "legendary color");
        check(r != null && r.colorWithAlpha(0xF2) == 0xF2FED83D, "alpha color");
        check(r != null && r.translationKey().equals("rarity.amctaczloot.level.legendary"), "translation key");
        // --- empty table and broken files
        check(RarityTable.EMPTY.isEmpty() && RarityTable.EMPTY.find("tacz:ammo", cd.apply(none)) == null, "EMPTY");
        for (String bad : new String[]{"", "[]", "{}", "{\"levels\":[{\"id\":\"x\",\"color\":\"ZZZZZZ\"}],\"generic\":{},\"items\":{}}"}) {
            try {
                RarityTable.parse(new StringReader(bad));
                check(false, "broken file accepted: " + bad);
            } catch (RuntimeException expected) {
                // parse throws; RarityData.prepare turns it into a warning
            }
        }
        System.out.println(failures == 0 ? "RarityTableCheck: all passed (" + t.summary() + ")" : failures + " FAILED");
        System.exit(failures == 0 ? 0 : 1);
    }
}
