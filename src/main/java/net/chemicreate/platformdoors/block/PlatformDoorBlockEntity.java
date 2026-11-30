package net.chemicreate.platformdoors.block;

import com.simibubi.create.content.decoration.copycat.CopycatBlockEntity;
import net.chemicreate.platformdoors.train.StationLink;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.Mth;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;

public class PlatformDoorBlockEntity extends CopycatBlockEntity {
    public static final int TRAVEL_TICKS = 12;
    private boolean targetOpen;
    private float startProgress;
    private long started;
    boolean manualSlide;
    boolean inverted;
    StationLink.Mode mode = StationLink.Mode.REDSTONE;
    BlockPos station;
    long lastRowCheck = Long.MIN_VALUE;

    public PlatformDoorBlockEntity(BlockEntityType<?> type, BlockPos pos, BlockState state) {
        super(type, pos, state);
        targetOpen = state.getValue(PlatformDoorBlock.OPEN);
        startProgress = targetOpen ? 1 : 0;
    }

    public float progress(float partialTick) {
        if (level == null) return targetOpen ? 1 : 0;
        float elapsed = Mth.clamp(level.getGameTime() - started + partialTick, 0f, TRAVEL_TICKS);
        return Mth.clamp(startProgress + (targetOpen ? elapsed : -elapsed) / TRAVEL_TICKS, 0f, 1f);
    }

    void beginMotion(boolean opening) {
        startProgress = progress(0);
        started = level.getGameTime();
        targetOpen = opening;
        setChanged();
    }

    @Override
    public void onLoad() {
        super.onLoad();
        if (level instanceof ServerLevel server) server.scheduleTick(worldPosition, getBlockState().getBlock(), 1);
    }

    @Override
    public void tick() {
        super.tick();
        if (mode != StationLink.Mode.REDSTONE && level instanceof ServerLevel server && server.getGameTime() % 4 == 0)
            PlatformDoorBlock.refreshRow(server, worldPosition);
    }

    @Override
    protected void write(CompoundTag tag, HolderLookup.Provider registries, boolean packet) {
        super.write(tag, registries, packet);
        tag.putBoolean("TargetOpen", targetOpen);
        tag.putFloat("MotionFrom", startProgress);
        tag.putLong("MotionStart", started);
        tag.putBoolean("ManualSlide", manualSlide);
        tag.putBoolean("Inverted", inverted);
        tag.putString("StationMode", mode.name());
        if (station != null) tag.putLong("Station", station.asLong());
    }

    @Override
    protected void read(CompoundTag tag, HolderLookup.Provider registries, boolean packet) {
        super.read(tag, registries, packet);
        targetOpen = tag.contains("TargetOpen") ? tag.getBoolean("TargetOpen") : getBlockState().getValue(PlatformDoorBlock.OPEN);
        float initial = tag.getFloat("MotionFrom");
        startProgress = Float.isFinite(initial) ? Mth.clamp(initial, 0, 1) : 0;
        started = tag.getLong("MotionStart");
        manualSlide = tag.getBoolean("ManualSlide");
        inverted = tag.getBoolean("Inverted");
        mode = switch (tag.getString("StationMode")) {
            case "ALL" -> StationLink.Mode.ALL;
            case "ALIGNED" -> StationLink.Mode.ALIGNED;
            default -> StationLink.Mode.REDSTONE;
        };
        station = tag.contains("Station") ? BlockPos.of(tag.getLong("Station")) : null;
    }
}
