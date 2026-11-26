package com.amctaczloot;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.events.GuiEventListener;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.world.entity.player.Inventory;
import net.minecraft.world.inventory.Slot;
import net.minecraft.world.item.ItemStack;
import net.neoforged.neoforge.client.event.ContainerScreenEvent;
import net.neoforged.neoforge.client.gui.widget.ScrollPanel;

/**
 * Colors the slots of every container screen (inventory, chests, creative, crafting, ...) by the rarity of the item in them.
 *
 * <p>Style (user's choice): gradient. The color is strongest at the bottom of the slot and fades to nothing near the top
 * (the same as the mockup: {@code linear-gradient(to top, color 0%, transparent 78%)}, opacity 0.95). Every level is colored,
 * "Comum" included. Not configurable.
 *
 * <p>It is drawn in {@link ContainerScreenEvent.Render.Background}: Minecraft posts it after the screen texture and BEFORE the
 * items, so the color sits behind the item. Coordinates there are absolute (screen), not relative to the container.
 */
final class SlotColors {
    private static final int SLOT = 16;
    /** Where the gradient starts, from the top of the slot (22% of 16, the mockup's "transparent at 78%"). */
    private static final int TOP_OFFSET = 3;
    /** 0.95 of 255. */
    private static final int MAX_ALPHA = 0xF2;

    private SlotColors() {}

    /**
     * Draws the gradient of one 16x16 item area at (x, y) in the current pose: {@code minAlpha} at {@code topOffset} px from the top (0 = fades to
     * nothing), {@code maxAlpha} at the bottom.
     */
    static void gradient(GuiGraphics graphics, int x, int y, Rarity rarity, int topOffset, int minAlpha, int maxAlpha) {
        graphics.fillGradient(x, y + topOffset, x + SLOT, y + SLOT, rarity.colorWithAlpha(minAlpha), rarity.colorWithAlpha(maxAlpha));
    }

    private static boolean failed;

    static void onContainerBackground(ContainerScreenEvent.Render.Background event) {
        if (failed) {
            return;
        }
        try {
            drawSlots(event);
        } catch (RuntimeException ex) {
            // purely cosmetic: never take the game down; log once and stop trying until the game restarts
            failed = true;
            org.slf4j.LoggerFactory.getLogger(AmcTaczLootClient.MOD_ID).error("Slot rarity colors disabled after an error", ex);
        }
    }

    private static void drawSlots(ContainerScreenEvent.Render.Background event) {
        AbstractContainerScreen<?> screen = event.getContainerScreen();
        boolean scrollPanelScreen = hasScrollPanel(screen);
        GuiGraphics graphics = event.getGuiGraphics();
        for (Slot slot : screen.getMenu().slots) {
            if (!slot.isActive()) {
                continue;
            }
            // Sophisticated Backpacks draws its storage slots inside a scroll panel, AFTER this event, and paints the slot
            // background over them: a color drawn here would be hidden there (and the rows scrolled out of view would leak
            // outside the panel). So on such a screen only the player's own slots are colored.
            if (scrollPanelScreen && !(slot.container instanceof Inventory)) {
                continue;
            }
            ItemStack stack = slot.getItem();
            Rarity rarity = stack.isEmpty() ? null : RarityData.of(stack);
            if (rarity == null) {
                continue;
            }
            int x = screen.getGuiLeft() + slot.x;
            int y = screen.getGuiTop() + slot.y;
            gradient(graphics, x, y, rarity, TOP_OFFSET, 0, MAX_ALPHA);
        }
    }

    private static boolean hasScrollPanel(AbstractContainerScreen<?> screen) {
        for (GuiEventListener child : screen.children()) {
            if (child instanceof ScrollPanel) {
                return true;
            }
        }
        return false;
    }
}
