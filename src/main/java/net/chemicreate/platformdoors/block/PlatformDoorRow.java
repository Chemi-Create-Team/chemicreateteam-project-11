package net.chemicreate.platformdoors.block;

import com.simibubi.create.AllSoundEvents;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import net.chemicreate.platformdoors.train.StationLink;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;

import static net.chemicreate.platformdoors.block.PlatformDoorBlock.*;

final class PlatformDoorRow {
    private PlatformDoorRow() {}

    private record Unit(PlatformDoorBlockEntity be, BlockState state, Kind kind) {
        BlockPos pos() { return be.getBlockPos(); }
    }

    private static boolean member(ServerLevel level, BlockPos pos, BlockState anchor) {
        if (!level.hasChunkAt(pos)) return false;
        var state = level.getBlockState(pos);
        return state.getBlock() instanceof PlatformDoorBlock b && state.getValue(HALF) == DoubleBlockHalf.LOWER
            && b.fullHeight() == ((PlatformDoorBlock) anchor.getBlock()).fullHeight() && state.getValue(FACING) == anchor.getValue(FACING);
    }

    private static List<Unit> members(ServerLevel level, BlockPos pos, BlockState state) {
        Direction right = state.getValue(FACING).getCounterClockWise();
        while (member(level, pos.relative(right.getOpposite()), state)) pos = pos.relative(right.getOpposite());
        List<Unit> units = new ArrayList<>();
        while (member(level, pos, state)) {
            var s = level.getBlockState(pos);
            if (level.getBlockEntity(pos) instanceof PlatformDoorBlockEntity be)
                units.add(new Unit(be, s, ((PlatformDoorBlock) s.getBlock()).kind()));
            pos = pos.relative(right);
        }
        return units;
    }

    static boolean toggleInversion(ServerLevel level, PlatformDoorBlockEntity controller) {
        var units = members(level, controller.getBlockPos(), controller.getBlockState());
        boolean inverted = units.stream().noneMatch(u -> u.be.inverted);
        for (var unit : units) {
            if (unit.be.inverted) { unit.be.inverted = false; unit.be.setChanged(); }
        }
        controller.inverted = inverted;
        controller.setChanged();
        refresh(level, controller, true);
        return inverted;
    }

    static void configureStation(ServerLevel level, PlatformDoorBlockEntity controller, StationLink.Mode mode, BlockPos station) {
        for (var unit : members(level, controller.getBlockPos(), controller.getBlockState())) {
            if (unit.be.mode != StationLink.Mode.REDSTONE) {
                unit.be.mode = StationLink.Mode.REDSTONE;
                unit.be.station = null;
                unit.be.setChanged();
            }
        }
        controller.mode = mode;
        controller.station = station;
        controller.setChanged();
        refresh(level, controller, true);
    }

    static void refresh(ServerLevel level, PlatformDoorBlockEntity controller, boolean force) {
        if (!force && controller.lastRowCheck == level.getGameTime()) return;
        var units = members(level, controller.getBlockPos(), controller.getBlockState());
        Direction front = controller.getBlockState().getValue(FACING);
        boolean powered = false, inverted = false;
        List<Unit> linked = new ArrayList<>();
        for (var u : units) {
            powered |= level.hasNeighborSignal(u.pos()) || level.hasNeighborSignal(u.pos().above());
            inverted |= u.be.inverted;
            if (u.be.mode != StationLink.Mode.REDSTONE) linked.add(u);
            u.be.lastRowCheck = level.getGameTime();
        }
        boolean openAll = powered != inverted;
        Set<BlockPos> requested = new HashSet<>();
        for (var link : linked) {
            if (openAll) break;
            var train = StationLink.sample(level, link.be.station, front);
            if (link.be.mode == StationLink.Mode.ALL) {
                openAll = train.opens(StationLink.Mode.ALL, link.pos());
            } else {
                for (var u : units)
                    if (u.kind == Kind.LEAF && train.opens(StationLink.Mode.ALIGNED, u.pos())) requested.add(u.pos());
            }
        }

        boolean[] slidingRight = new boolean[units.size()];
        boolean[] opened = new boolean[units.size()];
        for (int i = 0; i < units.size(); i++) {
            var u = units.get(i);
            boolean right = u.state.getValue(RIGHT);
            if (u.kind == Kind.LEAF && !u.be.manualSlide) {
                var left = i == 0 ? null : units.get(i - 1).kind;
                var next = i + 1 == units.size() ? null : units.get(i + 1).kind;
                if ((left == Kind.POCKET) != (next == Kind.POCKET)) right = next == Kind.POCKET;
                else if ((left == Kind.LEAF) != (next == Kind.LEAF)) right = left == Kind.LEAF;
            }
            slidingRight[i] = right;
            opened[i] = openAll || requested.contains(u.pos());
        }
        // Two abutting leaves sliding away from their common seam share the same station request.
        for (int i = 1; i < units.size(); i++)
            if (units.get(i - 1).kind == Kind.LEAF && units.get(i).kind == Kind.LEAF && !slidingRight[i - 1] && slidingRight[i])
                opened[i - 1] = opened[i] = opened[i - 1] || opened[i];

        BlockPos lastSound = null;
        for (int i = 0; i < units.size(); i++) {
            var u = units.get(i);
            boolean open = opened[i];
            if (u.kind == Kind.POCKET)
                open |= i > 0 && units.get(i-1).kind == Kind.LEAF && slidingRight[i-1] && opened[i-1]
                    || i+1 < units.size() && units.get(i+1).kind == Kind.LEAF && !slidingRight[i+1] && opened[i+1];
            var state = u.state.setValue(RIGHT, slidingRight[i]).setValue(OPEN, open);
            if (state == u.state) continue;
            boolean moving = open != u.state.getValue(OPEN);
            if (moving) u.be.beginMotion(open);
            level.setBlock(u.pos(), state, Block.UPDATE_CLIENTS);
            var upperPos = u.pos().above();
            var upper = level.getBlockState(upperPos);
            if (upper.is(state.getBlock()) && upper.getValue(HALF) == DoubleBlockHalf.UPPER)
                level.setBlock(upperPos, state.setValue(HALF, DoubleBlockHalf.UPPER), Block.UPDATE_CLIENTS);
            if (moving) u.be.sendData();
            if (moving && u.kind == Kind.LEAF && (lastSound == null || u.pos().distManhattan(lastSound) > 1)) {
                AllSoundEvents.DEPOT_SLIDE.playOnServer(level, u.pos(), .7f, open ? .91f : .78f);
                lastSound = u.pos();
            }
        }
    }
}
