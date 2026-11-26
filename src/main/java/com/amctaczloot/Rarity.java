package com.amctaczloot;

import net.minecraft.network.chat.Component;

/**
 * One rarity level (for example "common" or "epic") with its color.
 *
 * <p>The list of levels and their colors comes from {@code assets/amctaczloot/rarity.json}, which the generator
 * ({@code tools/gen_loot.py}) writes from the same data as the loot.
 *
 * @param id    stable id of the level ("common", "very_rare", ...); the name the player reads comes from the language files
 * @param color color as opaque ARGB (alpha 0xFF)
 */
public record Rarity(String id, int color) {

    /** The level name in the language of the game ("Common" in English, "Comum" in pt_br). */
    public Component displayName() {
        return Component.translatable("rarity." + AmcTaczLootClient.MOD_ID + ".level." + id);
    }

    /** The color with another alpha (0-255), for the gradient. */
    public int colorWithAlpha(int alpha) {
        return (alpha << 24) | (color & 0xFFFFFF);
    }

    /** The color with a different brightness (1.0 = same, 0.6 = darker); alpha stays opaque. */
    public int colorScaled(float factor) {
        int r = Math.min(255, Math.round(((color >> 16) & 0xFF) * factor));
        int g = Math.min(255, Math.round(((color >> 8) & 0xFF) * factor));
        int b = Math.min(255, Math.round((color & 0xFF) * factor));
        return 0xFF000000 | (r << 16) | (g << 8) | b;
    }
}
