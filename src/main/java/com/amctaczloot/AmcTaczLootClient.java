package com.amctaczloot;

import net.minecraft.network.chat.Component;
import net.minecraft.network.chat.MutableComponent;
import net.minecraft.network.chat.Style;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.client.event.RegisterClientReloadListenersEvent;
import net.neoforged.neoforge.client.event.RenderTooltipEvent;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.entity.player.ItemTooltipEvent;

/**
 * Entry point of the mod. It exists ONLY on the client ({@code dist = Dist.CLIENT}): on a dedicated server the class is
 * never loaded, so the server keeps working exactly as the data-only mod did. Everything here is visual (rarity
 * in the tooltip and, in later stages, colors in the slots); it changes no item and no loot.
 */
@Mod(value = AmcTaczLootClient.MOD_ID, dist = Dist.CLIENT)
public final class AmcTaczLootClient {
    public static final String MOD_ID = "amctaczloot";

    public AmcTaczLootClient(IEventBus modBus) {
        modBus.addListener(RegisterClientReloadListenersEvent.class, e -> e.registerReloadListener(new RarityData()));
        NeoForge.EVENT_BUS.addListener(AmcTaczLootClient::onItemTooltip);
        NeoForge.EVENT_BUS.addListener(AmcTaczLootClient::onTooltipColor);
        NeoForge.EVENT_BUS.addListener(SlotColors::onContainerBackground);
        NeoForge.EVENT_BUS.addListener(HotbarColors::onLayerPost);
    }

    /** Adds the line "Raridade: X" (X in the color of the level) right below the item name. */
    private static void onItemTooltip(ItemTooltipEvent event) {
        Rarity r = RarityData.of(event.getItemStack());
        if (r != null && !event.getToolTip().isEmpty()) {
            MutableComponent level = Component.translatable(r.translationKey()).setStyle(Style.EMPTY.withColor(r.color() & 0xFFFFFF));
            event.getToolTip().add(1, Component.translatable("tooltip.amctaczloot.rarity", level));
        }
    }

    /** Tooltip border in the color of the level (gradient from the full color to a darker one). */
    private static void onTooltipColor(RenderTooltipEvent.Color event) {
        Rarity r = RarityData.of(event.getItemStack());
        if (r != null) {
            event.setBorderStart(r.color());
            event.setBorderEnd(r.colorScaled(0.6f));
        }
    }
}
