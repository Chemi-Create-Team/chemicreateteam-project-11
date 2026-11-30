package net.chemicreate.platformdoors.door;

import com.simibubi.create.content.decoration.slidingDoor.SlidingDoorBlock;
import com.simibubi.create.content.decoration.slidingDoor.SlidingDoorBlockEntity;
import net.chemicreate.platformdoors.PlatformDoors;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.DoorHingeSide;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * A hinged coach door. Everything except the leaf's pose is Create's train door: station auto-open, sounds
 * (iron door open/close), double-door pairing, contraption behaviours. Only the shape and the renderer differ.
 */
public class SwingDoorBlock extends SlidingDoorBlock {
    private static final VoxelShape SOUTH = Block.box(0, 0, 0, 16, 16, 3), NORTH = Block.box(0, 0, 13, 16, 16, 16),
        EAST = Block.box(0, 0, 0, 3, 16, 16), WEST = Block.box(13, 0, 0, 16, 16, 16);

    public SwingDoorBlock(Properties properties) {
        super(properties, TRAIN_SET_TYPE.get(), false);
    }

    /** The vanilla door footprint: the leaf is against the edge opposite the facing, or along the hinge side when open. */
    @Override public VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        Direction facing = state.getValue(FACING);
        boolean right = state.getValue(HINGE) == DoorHingeSide.RIGHT;
        return switch (facing) {
            case SOUTH -> !state.getValue(OPEN) ? SOUTH : right ? EAST : WEST;
            case WEST -> !state.getValue(OPEN) ? WEST : right ? SOUTH : NORTH;
            case NORTH -> !state.getValue(OPEN) ? NORTH : right ? WEST : EAST;
            default -> !state.getValue(OPEN) ? EAST : right ? NORTH : SOUTH;
        };
    }

    @Override public Class<SlidingDoorBlockEntity> getBlockEntityClass() { return SlidingDoorBlockEntity.class; }

    @Override public BlockEntityType<? extends SlidingDoorBlockEntity> getBlockEntityType() {
        return PlatformDoors.SWING_DOOR_ENTITY.get();
    }
}
