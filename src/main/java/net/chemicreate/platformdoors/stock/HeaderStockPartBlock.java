package net.chemicreate.platformdoors.stock;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * An end/nose part that turns into a plain, full-width wall ({@code header}) when it sits on a door or a DF4B windscreen:
 * the wall above a gangway door or a cab window. Replaces the former separate header panel blocks.
 */
public final class HeaderStockPartBlock extends StockPartBlock {
    public static final BooleanProperty HEADER = BooleanProperty.create("header");
    private final VoxelShape[] wall = new VoxelShape[4];

    HeaderStockPartBlock(Properties properties, StockParts.Profile profile, double[] box) {
        super(properties, profile);
        registerDefaultState(defaultBlockState().setValue(HEADER, false));
        for (var dir : Direction.Plane.HORIZONTAL) wall[dir.get2DDataValue()] = StockParts.rotatedBox(box, dir);
    }

    @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        super.createBlockStateDefinition(builder);
        builder.add(HEADER);
    }

    private static boolean header(BlockGetter level, BlockPos pos) {
        var below = level.getBlockState(pos.below()).getBlock();
        return below instanceof DoorBlock || below instanceof StockPartBlock part && part.partId().startsWith("df4_windscreen");
    }

    @Override public BlockState getStateForPlacement(BlockPlaceContext context) {
        return super.getStateForPlacement(context).setValue(HEADER, header(context.getLevel(), context.getClickedPos()));
    }

    @Override protected BlockState updateShape(BlockState state, Direction direction, BlockState neighbor,
                                               LevelAccessor level, BlockPos pos, BlockPos neighborPos) {
        return direction == Direction.DOWN ? state.setValue(HEADER, header(level, pos)) : state;
    }

    @Override protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return state.getValue(HEADER) ? wall[state.getValue(FACING).get2DDataValue()] : super.getShape(state, level, pos, context);
    }
}
