package com.amctaczloot;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NumericTag;
import net.minecraft.nbt.Tag;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.ResourceManager;
import net.minecraft.server.packs.resources.SimplePreparableReloadListener;
import net.minecraft.util.profiling.ProfilerFiller;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.component.CustomData;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.io.BufferedReader;
import java.io.IOException;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Loads {@code assets/amctaczloot/rarity.json} and answers "what rarity does this item stack have?".
 *
 * <p>Client only. The file is read again every time the resource packs are reloaded (F3+T), so nothing is kept
 * between reloads. If the file is missing or broken, the log gets one warning and every item simply has no rarity
 * (no color, no tooltip line); the game does not crash.
 *
 * <p>Two kinds of items (see {@code rarity_map()} in the generator):
 * <ul>
 *   <li>generic items (TACZ guns, ammo, attachments, ammo boxes and LesRaisins items use ONE item id for many things):
 *       the real id is a field of {@code minecraft:custom_data} (for example {@code GunId});</li>
 *   <li>items with their own id: looked up by the id directly.</li>
 * </ul>
 */
public final class RarityData extends SimplePreparableReloadListener<RarityData.Loaded> {
    private static final Logger LOGGER = LoggerFactory.getLogger(AmcTaczLootClient.MOD_ID);
    private static final ResourceLocation FILE = ResourceLocation.fromNamespaceAndPath(AmcTaczLootClient.MOD_ID, "rarity.json");

    /** The generic items of one item id: which custom_data field holds the real id, and the level of each value. */
    private record Generic(String key, Map<String, Integer> levels) {}

    /** What was read from the file; replaced as a whole on each reload (the game thread reads it, so it is volatile). */
    record Loaded(List<Rarity> levels, Map<String, Generic> generic, Map<String, Integer> items) {
        static final Loaded EMPTY = new Loaded(List.of(), Map.of(), Map.of());
    }

    private static volatile Loaded current = Loaded.EMPTY;

    /** Level of the stack, or {@code null} if the mod does not rate this item. */
    public static Rarity of(ItemStack stack) {
        Loaded d = current;
        if (stack.isEmpty() || d.levels.isEmpty()) {
            return null;
        }
        String id = BuiltInRegistries.ITEM.getKey(stack.getItem()).toString();
        Integer level;
        Generic g = d.generic.get(id);
        if (g != null) {
            level = g.levels.get(customValue(stack, g.key));
        } else {
            level = d.items.get(id);
        }
        return level == null || level < 0 || level >= d.levels.size() ? null : d.levels.get(level);
    }

    /** The value of a field of minecraft:custom_data as text ("tacz:glock_17", or "1" for the number 1), or null. */
    private static String customValue(ItemStack stack, String key) {
        CustomData cd = stack.get(DataComponents.CUSTOM_DATA);
        if (cd == null) {
            return null;
        }
        CompoundTag tag = cd.getUnsafe();   // read only; copyTag() would copy the whole tag on every call
        Tag v = tag.get(key);
        if (v == null) {
            return null;
        }
        return v instanceof NumericTag n ? String.valueOf(n.getAsInt()) : v.getAsString();
    }

    // ------------------------------------------------------------------ loading
    @Override
    protected Loaded prepare(ResourceManager manager, ProfilerFiller profiler) {
        try (BufferedReader r = manager.openAsReader(FILE)) {
            JsonObject root = JsonParser.parseReader(r).getAsJsonObject();
            List<Rarity> levels = new java.util.ArrayList<>();
            for (JsonElement e : root.getAsJsonArray("levels")) {
                JsonObject l = e.getAsJsonObject();
                levels.add(new Rarity(l.get("name").getAsString(), 0xFF000000 | Integer.parseInt(l.get("color").getAsString(), 16)));
            }
            Map<String, Generic> generic = new HashMap<>();
            for (Map.Entry<String, JsonElement> e : root.getAsJsonObject("generic").entrySet()) {
                JsonObject g = e.getValue().getAsJsonObject();
                generic.put(e.getKey(), new Generic(g.get("key").getAsString(), readLevels(g.getAsJsonObject("levels"))));
            }
            return new Loaded(List.copyOf(levels), Map.copyOf(generic), readLevels(root.getAsJsonObject("items")));
        } catch (IOException | RuntimeException ex) {   // missing file, bad JSON, missing field, bad color
            LOGGER.warn("Could not read {}: items will have no rarity colors. {}", FILE, ex.toString());
            return Loaded.EMPTY;
        }
    }

    private static Map<String, Integer> readLevels(JsonObject o) {
        Map<String, Integer> m = new HashMap<>();
        for (Map.Entry<String, JsonElement> e : o.entrySet()) {
            m.put(e.getKey(), e.getValue().getAsInt());
        }
        return Map.copyOf(m);
    }

    @Override
    protected void apply(Loaded loaded, ResourceManager manager, ProfilerFiller profiler) {
        current = loaded;
        LOGGER.info("Rarity: {} levels, {} generic item types, {} items", loaded.levels.size(), loaded.generic.size(), loaded.items.size());
    }
}
