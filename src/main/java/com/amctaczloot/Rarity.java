package com.amctaczloot;

/**
 * One rarity level (for example "Comum" or "Épico") with its color.
 *
 * <p>The list of levels and their colors comes from {@code assets/amctaczloot/rarity.json}, which the generator
 * ({@code tools/gen_loot.py}) writes from the same data as the loot.
 *
 * @param name  level name, as in the data (Portuguese)
 * @param color color as opaque ARGB (alpha 0xFF)
 */
public record Rarity(String name, int color) {

    /** The color with a different brightness (1.0 = same, 0.6 = darker); alpha stays opaque. */
    public int colorScaled(float factor) {
        int r = Math.min(255, Math.round(((color >> 16) & 0xFF) * factor));
        int g = Math.min(255, Math.round(((color >> 8) & 0xFF) * factor));
        int b = Math.min(255, Math.round((color & 0xFF) * factor));
        return 0xFF000000 | (r << 16) | (g << 8) | b;
    }
}
