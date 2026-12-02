package net.chemicreate.platformdoors.stock;

import com.simibubi.create.AllBlocks;
import com.simibubi.create.AllBlockEntityTypes;
import com.simibubi.create.AllBogeyStyles;
import com.simibubi.create.api.schematic.nbt.SafeNbtWriterRegistry;
import com.simibubi.create.content.trains.bogey.BogeySizes;
import com.simibubi.create.content.trains.bogey.BogeyStyle;
import com.simibubi.create.content.trains.bogey.StandardBogeyBlockEntity;
import net.chemicreate.platformdoors.PlatformDoors;
import net.chemicreate.platformdoors.client.Df4BogeyRenderer;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;

public final class Df4Bogeys {
    public static final BogeyStyle STYLE = new BogeyStyle.Builder(
        ResourceLocation.fromNamespaceAndPath(PlatformDoors.MOD_ID, "df4_three_axle"),
        AllBogeyStyles.STANDARD_CYCLE_GROUP)
        .displayName(Component.translatable("platform_doors.bogey.df4_three_axle"))
        .size(BogeySizes.SMALL, AllBlocks.SMALL_BOGEY, () -> Df4BogeyRenderer::create)
        .build();
    public static final BogeyStyle COACH_STYLE = new BogeyStyle.Builder(
        ResourceLocation.fromNamespaceAndPath(PlatformDoors.MOD_ID, "yw22c_two_axle"),
        AllBogeyStyles.STANDARD_CYCLE_GROUP)
        .displayName(Component.translatable("platform_doors.bogey.yw22c_two_axle"))
        .size(BogeySizes.SMALL, AllBlocks.SMALL_BOGEY, () -> Df4BogeyRenderer::createCoach)
        .build();
    public static final BogeyStyle COACH_DRIVE_STYLE = new BogeyStyle.Builder(
        ResourceLocation.fromNamespaceAndPath(PlatformDoors.MOD_ID, "yw22c_two_axle_drive"),
        AllBogeyStyles.STANDARD_CYCLE_GROUP)
        .displayName(Component.translatable("platform_doors.bogey.yw22c_two_axle_drive"))
        .size(BogeySizes.SMALL, AllBlocks.SMALL_BOGEY, () -> Df4BogeyRenderer::createCoachDrive)
        .build();

    private Df4Bogeys() {}

    public static void register() {
        // A schematicannon prints the same bogey block for both styles. Only its validated style
        // belongs in printable NBT. Direct writers supplied by other mods take priority.
        SafeNbtWriterRegistry.REGISTRY.registerProvider(type -> type == AllBlockEntityTypes.BOGEY.get()
            ? (entity, tag, registries) -> {
                if (entity instanceof StandardBogeyBlockEntity bogey && (bogey.getStyle() == STYLE || bogey.getStyle() == COACH_STYLE
                    || bogey.getStyle() == COACH_DRIVE_STYLE)) {
                    var data = new CompoundTag();
                    data.putString("BogeyStyle", bogey.getStyle().id.toString());
                    tag.put("BogeyData", data);
                }
            } : null);
    }
}
