package com.amctaczloot;

import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameType;
import net.neoforged.neoforge.client.event.RenderGuiLayerEvent;
import net.neoforged.neoforge.client.gui.VanillaGuiLayers;

/**
 * Gradient behind the items of the hotbar (the 9 slots and the offhand).
 *
 * <p>Same style as {@link SlotColors} but stronger (user's choice, "atrás da barra, mais forte"): the hotbar texture is drawn OVER what is
 * behind it and darkens it, so the gradient starts at the very top of the slot with half strength (MIN_ALPHA, it does not fade out) and ends fully opaque.
 *
 * <p>Drawn in {@link RenderGuiLayerEvent.Pre} of the vanilla hotbar layer, i.e. BEFORE the layer. Inside the layer Minecraft draws the
 * hotbar sprite at z -90 (relative) and then the items, so this draws at z -100: behind the sprite whether or not depth testing is on.
 * Geometry copied from {@code Gui.renderItemHotbar} (Minecraft 1.21.1): slot i at x = width/2 - 88 + 20*i, y = height - 19;
 * offhand at width/2 - 117 (left arm) or width/2 + 101 (right arm).
 */
final class HotbarColors {
    private static final int TOP_OFFSET = 0;
    /** The bar texture darkens everything behind it, so the top does not fade to nothing here: it keeps half the strength (0x80). */
    private static final int MIN_ALPHA = 0x80;
    private static final int MAX_ALPHA = 0xFF;
    private static final float Z = -100.0F;

    private HotbarColors() {}

    private static boolean failed;

    static void onLayerPre(RenderGuiLayerEvent.Pre event) {
        if (failed || !VanillaGuiLayers.HOTBAR.equals(event.getName())) {
            return;
        }
        try {
            drawHotbar(event);
        } catch (RuntimeException ex) {
            // purely cosmetic: never take the game down; log once and stop trying until the game restarts
            failed = true;
            org.slf4j.LoggerFactory.getLogger(AmcTaczLootClient.MOD_ID).error("Hotbar rarity colors disabled after an error", ex);
        }
    }

    private static void drawHotbar(RenderGuiLayerEvent.Pre event) {
        Minecraft mc = Minecraft.getInstance();
        // same player as the vanilla hotbar (the spectated one in spectator camera); in spectator mode the hotbar is another one: skip
        if (!(mc.getCameraEntity() instanceof Player player) || (mc.gameMode != null && mc.gameMode.getPlayerMode() == GameType.SPECTATOR)) {
            return;
        }
        GuiGraphics graphics = event.getGuiGraphics();
        int center = graphics.guiWidth() / 2;
        int y = graphics.guiHeight() - 16 - 3;
        graphics.pose().pushPose();
        graphics.pose().translate(0.0F, 0.0F, Z);
        try {
            for (int i = 0; i < 9; i++) {
                draw(graphics, player.getInventory().items.get(i), center - 90 + i * 20 + 2, y);
            }
            ItemStack offhand = player.getOffhandItem();
            if (!offhand.isEmpty()) {
                boolean left = player.getMainArm().getOpposite() == HumanoidArm.LEFT;
                draw(graphics, offhand, left ? center - 91 - 26 : center + 91 + 10, y);
            }
        } finally {
            graphics.pose().popPose();   // the pose stack must stay balanced even if something above throws
        }
    }

    private static void draw(GuiGraphics graphics, ItemStack stack, int x, int y) {
        Rarity rarity = stack.isEmpty() ? null : RarityData.of(stack);
        if (rarity != null) {
            SlotColors.gradient(graphics, x, y, rarity, TOP_OFFSET, MIN_ALPHA, MAX_ALPHA);
        }
    }
}
