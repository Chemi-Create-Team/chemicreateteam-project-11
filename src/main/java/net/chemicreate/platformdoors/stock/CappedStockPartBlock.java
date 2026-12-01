package net.chemicreate.platformdoors.stock;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BooleanProperty;

/**
 * A roof crown or eave shoulder. At a car end the end wall sticks 2px past the block edge, so when no stock part lies
 * beside it along the car, the roof is drawn 2px longer on that side ({@code end_a}: local min end, {@code end_b}: max end).
 */
public final class CappedStockPartBlock extends StockPartBlock {
    public static final BooleanProperty END_A = BooleanProperty.create("end_a");
    public static final BooleanProperty END_B = BooleanProperty.create("end_b");
    private final boolean eave;

    CappedStockPartBlock(Properties properties, StockParts.Profile profile, boolean eave) {
        super(properties, profile);
        this.eave = eave;
        registerDefaultState(defaultBlockState().setValue(END_A, true).setValue(END_B, true));
    }

    @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        super.createBlockStateDefinition(builder);
        builder.add(END_A, END_B);
    }

    /** Roofs run along the facing axis (local z), eaves along local x, which is clockwise of the facing. */
    private Direction end(BlockState state, boolean a) {
        Direction facing = state.getValue(FACING);
        return eave ? (a ? facing.getCounterClockWise() : facing.getClockWise()) : (a ? facing : facing.getOpposite());
    }

    private BlockState capped(BlockState state, LevelReader level, BlockPos pos) {
        return state.setValue(END_A, !(level.getBlockState(pos.relative(end(state, true))).getBlock() instanceof StockPartBlock))
            .setValue(END_B, !(level.getBlockState(pos.relative(end(state, false))).getBlock() instanceof StockPartBlock));
    }

    @Override public BlockState getStateForPlacement(BlockPlaceContext context) {
        return capped(super.getStateForPlacement(context), context.getLevel(), context.getClickedPos());
    }

    @Override protected BlockState updateShape(BlockState state, Direction direction, BlockState neighbor,
                                               LevelAccessor level, BlockPos pos, BlockPos neighborPos) {
        return direction == end(state, true) || direction == end(state, false) ? capped(state, level, pos) : state;
    }
}
