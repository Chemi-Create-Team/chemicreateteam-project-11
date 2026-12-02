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
import net.chemicreate.platformdoors.stock.HardSeatBlock;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.level.block.state.properties.DoorHingeSide;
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
import net.minecraft.world.level.block.Blocks;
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
        var base = h.absolutePos(new BlockPos(1, 2, 23)); // bottom of the schematic = top of the track block
        var target = base.offset(2, -1, 4); // first bogey (cell 5 since 1.15.0) sits one track further along the station arrow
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
            h.assertTrue(template.getSize().equals(new net.minecraft.core.Vec3i(5, 4, 53)), "Find the downloadable consist: 24-cell locomotive, 1-block gap, 28-cell coach, 4 blocks of schematic high");
            template.placeInWorld(level, base, base, new StructurePlaceSettings().addProcessor(SchematicProcessor.INSTANCE).setIgnoreEntities(false),
                level.random, Block.UPDATE_CLIENTS);
            h.assertTrue(level.getEntitiesOfClass(SuperGlueEntity.class, new AABB(base).expandTowards(4, 4, 52)).size() == 2,
                "Each carriage has a separate printable glue box");
            // Full player cross-section through every berth bay, including the folding-table spans.
            var aisle = new AABB(3.04, .751, 27, 3.64, 3.249, 50.9).move(base); // 2.5 blocks clear: floor top 12px, ceiling 52px, bays z=2..25 of the coach
            h.assertTrue(level.noCollision(aisle), "The sleeper has a continuous side aisle with a 2.5-block ceiling");
            checkCoachWalls(h, base.offset(0, 0, 25)); // the coach starts after the 24-cell locomotive and the 1-block gap; its floor part is the bogey row (row 0)
            for (int[] bogeyCell : new int[][] {{3, 0}, {24, 1}}) {
                var coachBogey = (AbstractBogeyBlockEntity) level.getBlockEntity(base.offset(2, 0, 25 + bogeyCell[0]));
                h.assertTrue(coachBogey != null && coachBogey.getBogeyData().getString("BogeyStyle")
                        .equals(bogeyCell[1] == 0 ? "platform_doors:yw22c_two_axle" : "platform_doors:yw22c_two_axle_drive"),
                    "The coach bogey in cell " + bogeyCell[0] + " has its own style (z=3 plain, z=24 generator drive)");
            }
            var bogey = (AbstractBogeyBlockEntity) level.getBlockEntity(base.offset(2, 0, 5)); // the locomotive's first bogey (cells 5 and 18 since 1.15.0)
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
            int placed = 0;
            for (var p : BlockPos.betweenClosed(base, base.offset(4, 4, 52)))
                if (!level.getBlockState(p).isAir()) placed++;
            final int placedBlocks = placed;
            station.assemble(UUID.randomUUID());
            var train = station.getStation().getPresentTrain();
            h.assertTrue(train != null, "Station rejected the blueprint: " + station.saveWithoutMetadata(level.registryAccess()));
            h.assertTrue(train.carriages.size() == 2 && train.doubleEnded, "Two distinct carriages and functional cabs at both ends");
            h.assertTrue(train.carriages.get(0).isOnTwoBogeys() && train.carriages.get(1).isOnTwoBogeys(),
                "Four bogeys participate in the train");
            h.assertTrue(train.carriages.get(0).leadingBogey().bogeyData.getString("BogeyStyle").equals("platform_doors:df4_three_axle"),
                "The three-axle style remains on the assembled undercarriage");
            h.assertTrue(train.carriages.get(1).leadingBogey().bogeyData.getString("BogeyStyle").equals("platform_doors:yw22c_two_axle")
                    && train.carriages.get(1).trailingBogey().bogeyData.getString("BogeyStyle").equals("platform_doors:yw22c_two_axle_drive"),
                "The coach runs on a plain and a generator-drive two-axle bogey");
            station.exitAssemblyMode();
            h.startSequence().thenExecuteAfter(6, () -> checkBoardingAndDrive(h, train, placedBlocks));
        });
    }

    /** Walls stand outside the 3-wide floor: the interior columns are free and every window is a left/right pair. */
    private static void checkCoachWalls(GameTestHelper h, BlockPos coach) {
        var level = h.getLevel();
        java.util.function.Function<BlockPos, String> id = p -> net.minecraft.core.registries.BuiltInRegistries.BLOCK.getKey(level.getBlockState(p).getBlock()).getPath();
        int left = 0, glazed = 0;
        for (int z = 0; z < 28; z++) {
            for (int x : new int[] {1, 2, 3}) {
                var floor = id.apply(coach.offset(x, 0, z));
                h.assertTrue(x == 2 && (z == 3 || z == 24) ? floor.equals("small_bogey") : floor.equals("coach_floor"),
                    "Interior floor is the 12px coach floor part (bogey blocks in cells 3 and 24) at " + coach.offset(x, 0, z) + ": " + floor);
            }
            for (int x : new int[] {0, 4}) {
                var hem = id.apply(coach.offset(x, 0, z));
                // Underfloor equipment between the bogies and the door steps under the vestibules are hem pieces too.
                h.assertTrue(java.util.Set.of("yw22c_hem", "yw22c_battery_box", "yw22c_water_tank", "yw22c_air_reservoir", "yw22c_pipe_box",
                        "yw22c_door_step").contains(hem), "Bogey-row outer cell holds the coach hem or an underfloor piece at " + coach.offset(x, 0, z) + ": " + hem);
                h.assertTrue((z == 0 || z == 27) == hem.equals("yw22c_door_step"), "Steps only under the vestibule doors at " + coach.offset(x, 0, z));
                h.assertTrue(level.getBlockState(coach.offset(x, 3, z)).getBlock() instanceof net.chemicreate.platformdoors.stock.StockPartBlock,
                    "Skin under the roof shoulder at " + coach.offset(x, 3, z));
            }
            for (int y = 1; y <= 2; y++) {
                if (z == 0 || z == 27) {
                    for (int x : new int[] {1, 3})
                        h.assertTrue(level.getBlockState(coach.offset(x, y, z)).is(PlatformDoors.END_DOOR.get()), "L-shaped end door in the vestibule corner at " + coach.offset(x, y, z));
                    for (int x : new int[] {0, 4})
                        h.assertTrue(level.getBlockState(coach.offset(x, y, z)).isAir(), "The doorway outside an end door is empty at " + coach.offset(x, y, z));
                    h.assertTrue(level.getBlockState(coach.offset(2, y, z)).is(PlatformDoors.SWING_DOOR.get()), "Gangway door at " + coach.offset(2, y, z));
                    continue;
                }
                // The aisle column and the empty outer column of the berths are free to build in; walls stand in the cells outside the floor.
                h.assertTrue(level.getBlockState(coach.offset(1, y, z)).isAir() && level.getBlockState(coach.offset(3, y, z)).isAir(),
                    "Interior outer column is free to build in at " + coach.offset(1, y, z));
                for (int x : new int[] {0, 4})
                    h.assertTrue(level.getBlockState(coach.offset(x, y, z)).getBlock() instanceof net.chemicreate.platformdoors.stock.StockPartBlock,
                        "Side wall cell outside the floor at " + coach.offset(x, y, z));
            }
            for (int x : new int[] {1, 2, 3})
                h.assertTrue(id.apply(coach.offset(x, 3, z)).contains("roof") || id.apply(coach.offset(x, 3, z)).equals("yw22c_eave"),
                    "Roof shoulder / crown in row 3 at " + coach.offset(x, 3, z));
            if (z == 0 || z == 27) continue;
            for (int x : new int[] {0, 4}) {
                var state = level.getBlockState(coach.offset(x, 2, z));
                var name = id.apply(coach.offset(x, 2, z));
                if (name.endsWith("window_left") || name.endsWith("window_right")) glazed++;
                if (name.endsWith("window_left")) {
                    left++;
                    var facing = state.getValue(net.minecraft.world.level.block.HorizontalDirectionalBlock.FACING);
                    var partner = level.getBlockState(coach.offset(x, 2, z).relative(facing.getCounterClockWise()));
                    h.assertTrue(net.minecraft.core.registries.BuiltInRegistries.BLOCK.getKey(partner.getBlock()).getPath()
                            .equals(name.replace("left", "right")) && partner.getValue(net.minecraft.world.level.block.HorizontalDirectionalBlock.FACING) == facing,
                        "A left window half has its right half beside it at " + coach.offset(x, 2, z));
                }
            }
        }
        h.assertTrue(left == 26 && glazed == 52, "Continuous run of thirteen window pairs on each side, no wall between: "
            + left + " pairs, " + glazed + " halves");
    }

    private static void checkBoardingAndDrive(GameTestHelper h, Train train, int placedBlocks) {
        var cab = train.carriages.getFirst().anyAvailableEntity();
        var coach = train.carriages.getLast().anyAvailableEntity();
        h.assertTrue(cab != null && coach != null, "Assembly spawned both Create carriage entities");
        int collected = cab.getContraption().getBlocks().size() + coach.getContraption().getBlocks().size();
        h.assertTrue(collected == placedBlocks, "Assembly collects every placed block, including the outer-column walls: "
            + collected + " of " + placedBlocks);
        var doorBlocks = coach.getContraption().getBlocks().values().stream()
            .filter(b -> b.state().is(PlatformDoors.SWING_DOOR.get())).toList();
        var endDoors = coach.getContraption().getBlocks().values().stream().filter(b -> b.state().is(PlatformDoors.END_DOOR.get())).count();
        h.assertTrue(doorBlocks.size() == 4 && endDoors == 8 && coach.getContraption().getBlocks().values().stream()
                .noneMatch(b -> AllBlocks.TRAIN_DOOR.has(b.state())) && coach.getContraption().getSeats().size() == 8,
            "Assembled coach has two gangway swing doors (four blocks), four L-shaped end doors (eight blocks) and eight folding seats: "
                + doorBlocks.size() + "/" + endDoors + "/" + coach.getContraption().getSeats().size());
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

    /** The YZ22 seat coach behind the locomotive and the sleeper (Create needs controls to assemble): two bogeys, 44 hard seats usable as Create seats. */
    @GameTest(template = "test_train_yard", timeoutTicks = 250)
    public static void theSeatCoachAssemblesWithUsableHardSeats(GameTestHelper h) {
        var level = h.getLevel();
        var base = h.absolutePos(new BlockPos(1, 2, 2));
        var target = base.offset(2, -1, 4); // the locomotive's first bogey is in cell 5, one track further along
        final int coachZ = 54;   // 24 locomotive cells + 1 + 28 sleeper cells + 1
        var stationPos = target.east(3);
        for (int z = 0; z < 90; z++) {
            h.setBlock(new BlockPos(3, 1, z), AllBlocks.TRACK.getDefaultState().setValue(TrackBlock.SHAPE, TrackShape.ZO));
        }
        level.setBlockAndUpdate(stationPos, AllBlocks.TRACK_STATION.getDefaultState());
        var station = (StationBlockEntity) level.getBlockEntity(stationPos);
        var binding = new CompoundTag();
        binding.put("TargetTrack", NbtUtils.writeBlockPos(target.subtract(stationPos)));
        binding.putBoolean("TargetDirection", true);
        station.edgePoint.read(binding, level.registryAccess(), false);
        h.runAfterDelay(40, () -> {
            h.assertTrue(station.getStation() != null && station.enterAssemblyMode(null), "Enter the real station assembly screen");
            var manager = level.getStructureManager();
            var template = manager.getOrCreate(ResourceLocation.fromNamespaceAndPath(PlatformDoors.MOD_ID, "trains/yz22"));
            h.assertTrue(template.getSize().equals(new net.minecraft.core.Vec3i(5, 4, 28)), "The seat coach schematic is 28 cells long: " + template.getSize());
            var consist = manager.getOrCreate(ResourceLocation.fromNamespaceAndPath(PlatformDoors.MOD_ID, "trains/df4b_yw22c_yz22"));
            h.assertTrue(consist.getSize().equals(new net.minecraft.core.Vec3i(5, 4, 82)), "Locomotive, sleeper and seat coach with a gap each: " + consist.getSize());
            consist.placeInWorld(level, base, base, new StructurePlaceSettings().addProcessor(SchematicProcessor.INSTANCE).setIgnoreEntities(false),
                level.random, Block.UPDATE_CLIENTS);
            h.assertTrue(level.getEntitiesOfClass(SuperGlueEntity.class, new AABB(base).expandTowards(4, 4, 81)).size() == 3, "Each carriage has its own printable glue box");
            int seats = 0;
            for (int x : new int[] {1, 3}) {
                for (int z = 0; z < 28; z++) {
                    var state = level.getBlockState(base.offset(x, 1, coachZ + z));
                    if (!state.is(PlatformDoors.HARD_SEAT.get())) continue;
                    seats++;
                    var facing = state.getValue(HardSeatBlock.FACING);
                    var aisle = state.getValue(HardSeatBlock.AISLE) == DoorHingeSide.RIGHT ? facing.getClockWise() : facing.getCounterClockWise();
                    h.assertTrue(z >= 3 && z <= 24 && facing == (z % 2 == 1 ? Direction.SOUTH : Direction.NORTH), "Seats face each other in bays: z=" + z + " " + facing);
                    h.assertTrue(aisle == (x == 1 ? Direction.EAST : Direction.WEST), "The seat's aisle end points to the middle column at " + x + "," + z);
                    h.assertTrue(level.getBlockState(base.offset(x, 0, coachZ + z)).is(BuiltInRegistries.BLOCK.get(
                        ResourceLocation.fromNamespaceAndPath(PlatformDoors.MOD_ID, "coach_floor"))), "A seat stands over the 12px coach floor at " + x + "," + z);
                }
            }
            h.assertTrue(seats == 44, "Eleven bays of four seats, found " + seats);
            // Player cross-section in the middle column over all bays, above the 4px bogey-block step up to the 52px ceiling.
            var aisle = new AABB(2.2, .751 + .6, 2, 2.8, 3.249, 26).move(base.offset(0, 0, coachZ));
            h.assertTrue(level.noCollision(aisle), "The seat coach has a continuous aisle in the middle column");
            for (int[] bogeyCell : new int[][] {{3, 0}, {24, 1}}) {
                var bogey = (AbstractBogeyBlockEntity) level.getBlockEntity(base.offset(2, 0, coachZ + bogeyCell[0]));
                h.assertTrue(bogey != null && bogey.getBogeyData().getString("BogeyStyle")
                    .equals(bogeyCell[1] == 0 ? "platform_doors:yw22c_two_axle" : "platform_doors:yw22c_two_axle_drive"), "Bogey style in cell " + bogeyCell[0]);
            }
            final int coachBlocks = template.save(new CompoundTag()).getList("blocks", 10).size();
            station.assemble(UUID.randomUUID());
            var train = station.getStation().getPresentTrain();
            h.assertTrue(train != null, "Station rejected the seat coach: " + station.saveWithoutMetadata(level.registryAccess()));
            h.assertTrue(train.carriages.size() == 3 && train.carriages.getLast().isOnTwoBogeys(), "The seat coach is the third carriage, on two bogeys");
            station.exitAssemblyMode();
            h.startSequence().thenExecuteAfter(6, () -> {
                var coach = train.carriages.getLast().anyAvailableEntity();
                h.assertTrue(coach != null, "Assembly spawned the seat coach entity");
                long hardSeats = coach.getContraption().getBlocks().values().stream().filter(b -> b.state().is(PlatformDoors.HARD_SEAT.get())).count();
                h.assertTrue(hardSeats == 44 && coach.getContraption().getSeats().size() == 44,
                    "All 44 hard seats are Create seats of the contraption: " + hardSeats + "/" + coach.getContraption().getSeats().size());
                h.assertTrue(coach.getContraption().getBlocks().size() == coachBlocks, "Assembly collects every block of the seat coach: "
                    + coach.getContraption().getBlocks().size() + " of " + coachBlocks);
                var seat = coach.getContraption().getSeats().getFirst();
                var passenger = h.makeMockPlayer(GameType.SURVIVAL);
                passenger.setPos(coach.toGlobalVector(Vec3.atCenterOf(seat), 1));
                boolean used = coach.handlePlayerInteraction(passenger, seat, Direction.UP, InteractionHand.MAIN_HAND);
                h.assertTrue(used && passenger.getVehicle() == coach, "A passenger sits on the assembled seat coach: used=" + used + ", vehicle=" + passenger.getVehicle());
                passenger.stopRiding();
                Create.RAILWAYS.removeTrain(train.id);
                for (var c : train.carriages) c.anyAvailableEntity().discard();
            }).thenSucceed();
        });
    }

    @GameTest(template = "test_empty", timeoutTicks = 10)
    public static void theLocomotiveIsTwoBlocksUnderItsRoof(GameTestHelper h) {
        var template = h.getLevel().getStructureManager().getOrCreate(
            ResourceLocation.fromNamespaceAndPath(PlatformDoors.MOD_ID, "trains/df4b"));
        h.assertTrue(template.getSize().equals(new net.minecraft.core.Vec3i(5, 4, 24)),
            "The DF4B is 24 blocks long (25 with the gap of the consist) and 4 blocks of schematic high (5.6 blocks, 89.6px, with the rail): " + template.getSize());
        var settings = new StructurePlaceSettings();
        var registry = net.minecraft.core.registries.BuiltInRegistries.BLOCK;
        // Hood shoulders, cab shoulders and the raked front roof corners together cover both sides of all 24 cells.
        var shoulders = new java.util.ArrayList<net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate.StructureBlockInfo>();
        for (var id : new String[] {"df4_roof_edge", "df4_cab_roof_edge", "df4_visor"})
            shoulders.addAll(template.filterBlocks(BlockPos.ZERO, settings,
                registry.get(ResourceLocation.fromNamespaceAndPath(PlatformDoors.MOD_ID, id))));
        h.assertTrue(shoulders.size() == 48 && shoulders.stream().allMatch(b -> b.pos().getY() == 3),
            "Both roof shoulders of all 24 cells sit directly on the two-block body at height 3: " + shoulders.size());
        var floor = template.filterBlocks(BlockPos.ZERO, settings, Blocks.DEEPSLATE_TILE_SLAB);
        // 24 x 3 cells minus the outer two of each end cell (the curved cab front narrows there), the pilot cells and the two bogey
        // cells: the floor is level with the bogey blocks, one block above the rail, at height 0. Top slabs since 1.14, so the
        // bogies show under the body.
        h.assertTrue(floor.size() == 64 && floor.stream().allMatch(b -> b.pos().getY() == 0
            && b.state().getValue(net.minecraft.world.level.block.SlabBlock.TYPE) == net.minecraft.world.level.block.state.properties.SlabType.TOP),
            "Three-wide top-slab floor");
        h.succeed();
    }

    @GameTest(template = "test_empty", timeoutTicks = 10)
    public static void lowerSidePlateAttachesToTheClickedFaceAndHalf(GameTestHelper h) {
        var player = h.makeMockPlayer(GameType.SURVIVAL);
        var plate = net.minecraft.core.registries.BuiltInRegistries.BLOCK
            .get(ResourceLocation.fromNamespaceAndPath(PlatformDoors.MOD_ID, "yw22c_lower_side_plate"));
        var upper = net.minecraft.core.registries.BuiltInRegistries.BLOCK
            .get(ResourceLocation.fromNamespaceAndPath(PlatformDoors.MOD_ID, "yw22c_upper_side"));
        h.assertTrue(plate != net.minecraft.world.level.block.Blocks.AIR && upper != net.minecraft.world.level.block.Blocks.AIR,
            "Both new side blocks are registered");
        var wall = new BlockPos(2, 2, 2);
        h.setBlock(wall, net.minecraft.world.level.block.Blocks.STONE);
        var abs = h.absolutePos(wall);
        for (boolean top : new boolean[] {false, true}) {
            var hit = new net.minecraft.world.phys.BlockHitResult(
                new Vec3(abs.getX() + 1, abs.getY() + (top ? .75 : .25), abs.getZ() + .5), Direction.EAST, abs, false);
            var state = plate.getStateForPlacement(new net.minecraft.world.item.context.BlockPlaceContext(
                player, InteractionHand.MAIN_HAND, new net.minecraft.world.item.ItemStack(plate), hit));
            h.assertTrue(state.getValue(net.minecraft.world.level.block.HorizontalDirectionalBlock.FACING) == Direction.EAST,
                "Plate faces the clicked face");
            h.assertTrue((state.getValue(net.minecraft.world.level.block.state.properties.BlockStateProperties.HALF)
                == net.minecraft.world.level.block.state.properties.Half.TOP) == top, "Half follows the hit height");
            var shape = state.getShape(h.getLevel(), abs.east());
            var box = shape.bounds();
            h.assertTrue(Math.abs(box.minX) < 1e-6 && Math.abs(box.maxX - .125) < 1e-6
                    && Math.abs(box.minY - (top ? .5 : 0)) < 1e-6 && Math.abs(box.maxY - (top ? 1 : .5)) < 1e-6,
                "Plate is 2px thick against the wall and half a block high: " + box);
        }
        h.succeed();
    }
}
