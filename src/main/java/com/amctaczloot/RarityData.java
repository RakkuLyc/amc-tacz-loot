package com.amctaczloot;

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
public final class RarityData extends SimplePreparableReloadListener<RarityTable> {
    private static final Logger LOGGER = LoggerFactory.getLogger(AmcTaczLootClient.MOD_ID);
    private static final ResourceLocation FILE = ResourceLocation.fromNamespaceAndPath(AmcTaczLootClient.MOD_ID, "rarity.json");

    /** What was read from the file; replaced as a whole on each reload (the game thread reads it, so it is volatile). */
    private static volatile RarityTable current = RarityTable.EMPTY;
    private static volatile boolean lookupFailureLogged;

    /**
     * Level of the stack, or {@code null} if the mod does not rate this item.
     *
     * <p>Purely cosmetic, so it must never take the game down: any unexpected error is logged ONCE and the item gets no rarity.
     */
    public static Rarity of(ItemStack stack) {
        RarityTable t = current;
        if (stack.isEmpty() || t.isEmpty()) {
            return null;
        }
        try {
            return t.find(BuiltInRegistries.ITEM.getKey(stack.getItem()).toString(), key -> customValue(stack, key));
        } catch (RuntimeException ex) {
            if (!lookupFailureLogged) {
                lookupFailureLogged = true;
                LOGGER.error("Rarity lookup failed for {} (further failures are not logged)", stack, ex);
            }
            return null;
        }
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
    protected RarityTable prepare(ResourceManager manager, ProfilerFiller profiler) {
        try (BufferedReader r = manager.openAsReader(FILE)) {
            return RarityTable.parse(r);
        } catch (IOException | RuntimeException ex) {   // missing file, bad JSON, missing field, bad color
            LOGGER.warn("Could not read {}: items will have no rarity colors. {}", FILE, ex.toString());
            return RarityTable.EMPTY;
        }
    }

    @Override
    protected void apply(RarityTable loaded, ResourceManager manager, ProfilerFiller profiler) {
        current = loaded;
        LOGGER.info("Rarity: {}", loaded.summary());
    }
}
