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
 * Gradient behind the items of the hotbar (the 9 slots and the offhand), IDENTICAL to the one of the inventory slots ({@link SlotColors}: same
 * colors, same gradient, user's request: "deixe o degradê e as cores igual a do inventário").
 *
 * <p>To look like the inventory the gradient must be OVER the hotbar texture and BEHIND the item. Inside the hotbar layer Minecraft draws the
 * sprite at z -90 and then the items (about z +150), with depth testing on (Gui.render). So this is drawn AFTER the layer
 * ({@link RenderGuiLayerEvent.Post}) at z -50: nearer than the sprite (it shows over it), farther than the items (the depth test hides it
 * where an item pixel is). HYPOTHESIS until seen in the game: if the depth buffer is not used that way the color would tint the item, and the
 * answer is to draw the item again over it. (First version, drawn BEFORE the layer at z -100, was behind the sprite and looked too weak.)
 * Geometry copied from {@code Gui.renderItemHotbar} (Minecraft 1.21.1): slot i at x = width/2 - 88 + 20*i, y = height - 19;
 * offhand at width/2 - 117 (left arm) or width/2 + 101 (right arm).
 */
final class HotbarColors {
    private static final float Z = -50.0F;

    private HotbarColors() {}

    private static boolean failed;

    static void onLayerPost(RenderGuiLayerEvent.Post event) {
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

    private static void drawHotbar(RenderGuiLayerEvent.Post event) {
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
            SlotColors.gradient(graphics, x, y, rarity, SlotColors.TOP_OFFSET, 0, SlotColors.MAX_ALPHA);
        }
    }
}
