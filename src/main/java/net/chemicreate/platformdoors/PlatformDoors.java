package net.chemicreate.platformdoors;

import java.util.List;
import net.chemicreate.platformdoors.block.PlatformDoorBlock;
import net.chemicreate.platformdoors.block.PlatformDoorBlock.Kind;
import net.chemicreate.platformdoors.block.PlatformDoorBlockEntity;
import com.simibubi.create.api.behaviour.interaction.MovingInteractionBehaviour;
import com.simibubi.create.api.behaviour.movement.MovementBehaviour;
import com.simibubi.create.content.contraptions.behaviour.DoorMovingInteraction;
import com.simibubi.create.content.decoration.slidingDoor.SlidingDoorMovementBehaviour;
import net.chemicreate.platformdoors.door.EndDoorBlock;
import net.chemicreate.platformdoors.door.SwingDoorBlock;
import net.chemicreate.platformdoors.door.SwingDoorBlockEntity;
import com.simibubi.create.content.contraptions.actors.seat.SeatInteractionBehaviour;
import com.simibubi.create.content.contraptions.actors.seat.SeatMovementBehaviour;
import net.chemicreate.platformdoors.stock.HardSeatBlock;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.DoubleHighBlockItem;
import net.minecraft.world.item.Item;
import net.neoforged.neoforge.registries.DeferredItem;
import net.chemicreate.platformdoors.stock.StockParts;
import net.chemicreate.platformdoors.stock.Df4Bogeys;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.Registries;
import net.minecraft.world.item.CreativeModeTabs;
import net.minecraft.world.level.block.SoundType;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.material.MapColor;
import net.minecraft.world.level.material.PushReaction;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.fml.event.lifecycle.FMLCommonSetupEvent;
import net.neoforged.neoforge.event.BuildCreativeModeTabContentsEvent;
import net.neoforged.neoforge.registries.DeferredBlock;
import net.neoforged.neoforge.registries.DeferredHolder;
import net.neoforged.neoforge.registries.DeferredRegister;

@Mod(PlatformDoors.MOD_ID)
public final class PlatformDoors {
    public static final String MOD_ID = "platform_doors";
    private static final DeferredRegister.Blocks BLOCKS = DeferredRegister.createBlocks(MOD_ID);
    private static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(MOD_ID);
    private static final DeferredRegister<BlockEntityType<?>> ENTITIES = DeferredRegister.create(Registries.BLOCK_ENTITY_TYPE, MOD_ID);

    public static final DeferredBlock<PlatformDoorBlock> HALF_POCKET = unit("half_pocket", Kind.POCKET, false);
    public static final DeferredBlock<PlatformDoorBlock> HALF_DOOR = unit("half_door", Kind.LEAF, false);
    public static final DeferredBlock<PlatformDoorBlock> HALF_FENCE = unit("half_fence", Kind.FENCE, false);
    public static final DeferredBlock<PlatformDoorBlock> FULL_POCKET = unit("full_pocket", Kind.POCKET, true);
    public static final DeferredBlock<PlatformDoorBlock> FULL_DOOR = unit("full_door", Kind.LEAF, true);
    public static final DeferredBlock<PlatformDoorBlock> FULL_FENCE = unit("full_fence", Kind.FENCE, true);
    public static final List<DeferredBlock<PlatformDoorBlock>> UNITS = List.of(
        HALF_POCKET, HALF_DOOR, HALF_FENCE, FULL_POCKET, FULL_DOOR, FULL_FENCE);
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<PlatformDoorBlockEntity>> UNIT_ENTITY =
        ENTITIES.register("platform_door", () -> BlockEntityType.Builder.of(PlatformDoors::newUnit,
            UNITS.stream().map(DeferredBlock::get).toArray(PlatformDoorBlock[]::new)).build(null));

    public static final DeferredBlock<SwingDoorBlock> SWING_DOOR = BLOCKS.register("swing_door", () -> new SwingDoorBlock(
        BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_GREEN).strength(3f, 6f).sound(SoundType.NETHERITE_BLOCK)
            .noOcclusion().pushReaction(PushReaction.DESTROY)));
    public static final DeferredItem<Item> SWING_DOOR_ITEM = ITEMS.register("swing_door",
        () -> new DoubleHighBlockItem(SWING_DOOR.get(), new Item.Properties()));
    /** The locomotive's cab door: the same swing door, painted to match the DF4B body. */
    public static final DeferredBlock<SwingDoorBlock> DF4_DOOR = BLOCKS.register("df4_door", () -> new SwingDoorBlock(
        BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_GREEN).strength(3f, 6f).sound(SoundType.NETHERITE_BLOCK)
            .noOcclusion().pushReaction(PushReaction.DESTROY)));
    public static final DeferredItem<Item> DF4_DOOR_ITEM = ITEMS.register("df4_door",
        () -> new DoubleHighBlockItem(DF4_DOOR.get(), new Item.Properties()));
    /** The 22-series coach's L-shaped end door (end wall + side door); shares the swing door's block entity type. */
    public static final DeferredBlock<EndDoorBlock> END_DOOR = BLOCKS.register("yw22c_end_door", () -> new EndDoorBlock(
        BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_GREEN).strength(3f, 6f).sound(SoundType.NETHERITE_BLOCK)
            .noOcclusion().pushReaction(PushReaction.DESTROY)));
    public static final DeferredItem<Item> END_DOOR_ITEM = ITEMS.register("yw22c_end_door",
        () -> new DoubleHighBlockItem(END_DOOR.get(), new Item.Properties()));
    public static final DeferredHolder<BlockEntityType<?>, BlockEntityType<SwingDoorBlockEntity>> SWING_DOOR_ENTITY =
        ENTITIES.register("swing_door", () -> BlockEntityType.Builder.of((pos, state) -> new SwingDoorBlockEntity(PlatformDoors.SWING_DOOR_ENTITY.get(), pos, state), SWING_DOOR.get(), DF4_DOOR.get(), END_DOOR.get()).build(null));

    public static final DeferredBlock<HardSeatBlock> HARD_SEAT = BLOCKS.register("hard_seat", () -> new HardSeatBlock(
        BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_BLUE).strength(1.5f, 4.5f).sound(SoundType.WOOL)
            .noOcclusion().pushReaction(PushReaction.DESTROY)));
    public static final DeferredItem<BlockItem> HARD_SEAT_ITEM = ITEMS.registerSimpleBlockItem(HARD_SEAT);

    public PlatformDoors(IEventBus bus) {
        StockParts.register(BLOCKS, ITEMS, bus, SWING_DOOR_ITEM, DF4_DOOR_ITEM, END_DOOR_ITEM, HARD_SEAT_ITEM);
        bus.addListener(FMLCommonSetupEvent.class, e -> e.enqueueWork(() -> {
            Df4Bogeys.register();
            // Same station auto-open, contraption animation tick and right-click handling as Create's train door.
            for (var door : List.of(SWING_DOOR, DF4_DOOR, END_DOOR)) {
                MovementBehaviour.REGISTRY.register(door.get(), new SlidingDoorMovementBehaviour());
                MovingInteractionBehaviour.REGISTRY.register(door.get(), new DoorMovingInteraction());
            }
            // Same as Create's own seats: the rider is seated when the contraption starts and follows it.
            MovementBehaviour.REGISTRY.register(HARD_SEAT.get(), new SeatMovementBehaviour());
            MovingInteractionBehaviour.REGISTRY.register(HARD_SEAT.get(), new SeatInteractionBehaviour());
        }));
        BLOCKS.register(bus);
        ITEMS.register(bus);
        ENTITIES.register(bus);
        bus.addListener(BuildCreativeModeTabContentsEvent.class, event -> {
            if (event.getTabKey() == CreativeModeTabs.REDSTONE_BLOCKS) {
                for (var unit : UNITS) event.accept(unit.get());
            }
        });
    }

    private static DeferredBlock<PlatformDoorBlock> unit(String id, Kind kind, boolean fullHeight) {
        var block = BLOCKS.register(id, () -> new PlatformDoorBlock(BlockBehaviour.Properties.of()
            .mapColor(MapColor.METAL).strength(3f, 6f).sound(SoundType.METAL).noOcclusion().dynamicShape().pushReaction(PushReaction.BLOCK), kind, fullHeight));
        ITEMS.registerSimpleBlockItem(block);
        return block;
    }

    private static PlatformDoorBlockEntity newUnit(BlockPos pos, BlockState state) {
        return new PlatformDoorBlockEntity(UNIT_ENTITY.get(), pos, state);
    }
}
