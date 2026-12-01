package net.chemicreate.platformdoors.stock;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BooleanProperty;

/**
 * A plain side panel. At floor level (nothing of the car below it, and the floor block behind it) it is drawn as the dark
 * underframe band that hangs to the bogey top instead of green body skin ({@code skirt}). Set by the template; placement
 * and neighbour changes at the panel's own height keep it in step.
 */
public final class SkirtedStockPartBlock extends StockPartBlock {
    public static final BooleanProperty SKIRT = BooleanProperty.create("skirt");

    SkirtedStockPartBlock(Properties properties, StockParts.Profile profile) {
        super(properties, profile);
        registerDefaultState(defaultBlockState().setValue(SKIRT, false));
    }

    @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        super.createBlockStateDefinition(builder);
        builder.add(SKIRT);
    }

    private static boolean skirt(BlockState state, BlockGetter level, BlockPos pos) {
        // The floor lies on the inside, opposite to the outward (facing) side.
        return !(level.getBlockState(pos.below()).getBlock() instanceof StockPartBlock)
            && level.getBlockState(pos.relative(state.getValue(FACING).getOpposite())).isSolidRender(level, pos);
    }

    @Override public BlockState getStateForPlacement(BlockPlaceContext context) {
        var state = super.getStateForPlacement(context);
        return state.setValue(SKIRT, skirt(state, context.getLevel(), context.getClickedPos()));
    }

    @Override protected BlockState updateShape(BlockState state, Direction direction, BlockState neighbor,
                                               LevelAccessor level, BlockPos pos, BlockPos neighborPos) {
        return direction == Direction.DOWN || direction == state.getValue(FACING).getOpposite()
            ? state.setValue(SKIRT, skirt(state, level, pos)) : state;
    }
}
