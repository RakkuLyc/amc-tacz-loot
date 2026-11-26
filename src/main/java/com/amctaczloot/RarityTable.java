package com.amctaczloot;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import java.io.Reader;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.function.UnaryOperator;

/**
 * The content of {@code rarity.json} and the lookup "item id (+ custom_data field) -> level".
 *
 * <p>No Minecraft classes here on purpose: this is the logic that went wrong once (a null lookup in an immutable map crashed the
 * game), so it can be run without the game by {@code tests/java/RarityTableCheck.java}.
 */
final class RarityTable {
    static final RarityTable EMPTY = new RarityTable(List.of(), Map.of(), Map.of());

    /** The generic items of one item id: which custom_data field holds the real id, the value to assume when the field is missing (or null), and the level of each value. */
    private record Generic(String key, String defaultValue, Map<String, Integer> levels) {}

    private final List<Rarity> levels;
    private final Map<String, Generic> generic;
    private final Map<String, Integer> items;

    private RarityTable(List<Rarity> levels, Map<String, Generic> generic, Map<String, Integer> items) {
        this.levels = levels;
        this.generic = generic;
        this.items = items;
    }

    /** Reads the file. Throws if it is broken (the caller turns that into a log warning and {@link #EMPTY}). */
    static RarityTable parse(Reader reader) {
        JsonObject root = JsonParser.parseReader(reader).getAsJsonObject();
        List<Rarity> levels = new ArrayList<>();
        for (JsonElement e : root.getAsJsonArray("levels")) {
            JsonObject l = e.getAsJsonObject();
            levels.add(new Rarity(l.get("id").getAsString(), 0xFF000000 | Integer.parseInt(l.get("color").getAsString(), 16)));
        }
        Map<String, Generic> generic = new HashMap<>();
        for (Map.Entry<String, JsonElement> e : root.getAsJsonObject("generic").entrySet()) {
            JsonObject g = e.getValue().getAsJsonObject();
            generic.put(e.getKey(), new Generic(g.get("key").getAsString(),
                    g.has("default") ? g.get("default").getAsString() : null, readLevels(g.getAsJsonObject("levels"))));
        }
        return new RarityTable(List.copyOf(levels), Map.copyOf(generic), readLevels(root.getAsJsonObject("items")));
    }

    private static Map<String, Integer> readLevels(JsonObject o) {
        Map<String, Integer> m = new HashMap<>();
        for (Map.Entry<String, JsonElement> e : o.entrySet()) {
            m.put(e.getKey(), e.getValue().getAsInt());
        }
        return Map.copyOf(m);
    }

    boolean isEmpty() {
        return levels.isEmpty();
    }

    String summary() {
        return levels.size() + " levels, " + generic.size() + " generic item types, " + items.size() + " items";
    }

    /**
     * Level of an item, or {@code null} if the mod does not rate it.
     *
     * @param itemId      registry id, for example "tacz:modern_kinetic_gun"
     * @param customValue gives the text of a custom_data field of the stack (null if the stack has no such field)
     */
    Rarity find(String itemId, UnaryOperator<String> customValue) {
        Integer level;
        Generic g = generic.get(itemId);
        if (g != null) {
            String value = customValue.apply(g.key);
            if (value == null) {
                value = g.defaultValue;   // only the ammo box has one: TACZ itself reads a missing Level as 0
            }
            // an item such as an empty TACZ gun from the creative tab has no GunId: not rated (and Map.get(null) would throw)
            level = value == null ? null : g.levels.get(value);
        } else {
            level = items.get(itemId);
        }
        return level == null || level < 0 || level >= levels.size() ? null : levels.get(level);
    }
}
