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
        var target = base.offset(2, -1, 2); // first bogey sits one track further along the station arrow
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
            h.assertTrue(template.getSize().equals(new net.minecraft.core.Vec3i(5, 5, 46)), "Find the downloadable consist");
            template.placeInWorld(level, base, base, new StructurePlaceSettings().addProcessor(SchematicProcessor.INSTANCE).setIgnoreEntities(false),
                level.random, Block.UPDATE_CLIENTS);
            h.assertTrue(level.getEntitiesOfClass(SuperGlueEntity.class, new AABB(base).expandTowards(4, 4, 45)).size() == 2,
                "Each carriage has a separate printable glue box");
            // Full player cross-section through every berth bay, including the folding-table spans.
            var aisle = new AABB(3.04, 1.001, 24, 3.64, 3.999, 43.9).move(base); // three blocks of headroom above the floor (level with the bogeys)
            h.assertTrue(level.noCollision(aisle), "The sleeper has a continuous side aisle with a three-block ceiling");
            checkCoachWalls(h, base.offset(0, -1, 22)); // the coach floor sits in the bogey row since 1.13.3, one row below these offsets
            var bogey = (AbstractBogeyBlockEntity) level.getBlockEntity(base.offset(2, 0, 3));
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
            for (var p : BlockPos.betweenClosed(base, base.offset(4, 5, 45)))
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
            h.assertTrue(train.carriages.get(1).leadingBogey().bogeyData.getString("BogeyStyle").equals("platform_doors:yw22c_two_axle"),
                "The coach runs on its two-axle bogeys");
            station.exitAssemblyMode();
            h.startSequence().thenExecuteAfter(6, () -> checkBoardingAndDrive(h, train, placedBlocks));
        });
    }

    /** Walls stand outside the 3-wide floor: the interior columns are free and every window is a left/right pair. */
    private static void checkCoachWalls(GameTestHelper h, BlockPos coach) {
        var level = h.getLevel();
        int left = 0, glazed = 0;
        for (int z = 0; z < 24; z++) {
            for (int x : new int[] {1, 2, 3}) {
                if (x == 2 && (z == 3 || z == 20)) continue; // bogey cell
                h.assertTrue(level.getBlockState(coach.offset(x, 1, z)).is(net.minecraft.world.level.block.Blocks.DEEPSLATE_TILE_SLAB),
                    "Interior floor is a top deepslate tile slab at " + coach.offset(x, 1, z));
            }
            for (int x : new int[] {0, 4}) {
                var edge = level.getBlockState(coach.offset(x, 1, z));
                var hem = net.minecraft.core.registries.BuiltInRegistries.BLOCK.getKey(edge.getBlock()).getPath();
                // 1.14: underfloor equipment between the bogies and the door steps are hem pieces too.
                h.assertTrue(hem.equals("yw22c_lower_side_plate") || java.util.Set.of("yw22c_battery_box", "yw22c_water_tank",
                        "yw22c_air_reservoir", "yw22c_pipe_box", "yw22c_door_step").contains(hem),
                    "Floor-level outer cell holds the coach hem (lower side plate or an underfloor piece) at " + coach.offset(x, 1, z));
            }
        }
        for (int z = 2; z <= 21; z++) {
            for (int y = 2; y <= 4; y++) {
                for (int x : new int[] {1, 3}) {
                    h.assertTrue(level.getBlockState(coach.offset(x, y, z)).isAir(),
                        "Interior outer column is free to build in at " + coach.offset(x, y, z));
                }
                for (int x : new int[] {0, 4}) {
                    h.assertTrue(level.getBlockState(coach.offset(x, y, z)).getBlock() instanceof net.chemicreate.platformdoors.stock.StockPartBlock,
                        "Side wall cell outside the floor at " + coach.offset(x, y, z));
                }
            }
            for (int x : new int[] {0, 4}) {
                var state = level.getBlockState(coach.offset(x, 3, z));
                var id = net.minecraft.core.registries.BuiltInRegistries.BLOCK.getKey(state.getBlock()).getPath();
                if (id.endsWith("window_left") || id.endsWith("window_right")) glazed++;
                if (id.endsWith("window_left")) {
                    left++;
                    var facing = state.getValue(net.minecraft.world.level.block.HorizontalDirectionalBlock.FACING);
                    var partner = level.getBlockState(coach.offset(x, 3, z).relative(facing.getCounterClockWise()));
                    h.assertTrue(net.minecraft.core.registries.BuiltInRegistries.BLOCK.getKey(partner.getBlock()).getPath()
                            .equals(id.replace("left", "right")) && partner.getValue(net.minecraft.world.level.block.HorizontalDirectionalBlock.FACING) == facing,
                        "A left window half has its right half beside it at " + coach.offset(x, 3, z));
                }
            }
        }
        h.assertTrue(left == 20 && glazed == 40, "Continuous run of ten window pairs on each side, no wall between: "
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

    @GameTest(template = "test_empty", timeoutTicks = 10)
    public static void theLocomotiveIsTwoBlocksUnderItsRoof(GameTestHelper h) {
        var template = h.getLevel().getStructureManager().getOrCreate(
            ResourceLocation.fromNamespaceAndPath(PlatformDoors.MOD_ID, "trains/df4b"));
        h.assertTrue(template.getSize().equals(new net.minecraft.core.Vec3i(5, 4, 21)),
            "The DF4B is 21 blocks long and 4 blocks of schematic high (4.5 blocks, 72px, with the rail): " + template.getSize());
        var settings = new StructurePlaceSettings();
        var registry = net.minecraft.core.registries.BuiltInRegistries.BLOCK;
        // Hood shoulders, cab shoulders and the raked front roof corners together cover both sides of all 21 cells.
        var shoulders = new java.util.ArrayList<net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate.StructureBlockInfo>();
        for (var id : new String[] {"df4_roof_edge", "df4_cab_roof_edge", "df4_visor"})
            shoulders.addAll(template.filterBlocks(BlockPos.ZERO, settings,
                registry.get(ResourceLocation.fromNamespaceAndPath(PlatformDoors.MOD_ID, id))));
        h.assertTrue(shoulders.size() == 42 && shoulders.stream().allMatch(b -> b.pos().getY() == 3),
            "Both roof shoulders of all 21 cells sit directly on the two-block body at height 3: " + shoulders.size());
        var floor = template.filterBlocks(BlockPos.ZERO, settings, Blocks.DEEPSLATE_TILE_SLAB);
        // 21 x 3 cells minus the outer two of each end cell (the curved cab front narrows there), the pilot cells and the two bogey
        // cells: the floor is level with the bogey blocks, one block above the rail, at height 0. Top slabs since 1.14, so the
        // bogies show under the body.
        h.assertTrue(floor.size() == 55 && floor.stream().allMatch(b -> b.pos().getY() == 0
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
