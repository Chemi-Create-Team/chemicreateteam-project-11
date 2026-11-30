package net.chemicreate.platformdoors.train;

import com.simibubi.create.Create;
import com.simibubi.create.content.contraptions.behaviour.MovementContext;
import com.simibubi.create.content.decoration.slidingDoor.SlidingDoorBlock;
import com.simibubi.create.content.decoration.slidingDoor.SlidingDoorMovementBehaviour;
import com.simibubi.create.content.trains.entity.CarriageContraptionEntity;
import com.simibubi.create.content.trains.graph.EdgePointType;
import com.simibubi.create.content.trains.station.StationBlockEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;
import net.minecraft.world.phys.Vec3;

import javax.annotation.Nullable;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.WeakHashMap;

/** Server-side snapshot of the open carriage doors at the station selected by the installer. */
public final class StationLink {
    public enum Mode { REDSTONE, ALL, ALIGNED }

    private record Opening(Vec3 position, Direction outward) {}
    private static final class TickCache {
        long tick = Long.MIN_VALUE;
        final Map<BlockPos, List<Opening>> stations = new HashMap<>();
    }

    // Use the same outward face as Create's station door controls, even on reversed doors and rotated carriages.
    private static final class DoorFace extends SlidingDoorMovementBehaviour {
        Direction outward(MovementContext context) { return getDoorFacing(context); }
    }

    private static final Map<ServerLevel, TickCache> CACHE = new WeakHashMap<>();
    private static final DoorFace DOOR_FACE = new DoorFace();
    private static final StationLink EMPTY = new StationLink(List.of(), Direction.NORTH);
    private final List<Opening> openings;
    private final Direction platformFacing;

    private StationLink(List<Opening> openings, Direction platformFacing) {
        this.openings = openings;
        this.platformFacing = platformFacing;
    }

    /** Invoked when configuring a pocket. Ordinary ticks never search the railway graph. */
    @Nullable
    public static BlockPos nearestStation(ServerLevel level, BlockPos pocket) {
        BlockPos nearest = null;
        double best = 64 * 64;
        for (var graph : Create.RAILWAYS.sided(level).trackNetworks.values()) {
            for (var station : graph.getPoints(EdgePointType.STATION)) {
                if (!level.dimension().equals(station.getBlockEntityDimension())) continue;
                BlockPos pos = station.getBlockEntityPos();
                if (pos == null) continue;
                double distance = pocket.distSqr(pos);
                if (distance > best || distance == best && nearest != null && pos.compareTo(nearest) >= 0) continue;
                if (!level.hasChunkAt(pos) || !(level.getBlockEntity(pos) instanceof StationBlockEntity be)
                    || be.getStation() != station) continue;
                nearest = pos;
                best = distance;
            }
        }
        return nearest;
    }

    public static StationLink sample(ServerLevel level, @Nullable BlockPos station, Direction platformFacing) {
        if (station == null) return EMPTY;
        var cache = CACHE.computeIfAbsent(level, ignored -> new TickCache());
        if (cache.tick != level.getGameTime()) {
            cache.tick = level.getGameTime();
            cache.stations.clear();
        }
        var openings = cache.stations.computeIfAbsent(station.immutable(), pos -> readStation(level, pos));
        return openings.isEmpty() ? EMPTY : new StationLink(openings, platformFacing);
    }

    private static List<Opening> readStation(ServerLevel level, BlockPos pos) {
        if (!level.hasChunkAt(pos) || !(level.getBlockEntity(pos) instanceof StationBlockEntity be)) return List.of();
        var station = be.getStation();
        var train = station == null ? null : station.getPresentTrain();
        if (train == null) return List.of();
        var openings = new ArrayList<Opening>();
        for (var carriage : train.carriages) {
            var dimension = carriage.getDimensionalIfPresent(level.dimension());
            if (dimension == null) continue;
            var entity = dimension.entity.get();
            if (entity != null && !entity.isRemoved() && entity.level() == level)
                readCarriage(entity, openings);
        }
        return openings;
    }

    private static void readCarriage(CarriageContraptionEntity entity, List<Opening> openings) {
        var contraption = entity.getContraption();
        if (contraption == null || contraption.bounds == null) return;
        for (var actor : contraption.getActors()) {
            var context = actor.getRight();
            if (context == null || !(actor.getLeft().state().getBlock() instanceof SlidingDoorBlock)
                || contraption.isHiddenInPortal(context.localPos)) continue;
            // Create replaces the live block-map entry on open/close. The actor's assembly state is stale.
            var live = contraption.getBlocks().get(context.localPos);
            if (live == null || !(live.state().getBlock() instanceof SlidingDoorBlock)
                || live.state().getValue(DoorBlock.HALF) != DoubleBlockHalf.LOWER
                || !live.state().getValue(DoorBlock.OPEN)) continue;
            var world = entity.toGlobalVector(Vec3.atCenterOf(context.localPos), 1);
            openings.add(new Opening(world, DOOR_FACE.outward(context)));
        }
    }

    /** The block's front faces the platform; the carriage must be behind it with a door opening toward it. */
    public boolean opens(Mode mode, BlockPos lowerLeaf) {
        if (mode == Mode.REDSTONE) return false;
        for (var opening : openings) {
            if (opening.outward() != platformFacing) continue;
            var point = opening.position();
            double dx = lowerLeaf.getX() + .5 - point.x;
            double dz = lowerLeaf.getZ() + .5 - point.z;
            double gap = dx * platformFacing.getStepX() + dz * platformFacing.getStepZ();
            if (gap < .25 || gap > 4 || Math.abs(lowerLeaf.getY() + .5 - point.y) > 1) continue;
            double alongPlatform = dx * platformFacing.getStepZ() - dz * platformFacing.getStepX();
            if (mode == Mode.ALL || Math.abs(alongPlatform) <= .85) return true;
        }
        return false;
    }
}
