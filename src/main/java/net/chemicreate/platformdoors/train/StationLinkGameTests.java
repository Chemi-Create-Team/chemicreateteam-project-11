package net.chemicreate.platformdoors.train;

import com.simibubi.create.AllBlocks;
import com.simibubi.create.AllItems;
import com.simibubi.create.content.contraptions.behaviour.MovementContext;
import com.simibubi.create.content.trains.entity.Carriage;
import com.simibubi.create.content.trains.entity.CarriageBogey;
import com.simibubi.create.content.trains.entity.CarriageContraption;
import com.simibubi.create.content.trains.entity.CarriageContraptionEntity;
import com.simibubi.create.content.trains.entity.Train;
import com.simibubi.create.content.trains.station.StationBlockEntity;
import com.simibubi.create.content.trains.track.TrackBlock;
import com.simibubi.create.content.trains.track.TrackShape;
import net.chemicreate.platformdoors.PlatformDoors;
import net.chemicreate.platformdoors.block.PlatformDoorBlock;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.Rotation;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate.StructureBlockInfo;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;
import org.apache.commons.lang3.tuple.MutablePair;

import java.lang.ref.WeakReference;
import java.util.List;
import java.util.UUID;

@GameTestHolder(PlatformDoors.MOD_ID)
@PrefixGameTestTemplate(false)
public final class StationLinkGameTests {
    @GameTest(template = "test_empty", timeoutTicks = 120)
    public static void stationFollowsLiveCarriageDoor(GameTestHelper h) {
        var level = h.getLevel();
        var stationPos = new BlockPos(3, 1, 5);
        var railPos = new BlockPos(3, 1, 3);
        for (int x = 0; x < 7; x++)
            h.setBlock(new BlockPos(x, 1, 3), AllBlocks.TRACK.getDefaultState().setValue(TrackBlock.SHAPE, TrackShape.XO));
        h.setBlock(stationPos, AllBlocks.TRACK_STATION.get());
        var stationBE = (StationBlockEntity) h.getBlockEntity(stationPos);
        var targeting = new CompoundTag();
        targeting.put("TargetTrack", NbtUtils.writeBlockPos(railPos.subtract(stationPos)));
        targeting.putBoolean("TargetDirection", true);
        stationBE.edgePoint.read(targeting, level.registryAccess(), false);

        h.runAfterDelay(30, () -> {
            var station = stationBE.getStation();
            h.assertTrue(station != null, "Create must register the station on the physical track");
            var pos = h.absolutePos(stationPos);
            h.assertTrue(pos.equals(StationLink.nearestStation(level, pos)), "The pocket binds this station");
            var carriage = new Carriage(new CarriageBogey(AllBlocks.SMALL_BOGEY.get(), false, new CompoundTag()), null, 0);
            var train = new Train(UUID.randomUUID(), UUID.randomUUID(), stationBE.edgePoint.determineGraphLocation().graph,
                List.of(carriage), List.of(), false, 0);
            var contraption = new CarriageContraption(Direction.EAST);
            contraption.bounds = new AABB(-2, 0, -2, 3, 2, 3);
            var local = new BlockPos(0, 0, -1);
            var assembled = new StructureBlockInfo(local, AllBlocks.TRAIN_DOOR.getDefaultState()
                .setValue(DoorBlock.FACING, Direction.NORTH).setValue(DoorBlock.OPEN, false), null);
            var open = new StructureBlockInfo(local, assembled.state().setValue(DoorBlock.OPEN, true), null);
            var entity = CarriageContraptionEntity.create(level, contraption);
            entity.setPos(pos.getX() + .5, pos.getY(), pos.getZ() + .5);
            var context = new MovementContext(level, assembled, contraption);
            context.rotation = v -> entity.applyRotation(v, 1);
            contraption.getActors().add(MutablePair.of(assembled, context));
            contraption.getBlocks().put(local, open);
            carriage.getDimensional(level).entity = new WeakReference<>(entity);
            var normal = context.rotation.apply(Vec3.atLowerCornerOf(Direction.NORTH.getNormal()));
            var facing = Direction.getNearest(normal.x, normal.y, normal.z);
            var right = facing.getCounterClockWise();
            var rowCenter = h.absolutePos(new BlockPos(3, 3, 3));
            var pocket = rowCenter.relative(right, -3);
            var platform = pocket.relative(right, 2);
            var worldDoor = platform.relative(facing.getOpposite(), 2);
            var offsetToRails = worldDoor.subtract(BlockPos.containing(entity.toGlobalVector(Vec3.atCenterOf(local), 1)));
            entity.setPos(entity.getX() + offsetToRails.getX(), entity.getY() + offsetToRails.getY(), entity.getZ() + offsetToRails.getZ());
            var player = h.makeMockPlayer(GameType.SURVIVAL);
            player.setYRot(facing.getOpposite().toYRot());
            for (int unit = 0; unit < 7; unit++) {
                var foot = pocket.relative(right, unit).below();
                var block = unit % 3 == 0 ? PlatformDoors.HALF_POCKET.get() : PlatformDoors.HALF_DOOR.get();
                level.setBlockAndUpdate(foot, Blocks.STONE.defaultBlockState());
                player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(block));
                h.useBlock(localPos(h, foot), player, top(foot));
                h.assertTrue(level.getBlockState(foot.above()).is(block), "Place a seven-unit row at platform height");
            }
            player.setItemInHand(InteractionHand.MAIN_HAND, AllItems.WRENCH.asStack());

            // Insert the carriage at a real station with controlled arrival/door transitions.
            // It does not need to drive or be added to the railway tick lists for these samples.
            station.reserveFor(train);
            h.assertTrue(!StationLink.sample(level, pos, facing).opens(StationLink.Mode.ALL, platform),
                "A reserved but not yet occupied station stays closed");
            station.cancelReservation(train);
            h.runAfterDelay(2, () -> {
                train.currentStation = station.id;
                station.reserveFor(train);
                var link = StationLink.sample(level, pos, facing);
                h.assertTrue(link.opens(StationLink.Mode.ALIGNED, platform), "Live, transformed open door aligns");
                var offset = platform.relative(facing.getClockWise(), 3);
                h.assertTrue(!link.opens(StationLink.Mode.ALIGNED, offset) && link.opens(StationLink.Mode.ALL, offset),
                    "Aligned mode excludes another span; station-wide mode includes it");
                h.assertTrue(!StationLink.sample(level, pos, facing.getOpposite()).opens(StationLink.Mode.ALL, platform)
                    && !link.opens(StationLink.Mode.ALL, worldDoor.relative(facing.getOpposite()))
                    && !link.opens(StationLink.Mode.REDSTONE, platform), "Door faces, track side and manual mode are respected");
                var cap = pocket.above();
                h.useBlock(localPos(h, cap), player, top(cap));
                assertSpans(h, pocket, right, true, true);
                h.useBlock(localPos(h, cap), player, top(cap));
                assertSpans(h, pocket, right, true, false);
                station.cancelReservation(train);
                contraption.getBlocks().put(local, assembled);
            });
            h.runAfterDelay(4, () -> {
                station.reserveFor(train);
                h.assertTrue(!StationLink.sample(level, pos, facing).opens(StationLink.Mode.ALL, platform),
                    "A parked train with a closed door cannot hold the platform open");
                station.cancelReservation(train);
                train.currentStation = null;
                contraption.getBlocks().put(local, open);
            });
            h.runAfterDelay(6, () -> {
                h.assertTrue(!StationLink.sample(level, pos, facing).opens(StationLink.Mode.ALIGNED, platform),
                    "The station closes when the train departs");
                var power = pocket.relative(facing);
                level.setBlockAndUpdate(power, Blocks.REDSTONE_BLOCK.defaultBlockState());
            });
            h.runAfterDelay(12, () -> {
                assertSpans(h, pocket, right, true, true);
                level.removeBlock(pocket.relative(facing), false);
            });
            h.runAfterDelay(18, () -> {
                assertSpans(h, pocket, right, false, false);
                h.succeed();
            });
        });
    }

    private static BlockPos localPos(GameTestHelper h, BlockPos world) {
        var inverse = switch (h.getTestRotation()) {
            case CLOCKWISE_90 -> Rotation.COUNTERCLOCKWISE_90;
            case COUNTERCLOCKWISE_90 -> Rotation.CLOCKWISE_90;
            default -> h.getTestRotation();
        };
        return world.subtract(h.absolutePos(BlockPos.ZERO)).rotate(inverse);
    }

    private static BlockHitResult top(BlockPos block) {
        return new BlockHitResult(Vec3.atBottomCenterOf(block.above()), Direction.UP, block, false);
    }

    private static void assertSpans(GameTestHelper h, BlockPos pocket, Direction right, boolean first, boolean second) {
        for (int i : new int[]{1, 2, 4, 5}) {
            boolean expected = i < 3 ? first : second;
            var state = h.getLevel().getBlockState(pocket.relative(right, i));
            h.assertTrue(state.getValue(PlatformDoorBlock.OPEN) == expected,
                "Expected leaf " + i + " in the connected row to be " + (expected ? "open" : "closed"));
        }
    }
}
