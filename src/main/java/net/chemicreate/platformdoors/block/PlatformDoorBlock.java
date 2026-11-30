package net.chemicreate.platformdoors.block;

import com.simibubi.create.content.decoration.copycat.CopycatBlock;
import com.simibubi.create.content.decoration.copycat.CopycatBlockEntity;
import net.chemicreate.platformdoors.PlatformDoors;
import net.chemicreate.platformdoors.train.StationLink;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.ItemInteractionResult;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.BlockAndTintGetter;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.Mirror;
import net.minecraft.world.level.block.RenderShape;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.block.entity.BlockEntity;
import net.minecraft.world.level.block.entity.BlockEntityTicker;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.*;
import net.minecraft.world.level.pathfinder.PathComputationType;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

public class PlatformDoorBlock extends CopycatBlock {
    public enum Kind { POCKET, LEAF, FENCE }
    public static final DirectionProperty FACING = BlockStateProperties.HORIZONTAL_FACING;
    public static final EnumProperty<DoubleBlockHalf> HALF = BlockStateProperties.DOUBLE_BLOCK_HALF;
    public static final BooleanProperty OPEN = BlockStateProperties.OPEN;
    public static final BooleanProperty RIGHT = BooleanProperty.create("right");
    private final Kind kind;
    private final boolean fullHeight;

    public PlatformDoorBlock(Properties properties, Kind kind, boolean fullHeight) {
        super(properties);
        this.kind = kind;
        this.fullHeight = fullHeight;
        registerDefaultState(defaultBlockState().setValue(FACING, Direction.NORTH).setValue(HALF, DoubleBlockHalf.LOWER)
            .setValue(RIGHT, false).setValue(OPEN, false));
    }

    public Kind kind() { return kind; }
    public boolean fullHeight() { return fullHeight; }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(FACING, HALF, OPEN, RIGHT);
    }

    @Override public RenderShape getRenderShape(BlockState state) { return RenderShape.ENTITYBLOCK_ANIMATED; }
    @Override public boolean canConnectTexturesToward(BlockAndTintGetter level, BlockPos from, BlockPos to, BlockState state) {
        var side = state.getValue(FACING).getClockWise();
        return from.relative(side).equals(to) || from.relative(side.getOpposite()).equals(to);
    }
    @Override public BlockEntityType<? extends CopycatBlockEntity> getBlockEntityType() { return PlatformDoors.UNIT_ENTITY.get(); }
    @Override public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {
        return state.getValue(HALF) == DoubleBlockHalf.LOWER ? new PlatformDoorBlockEntity(getBlockEntityType(), pos, state) : null;
    }
    @Override public <T extends BlockEntity> BlockEntityTicker<T> getTicker(Level level, BlockState state, BlockEntityType<T> type) {
        // Animation and collision derive from the transition time. Only signal controllers need a ticker.
        return !level.isClientSide && kind == Kind.POCKET && type == getBlockEntityType() && state.getValue(HALF) == DoubleBlockHalf.LOWER
            ? (world, pos, s, be) -> ((PlatformDoorBlockEntity) be).tick() : null;
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext ctx) {
        var pos = ctx.getClickedPos();
        var level = ctx.getLevel();
        if (pos.getY() >= level.getMaxBuildHeight() - 1 || !level.getBlockState(pos.above()).canBeReplaced(ctx)) return null;
        var facing = ctx.getHorizontalDirection().getOpposite();
        var right = facing.getCounterClockWise();
        var hit = ctx.getClickLocation();
        boolean towardRight = (hit.x - pos.getX() - .5) * right.getStepX() + (hit.z - pos.getZ() - .5) * right.getStepZ() > 0;
        return defaultBlockState().setValue(FACING, facing).setValue(RIGHT, kind == Kind.LEAF && towardRight);
    }

    @Override
    public void setPlacedBy(Level level, BlockPos pos, BlockState state, LivingEntity placer, ItemStack stack) {
        level.setBlock(pos.above(), state.setValue(HALF, DoubleBlockHalf.UPPER), Block.UPDATE_ALL);
        super.setPlacedBy(level, pos, state, placer, stack);
    }

    @Override
    protected boolean canSurvive(BlockState state, LevelReader level, BlockPos pos) {
        var below = level.getBlockState(pos.below());
        return state.getValue(HALF) == DoubleBlockHalf.LOWER ? below.isFaceSturdy(level, pos.below(), Direction.UP)
            : below.is(this) && below.getValue(HALF) == DoubleBlockHalf.LOWER;
    }

    @Override
    protected BlockState updateShape(BlockState state, Direction side, BlockState other, LevelAccessor level, BlockPos pos, BlockPos neighbor) {
        boolean upper = state.getValue(HALF) == DoubleBlockHalf.UPPER;
        if (side == (upper ? Direction.DOWN : Direction.UP) && (!other.is(this) || other.getValue(HALF) == state.getValue(HALF)))
            return Blocks.AIR.defaultBlockState();
        if (!upper && side == Direction.DOWN && !state.canSurvive(level, pos)) return Blocks.AIR.defaultBlockState();
        if (side.getAxis().isHorizontal() && !upper && !level.isClientSide()) level.scheduleTick(pos, this, 1);
        return state;
    }

    @Override
    public BlockState playerWillDestroy(Level level, BlockPos pos, BlockState state, Player player) {
        if (!level.isClientSide && state.getValue(HALF) == DoubleBlockHalf.UPPER && player.isCreative()) {
            var lower = level.getBlockState(pos.below());
            if (lower.is(this) && lower.getValue(HALF) == DoubleBlockHalf.LOWER) {
                if (level.getBlockEntity(pos.below()) instanceof PlatformDoorBlockEntity be) be.setConsumedItem(ItemStack.EMPTY);
                level.setBlock(pos.below(), Blocks.AIR.defaultBlockState(), Block.UPDATE_ALL | Block.UPDATE_SUPPRESS_DROPS);
            }
        }
        return super.playerWillDestroy(level, pos, state, player);
    }

    static BlockPos bottom(BlockState state, BlockPos pos) {
        return state.getValue(HALF) == DoubleBlockHalf.UPPER ? pos.below() : pos;
    }

    @Override
    protected ItemInteractionResult useItemOn(ItemStack stack, BlockState state, Level level, BlockPos pos, Player player, InteractionHand hand, BlockHitResult hit) {
        var base = bottom(state, pos);
        return super.useItemOn(stack, level.getBlockState(base), level, base, player, hand, hit.withPosition(base));
    }

    private UseOnContext lowerContext(BlockState state, UseOnContext ctx) {
        if (state.getValue(HALF) == DoubleBlockHalf.LOWER) return ctx;
        var hit = new BlockHitResult(ctx.getClickLocation(), ctx.getClickedFace(), ctx.getClickedPos().below(), ctx.isInside());
        return new UseOnContext(ctx.getLevel(), ctx.getPlayer(), ctx.getHand(), ctx.getItemInHand(), hit);
    }

    @Override
    public InteractionResult onSneakWrenched(BlockState state, UseOnContext ctx) {
        var lower = lowerContext(state, ctx);
        return super.onSneakWrenched(lower.getLevel().getBlockState(lower.getClickedPos()), lower);
    }

    @Override
    public InteractionResult onWrenched(BlockState state, UseOnContext ctx) {
        var lower = lowerContext(state, ctx);
        var pos = lower.getClickedPos();
        var level = lower.getLevel();
        if (!(level.getBlockEntity(pos) instanceof PlatformDoorBlockEntity be)) return InteractionResult.PASS;
        if (be.hasCustomMaterial()) return super.onWrenched(be.getBlockState(), lower);
        if (ctx.isSecondaryUseActive() || kind == Kind.FENCE) return InteractionResult.PASS;
        if (level instanceof ServerLevel server) {
            var player = lower.getPlayer();
            String key;
            if (kind == Kind.LEAF) {
                be.manualSlide = true;
                var base = be.getBlockState().cycle(RIGHT);
                level.setBlock(pos, base, Block.UPDATE_CLIENTS);
                level.setBlock(pos.above(), base.setValue(HALF, DoubleBlockHalf.UPPER), Block.UPDATE_CLIENTS);
                be.setChanged();
                PlatformDoorRow.refresh(server, be, true);
                key = base.getValue(RIGHT) ? "slide_right" : "slide_left";
            } else if (lower.getClickedFace() == Direction.UP) {
                key = cycleStation(server, be);
            } else {
                key = PlatformDoorRow.toggleInversion(server, be) ? "inverted" : "normal";
            }
            if (player != null) player.displayClientMessage(Component.translatable("platform_doors.control." + key), true);
        }
        return InteractionResult.sidedSuccess(level.isClientSide);
    }

    private static String cycleStation(ServerLevel level, PlatformDoorBlockEntity be) {
        var mode = switch (be.mode) {
            case REDSTONE -> StationLink.Mode.ALL;
            case ALL -> StationLink.Mode.ALIGNED;
            case ALIGNED -> StationLink.Mode.REDSTONE;
        };
        var station = mode == StationLink.Mode.ALL ? StationLink.nearestStation(level, be.getBlockPos()) : be.station;
        if (mode != StationLink.Mode.REDSTONE && station == null) return "no_station";
        PlatformDoorRow.configureStation(level, be, mode, mode == StationLink.Mode.REDSTONE ? null : station);
        return switch (mode) {
            case REDSTONE -> "redstone";
            case ALL -> "all";
            case ALIGNED -> "aligned";
        };
    }

    @Override
    protected void neighborChanged(BlockState state, Level level, BlockPos pos, Block block, BlockPos from, boolean moving) {
        if (!level.isClientSide) level.scheduleTick(bottom(state, pos), this, 1);
    }
    @Override protected void tick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        refreshRow(level, bottom(state, pos));
    }
    public static void refreshRow(ServerLevel level, BlockPos pos) {
        if (level.getBlockEntity(pos) instanceof PlatformDoorBlockEntity be) PlatformDoorRow.refresh(level, be, false);
    }

    @Override
    public VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return shape(state, level, pos, false);
    }
    @Override
    public VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return shape(state, level, pos, true);
    }
    private VoxelShape shape(BlockState state, BlockGetter level, BlockPos pos, boolean collision) {
        var right = state.getValue(FACING).getCounterClockWise();
        boolean alongX = right.getAxis() == Direction.Axis.X;
        boolean upper = state.getValue(HALF) == DoubleBlockHalf.UPPER;
        int height = upper && !fullHeight ? (collision ? 8 : 5) : 16;
        if (kind != Kind.LEAF) return slab(alongX, 0, 0, 16, height);
        float progress = level.getBlockEntity(bottom(state,pos)) instanceof PlatformDoorBlockEntity be
            ? be.progress(0) : (state.getValue(OPEN) ? 1 : 0);
        double shift = progress * 16;
        boolean positive = (right.getAxisDirection() == Direction.AxisDirection.POSITIVE) == state.getValue(RIGHT);
        VoxelShape leaf = progress >= 1 ? Shapes.empty() : slab(alongX, positive ? shift : 0, 0, positive ? 16 : 16 - shift, height);
        return upper && fullHeight ? Shapes.or(leaf, slab(alongX, 0, 13, 16, 16)) : leaf;
    }
    private static VoxelShape slab(boolean alongX, double start, double bottom, double end, double top) {
        return alongX ? box(start, bottom, 5.5, end, top, 10.5) : box(5.5, bottom, start, 10.5, top, end);
    }

    @Override protected boolean isPathfindable(BlockState state, PathComputationType type) {
        return kind == Kind.LEAF && state.getValue(OPEN) && type != PathComputationType.WATER;
    }
    @Override protected BlockState rotate(BlockState state, Rotation rotation) {
        return state.setValue(FACING, rotation.rotate(state.getValue(FACING)));
    }
    @Override protected BlockState mirror(BlockState state, Mirror mirror) {
        return mirror == Mirror.NONE ? state : rotate(state, mirror.getRotation(state.getValue(FACING))).cycle(RIGHT);
    }
}
