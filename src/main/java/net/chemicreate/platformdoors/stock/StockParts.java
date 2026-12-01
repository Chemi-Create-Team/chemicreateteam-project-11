package net.chemicreate.platformdoors.stock;

import com.google.gson.JsonArray;
import com.google.gson.JsonParser;
import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import java.io.IOException;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import net.chemicreate.platformdoors.PlatformDoors;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.phys.shapes.BooleanOp;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredRegister;

public final class StockParts {
    private StockParts() {}

    record Profile(String id, VoxelShape[] shapes) {
        VoxelShape shape(Direction direction) { return shapes[direction.get2DDataValue()]; }
    }

    private static final Map<String, Profile> PROFILES = loadProfiles();
    static final MapCodec<StockPartBlock> CODEC = RecordCodecBuilder.mapCodec(builder -> builder.group(
        BlockBehaviour.Properties.CODEC.fieldOf("properties").forGetter(BlockBehaviour::properties),
        Codec.STRING.fieldOf("part").forGetter(StockPartBlock::partId)
    ).apply(builder, (props, id) -> create(props, Objects.requireNonNull(PROFILES.get(id), id))));

    /** Roof crowns run along local z, eave shoulders along local x; both grow 2px at a car end with no stock neighbour. */
    private static final Set<String> ROOFS = Set.of("yw22c_roof", "yw22c_vented_roof", "df4_roof", "df4_headlamp", "df4_radiator_roof");
    private static final Set<String> EAVES = Set.of("yw22c_eave", "df4_roof_edge");

    /** Parts with a plain-wall header state, and that wall's box (north-facing, in model px). */
    private static final Map<String, double[]> HEADERS = Map.of(
        "df4_nose", new double[] {0, 0, -2, 16, 16, 2}, "yw22c_end", new double[] {0, 0, -2, 16, 16, 1.5});

    private static StockPartBlock create(BlockBehaviour.Properties properties, Profile profile) {
        if (profile.id().equals("yw22c_lower_side_plate")) return new LowerPlateStockPartBlock(properties, profile);
        boolean eave = EAVES.contains(profile.id());
        if (HEADERS.containsKey(profile.id())) return new HeaderStockPartBlock(properties, profile, HEADERS.get(profile.id()));
        if (profile.id().equals("df4_side") || profile.id().equals("yw22c_side")) return new SkirtedStockPartBlock(properties, profile);
        return eave || ROOFS.contains(profile.id()) ? new CappedStockPartBlock(properties, profile, eave)
            : new StockPartBlock(properties, profile);
    }

    private static Map<String, Profile> loadProfiles() {
        var parts = new LinkedHashMap<String, Profile>();
        try (var reader = new InputStreamReader(Objects.requireNonNull(StockParts.class
                .getResourceAsStream("/platform_doors/stock_shapes.json")), StandardCharsets.UTF_8)) {
            JsonParser.parseReader(reader).getAsJsonObject().entrySet().forEach(entry -> {
                var shapes = new VoxelShape[4];
                var boxes = entry.getValue().getAsJsonArray();
                for (var dir : Direction.Plane.HORIZONTAL) {
                    VoxelShape shape = Shapes.empty();
                    for (var box : boxes)
                        shape = Shapes.joinUnoptimized(shape, rotatedBox(box.getAsJsonArray(), dir), BooleanOp.OR);
                    shapes[dir.get2DDataValue()] = shape.optimize();
                }
                parts.put(entry.getKey(), new Profile(entry.getKey(), shapes));
            });
        } catch (IOException e) {
            throw new IllegalStateException("Reading rolling stock collision shapes", e);
        }
        return Collections.unmodifiableMap(parts);
    }

    private static VoxelShape rotatedBox(JsonArray a, Direction direction) {
        return rotatedBox(java.util.stream.IntStream.range(0, 6).mapToDouble(i -> a.get(i).getAsDouble()).toArray(), direction);
    }

    static VoxelShape rotatedBox(double[] a, Direction direction) {
        double x = a[0], y = a[1], z = a[2], X = a[3], Y = a[4], Z = a[5];
        return switch (direction) {
            case EAST -> Block.box(16-Z,y,x, 16-z,Y,X);
            case SOUTH -> Block.box(16-X,y,16-Z, 16-x,Y,16-z);
            case WEST -> Block.box(z,y,16-X, Z,Y,16-x);
            default -> Block.box(x,y,z, X,Y,Z);
        };
    }

    public static void register(DeferredRegister.Blocks blocks, DeferredRegister.Items items, IEventBus bus,
                                net.neoforged.neoforge.registries.DeferredItem<?>... extra) {
        Map<String, DeferredBlock<StockPartBlock>> units = new LinkedHashMap<>();
        for (var profile : PROFILES.values()) {
            var unit = blocks.register(profile.id(), () -> create(BlockBehaviour.Properties.of()
                .mapColor(MapColor.COLOR_GREEN).strength(2.5F, 5F).sound(SoundType.METAL).noOcclusion(), profile));
            items.registerSimpleBlockItem(unit);
            units.put(profile.id(), unit);
        }
        DeferredRegister<CreativeModeTab> tabs = DeferredRegister.create(Registries.CREATIVE_MODE_TAB, PlatformDoors.MOD_ID);
        tabs.register("rolling_stock", () -> CreativeModeTab.builder()
            .title(Component.translatable("itemGroup.platform_doors.rolling_stock"))
            .icon(() -> new ItemStack(units.get("df4_nose").get()))
            .displayItems((parameters, output) -> {
                units.values().forEach(unit -> output.accept(unit.get()));
                for (var item : extra) output.accept(item.get());
            }).build());
        tabs.register(bus);
    }
}
