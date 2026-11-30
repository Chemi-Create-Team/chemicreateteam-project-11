package net.chemicreate.platformdoors.gametest;

import com.simibubi.create.AllBlocks;
import com.simibubi.create.Create;
import com.simibubi.create.content.contraptions.glue.SuperGlueEntity;
import com.simibubi.create.content.schematics.SchematicProcessor;
import com.simibubi.create.content.trains.bogey.AbstractBogeyBlockEntity;
import com.simibubi.create.content.trains.entity.Train;
import com.simibubi.create.content.trains.station.StationBlockEntity;
import com.simibubi.create.content.trains.track.TrackBlock;
import com.simibubi.create.content.trains.track.TrackShape;
import com.simibubi.create.foundation.utility.BlockHelper;
import java.util.List;
import java.util.UUID;
import net.chemicreate.platformdoors.PlatformDoors;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

@GameTestHolder(PlatformDoors.MOD_ID)
@PrefixGameTestTemplate(false)
public final class RollingStockGameTests {
    @GameTest(template = "test_train_yard", timeoutTicks = 250)
    public static void aSchematicAssemblesDrivesAndCarriesAPassenger(GameTestHelper h) {
        var level = h.getLevel();
        var base = h.absolutePos(new BlockPos(2, 2, 23)); // bottom of the schematic = top of the track block
        var target = base.offset(1, -1, 2); // first bogey sits one track further along the station arrow
        var stationPos = target.east(3);
        for (int z = 0; z < 82; z++) {
            h.setBlock(new BlockPos(3, 1, z), AllBlocks.TRACK.getDefaultState().setValue(TrackBlock.SHAPE, TrackShape.ZO));
        }
        level.setBlockAndUpdate(stationPos, AllBlocks.TRACK_STATION.getDefaultState());
        var station = (StationBlockEntity) level.getBlockEntity(stationPos);
        var binding = new CompoundTag();
        binding.put("TargetTrack", NbtUtils.writeBlockPos(target.subtract(stationPos)));
        binding.putBoolean("TargetDirection", true);
        station.edgePoint.read(binding, level.registryAccess(), false);

        h.runAfterDelay(40, () -> {
            h.assertTrue(station.getStation() != null && station.getAssemblyDirection() == Direction.SOUTH,
                "The Create station must face down the test track");
            h.assertTrue(station.enterAssemblyMode(null), "Enter the real station assembly screen");
            var template = level.getStructureManager().getOrCreate(
                ResourceLocation.fromNamespaceAndPath(PlatformDoors.MOD_ID, "trains/df4b_yw22c"));
            h.assertTrue(template.getSize().equals(new net.minecraft.core.Vec3i(3, 6, 46)), "Find the downloadable consist");
            template.placeInWorld(level, base, base, new StructurePlaceSettings().addProcessor(SchematicProcessor.INSTANCE).setIgnoreEntities(false),
                level.random, Block.UPDATE_CLIENTS);
            h.assertTrue(level.getEntitiesOfClass(SuperGlueEntity.class, new AABB(base).expandTowards(2, 4, 45)).size() == 2,
                "Each carriage has a separate printable glue box");
            // Full player cross-section through every berth bay, including the folding-table spans.
            var aisle = new AABB(2.04, 2.001, 24, 2.64, 4.999, 43.9).move(base); // three blocks of headroom above the floor
            h.assertTrue(level.noCollision(aisle), "The sleeper has a continuous side aisle with a three-block ceiling");
            var bogey = (AbstractBogeyBlockEntity) level.getBlockEntity(base.offset(1, 0, 3));
            h.assertTrue(bogey != null && bogey.getBogeyData().getString("BogeyStyle").equals("platform_doors:df4_three_axle"),
                "Placing the schematic loads the locomotive's three-axle bogey NBT");
            var bogeyState = bogey.getBlockState();
            var bogeyPos = bogey.getBlockPos();
            var payload = BlockHelper.prepareBlockEntityData(level, bogeyState, bogey);
            level.removeBlock(bogeyPos, false);
            BlockHelper.placeSchematicBlock(level, bogeyState, bogeyPos, AllBlocks.RAILWAY_CASING.asStack(), payload);
            var printed = (AbstractBogeyBlockEntity) level.getBlockEntity(bogeyPos);
            h.assertTrue(printed != null && printed.getBogeyData().getString("BogeyStyle").equals("platform_doors:df4_three_axle"),
                "A schematicannon shot retains the three-axle style");
            station.assemble(UUID.randomUUID());
            var train = station.getStation().getPresentTrain();
            h.assertTrue(train != null, "Station rejected the blueprint: " + station.saveWithoutMetadata(level.registryAccess()));
            h.assertTrue(train.carriages.size() == 2 && train.doubleEnded, "Two distinct carriages and functional cabs at both ends");
            h.assertTrue(train.carriages.get(0).isOnTwoBogeys() && train.carriages.get(1).isOnTwoBogeys(),
                "Four bogeys participate in the train");
            h.assertTrue(train.carriages.get(0).leadingBogey().bogeyData.getString("BogeyStyle").equals("platform_doors:df4_three_axle"),
                "The three-axle style remains on the assembled undercarriage");
            station.exitAssemblyMode();
            h.startSequence().thenExecuteAfter(6, () -> checkBoardingAndDrive(h, train));
        });
    }

    private static void checkBoardingAndDrive(GameTestHelper h, Train train) {
        var cab = train.carriages.getFirst().anyAvailableEntity();
        var coach = train.carriages.getLast().anyAvailableEntity();
        h.assertTrue(cab != null && coach != null, "Assembly spawned both Create carriage entities");
        var doorBlocks = coach.getContraption().getBlocks().values().stream()
            .filter(b -> b.state().is(PlatformDoors.SWING_DOOR.get())).toList();
        h.assertTrue(doorBlocks.size() == 12 && coach.getContraption().getBlocks().values().stream()
                .noneMatch(b -> AllBlocks.TRAIN_DOOR.has(b.state())) && coach.getContraption().getSeats().size() == 3,
            "Assembled coach has four side swing doors, two gangway swing doors, and three passenger seats");
        var seat = coach.getContraption().getSeats().getFirst();
        var passenger = h.makeMockPlayer(GameType.SURVIVAL);
        passenger.setPos(coach.toGlobalVector(Vec3.atCenterOf(seat), 1));
        boolean usedSeat = coach.handlePlayerInteraction(passenger, seat, Direction.UP, InteractionHand.MAIN_HAND);
        h.assertTrue(usedSeat && passenger.getVehicle() == coach, "Board the assembled sleeper: used=" + usedSeat
            + ", vehicle=" + passenger.getVehicle() + ", mapped=" + coach.getContraption().getSeatOf(passenger.getUUID())
            + ", passengers=" + coach.getPassengers());
        var driver = h.makeMockPlayer(GameType.SURVIVAL);
        var controls = cab.getContraption().getBlocks().entrySet().stream()
            .filter(e -> AllBlocks.TRAIN_CONTROLS.has(e.getValue().state())).findFirst().orElseThrow().getKey();
        driver.setPos(cab.toGlobalVector(Vec3.atCenterOf(controls), 1));
        h.assertTrue(cab.startControlling(controls, driver), "Take control from a cab");
        Vec3 start = cab.position();
        h.startSequence().thenExecuteFor(24, () -> {
            driver.setPos(cab.toGlobalVector(Vec3.atCenterOf(controls), 1));
            h.assertTrue(cab.control(controls, List.of(0), driver), "Forward key reaches the Create driving API");
        }).thenExecute(() -> {
            double travelled = cab.position().distanceTo(start);
            h.assertTrue(travelled > .5 && !train.derailed, "Throttle must move an assembled, on-rails train. Distance=" + travelled);
            h.assertTrue(passenger.getVehicle() == coach, "Passenger stayed on the moving sleeper");
            passenger.stopRiding();
            Create.RAILWAYS.removeTrain(train.id);
            cab.discard();
            coach.discard();
        }).thenSucceed();
    }
}
