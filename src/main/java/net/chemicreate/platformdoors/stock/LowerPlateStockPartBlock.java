package net.chemicreate.platformdoors.stock;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.EnumProperty;
import net.minecraft.world.level.block.state.properties.Half;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

/** A 2px, half-height plate that sits against the clicked face (facing = that face's outward side); top/bottom half as for slabs. */
public final class LowerPlateStockPartBlock extends StockPartBlock {
    public static final EnumProperty<Half> HALF = net.minecraft.world.level.block.state.properties.BlockStateProperties.HALF;
    private final StockParts.Profile profile;

    LowerPlateStockPartBlock(Properties properties, StockParts.Profile profile) {
        super(properties, profile);
        this.profile = profile;
        registerDefaultState(defaultBlockState().setValue(HALF, Half.BOTTOM));
    }

    @Override protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        super.createBlockStateDefinition(builder);
        builder.add(HALF);
    }

    @Override public BlockState getStateForPlacement(BlockPlaceContext context) {
        Direction face = context.getClickedFace();
        Direction facing = face.getAxis().isHorizontal() ? face : context.getHorizontalDirection().getOpposite();
        boolean top = face == Direction.DOWN
            || face.getAxis().isHorizontal() && context.getClickLocation().y - context.getClickedPos().getY() > 0.5;
        return defaultBlockState().setValue(FACING, facing).setValue(HALF, top ? Half.TOP : Half.BOTTOM);
    }

    @Override protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        VoxelShape shape = profile.shape(state.getValue(FACING));
        return state.getValue(HALF) == Half.TOP ? shape.move(0, 0.5, 0) : shape;
    }
}
