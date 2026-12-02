package net.chemicreate.platformdoors.stock;

import com.simibubi.create.content.contraptions.actors.seat.SeatBlock;
import java.util.EnumMap;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.ItemInteractionResult;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.DyeColor;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.DirectionProperty;
import net.minecraft.world.level.block.state.properties.DoorHingeSide;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * The YZ22 hard seat: a Create seat (sitting, contraptions and trains all work through {@link SeatBlock}) with a
 * fixed blue fabric that dyes cannot change. FACING is the direction the passenger faces; AISLE is the passenger's
 * side that the 3 px overhang points to, so the same block serves the left and the right side of a car.
 * Geometry in px: the wall's inner face is {@link #WALL_FACE} inside the outer column, the seat reaches
 * {@link #AISLE_EDGE} from the wall side, i.e. {@link #AISLE_EDGE} - 16 = 3 px into the middle column,
 * which leaves a 10 px aisle between two seats (x 19..29 of 48).
 * In the 22-series coaches the floor top is 4 px below the seat's cell (row 1), so the model's legs reach down to y = -4 px; the shape and
 * the Create seat entity stay at the cell base.
 */
public class HardSeatBlock extends SeatBlock {
    public static final double WALL_FACE = 1.5, AISLE_EDGE = 19, AISLE_WIDTH = 48 - 2 * AISLE_EDGE;
    public static final DirectionProperty FACING = net.minecraft.world.level.block.HorizontalDirectionalBlock.FACING;
    public static final EnumProperty<DoorHingeSide> AISLE = EnumProperty.create("aisle", DoorHingeSide.class);

    // ponytail: the 3 px overhang past the block edge has no hit box or collision (shapes stay inside 0..16).
    // Facing north, aisle on the right (east): backrest to 24 px like a fence, bench up to 8 px.
    private static final Map<Direction, VoxelShape[]> SHAPES = new EnumMap<>(Direction.class);

    static {
        for (Direction facing : Direction.Plane.HORIZONTAL) {
            SHAPES.put(facing, new VoxelShape[2]);
            for (var side : DoorHingeSide.values()) {
                double x0 = side == DoorHingeSide.RIGHT ? WALL_FACE : 0, x1 = side == DoorHingeSide.RIGHT ? 16 : 16 - WALL_FACE;
                VoxelShape shape = Shapes.or(Block.box(x0, 0, 14, x1, 24, 16), Block.box(x0, 0, 6, x1, 8, 16));
                for (var d = Direction.NORTH; d != facing; d = d.getClockWise()) shape = turn(shape);
                SHAPES.get(facing)[side.ordinal()] = shape;
            }
        }
    }

    /** Rotate a shape 90 degrees clockwise seen from above, around the block centre. */
    private static VoxelShape turn(VoxelShape shape) {
        VoxelShape[] out = {Shapes.empty()};
        shape.forAllBoxes((x0, y0, z0, x1, y1, z1) ->
            out[0] = Shapes.or(out[0], Shapes.box(1 - z1, y0, x0, 1 - z0, y1, x1)));
        return out[0];
    }

    public HardSeatBlock(Properties properties) {
        super(properties, DyeColor.BLUE);
        registerDefaultState(defaultBlockState().setValue(FACING, Direction.NORTH).setValue(AISLE, DoorHingeSide.RIGHT));
    }

    @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        super.createBlockStateDefinition(builder);
        builder.add(FACING, AISLE);
    }

    /** Faces the player's way. The aisle goes to the half of the block that was clicked; a click on a side face puts it on the open side. */
    @Override public BlockState getStateForPlacement(BlockPlaceContext context) {
        BlockState state = super.getStateForPlacement(context);
        if (state == null) return null;
        Direction facing = context.getHorizontalDirection(), right = facing.getClockWise(), clicked = context.getClickedFace();
        boolean aisleRight;
        if (clicked.getAxis() == right.getAxis()) aisleRight = clicked == right;
        else {
            BlockPos pos = context.getClickedPos();
            double along = right.getAxis() == Direction.Axis.X ? context.getClickLocation().x - pos.getX() : context.getClickLocation().z - pos.getZ();
            aisleRight = (right.getAxisDirection() == Direction.AxisDirection.POSITIVE ? along : 1 - along) > .5;
        }
        return state.setValue(FACING, facing).setValue(AISLE, aisleRight ? DoorHingeSide.RIGHT : DoorHingeSide.LEFT);
    }

    @Override public VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return SHAPES.get(state.getValue(FACING))[state.getValue(AISLE).ordinal()];
    }

    @Override public VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return getShape(state, level, pos, context);
    }

    /** Create's seat turns into another colour when dyed. This one stays blue: sit with the dye ignored. */
    @Override protected ItemInteractionResult useItemOn(ItemStack stack, BlockState state, Level level, BlockPos pos,
                                                       Player player, InteractionHand hand, BlockHitResult hit) {
        return super.useItemOn(ItemStack.EMPTY, state, level, pos, player, hand, hit);
    }

    @Override protected BlockState rotate(BlockState state, Rotation rotation) {
        return state.setValue(FACING, rotation.rotate(state.getValue(FACING)));
    }

    @Override protected BlockState mirror(BlockState state, Mirror mirror) {
        if (mirror == Mirror.NONE) return state;   // structure placement calls mirror() with NONE too
        BlockState flipped = state.setValue(AISLE, state.getValue(AISLE) == DoorHingeSide.RIGHT ? DoorHingeSide.LEFT : DoorHingeSide.RIGHT);
        return flipped.setValue(FACING, mirror.mirror(state.getValue(FACING)));
    }
}
