package net.chemicreate.platformdoors.client;

import com.simibubi.create.AllBlocks;
import com.simibubi.create.content.decoration.slidingDoor.DoorControl;
import com.simibubi.create.content.decoration.slidingDoor.DoorControlBehaviour;
import com.simibubi.create.content.schematics.SchematicProcessor;
import com.simibubi.create.content.trains.station.StationBlockEntity;
import com.simibubi.create.content.trains.track.TrackBlock;
import com.simibubi.create.content.trains.track.TrackShape;
import java.nio.file.Path;
import java.util.UUID;
import net.chemicreate.platformdoors.PlatformDoors;
import net.minecraft.client.Minecraft;
import net.minecraft.client.Screenshot;
import net.minecraft.client.gui.screens.TitleScreen;
import net.chemicreate.platformdoors.stock.HardSeatBlock;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.block.state.properties.DoorHingeSide;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.Difficulty;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.common.NeoForge;

/**
 * Dev-only visual check, active only with -Dplatform_doors.shot=OUTPUT_DIR. Builds a flat world, lays a straight track,
 * places and assembles trains/df4b_yw22c at a station, writes side / bogey / interior PNGs and quits.
 * -Dplatform_doors.makeWorld=NAME instead builds the delivery world NAME (track, station, platform, the unassembled
 * df4b_yw22c blocks), saves and quits; -Dplatform_doors.openWorld=NAME (with .shot) opens it, assembles and takes the shots.
 */
final class DevShot {
    private static final BlockPos BASE = new BlockPos(-1, -59, 23);
    private static final String MAKE = System.getProperty("platform_doors.makeWorld");
    private static final String OPEN = System.getProperty("platform_doors.openWorld");
    /** With -Dplatform_doors.loco=1 only the locomotive reference shots are taken (3/4 front, side, cab, front, far, bogies, low 3/4, top, high 3/4). */
    private static final boolean LOCO = System.getProperty("platform_doors.loco") != null;
    /** With -Dplatform_doors.yz22=1 the YZ22 seat coach alone (trains/yz22) is placed and shot: side, aisle, a bay, the end, the lettering. */
    private static final boolean YZ22 = System.getProperty("platform_doors.yz22") != null;
    /** Station target track: the first bogey of the DF4B is in cell 5 since 1.15.0 (the lone YZ22's in cell 3). */
    private static final BlockPos TARGET = BASE.offset(2, -1, YZ22 ? 2 : 4);
    private static final String TRAIN = YZ22 ? "trains/yz22" : MAKE != null ? "trains/df4b_yw22c_yz22" : "trains/df4b_yw22c";
    private static int tick = -1, wait;
    private static boolean created;

    static void register() {
        NeoForge.EVENT_BUS.addListener(ClientTickEvent.Post.class, e -> tick(Minecraft.getInstance()));
    }

    private static void tick(Minecraft mc) {
        if (mc.level == null || mc.player == null || mc.getSingleplayerServer() == null) {
            if (mc.screen instanceof TitleScreen && !created && ++wait > 60) {
                created = true;
                if (OPEN != null) {
                    mc.createWorldOpenFlows().openWorld(OPEN, () -> { });
                    return;
                }
                mc.createWorldOpenFlows().createFreshLevel(MAKE != null ? MAKE : "devshot" + System.currentTimeMillis(),
                    new LevelSettings(MAKE != null ? MAKE : "devshot", GameType.CREATIVE, false, Difficulty.PEACEFUL, true,
                        new net.minecraft.world.level.GameRules(), WorldDataConfiguration.DEFAULT),
                    WorldOptions.defaultWithRandomSeed(), reg -> reg.registryOrThrow(net.minecraft.core.registries.Registries.WORLD_PRESET).getHolderOrThrow(WorldPresets.FLAT).value().createWorldDimensions(), mc.screen);
            }
            return;
        }
        tick++;
        var server = mc.getSingleplayerServer();
        mc.options.hideGui = true;
        if (MAKE != null) {
            switch (tick) {
                case 100 -> server.execute(() -> makeWorld(server));
                case 260 -> server.execute(() -> command(server, "save-all flush"));
                case 300 -> mc.stop();
                default -> { }
            }
            return;
        }
        if (OPEN != null) {
            worldTick(mc, server);
            return;
        }
        if (LOCO) {
            switch (tick) {
                case 1 -> org.lwjgl.glfw.GLFW.glfwSetWindowSize(mc.getWindow().getWindow(), 1600, 960);
                case 100 -> server.execute(() -> setup(server));
                case 200 -> server.execute(() -> assemble(server, true));
                case 280 -> cam(server, 9.5, -56.4, 19.0, 35, 3);
                case 340 -> shot(mc, "df4_34.png");
                case 350 -> cam(server, -12, -57.0, 35.0, -90, 1);
                case 410 -> shot(mc, "df4_side.png");
                case 420 -> cam(server, 1.5, -57.2, 27.5, 180, 12);
                case 480 -> shot(mc, "df4_cab.png");
                case 490 -> cam(server, 1.5, -58.8, 14.5, 0, 1);
                case 550 -> shot(mc, "df4_front.png");
                case 560 -> cam(server, 14, -54.0, 5, 28, 6);
                case 620 -> shot(mc, "df4_far.png");
                case 640 -> cam(server, -3.0, -60.6, 25.5, -56, -4);
                case 700 -> shot(mc, "df4_bogie.png");
                case 710 -> cam(server, -3.2, -60.5, 28.5, -90, -2);
                case 770 -> shot(mc, "df4_bogie2.png");
                case 780 -> look(server, 4.3, -61.4, 17.7, 2.0, -59.4, 23); // low front 3/4, like the reference photo
                case 840 -> shot(mc, "df4_34low.png");
                case 850 -> cam(server, 1.5, -47, 27, 180, 90); // straight down over the nose, front at the top
                case 910 -> shot(mc, "df4_top.png");
                case 920 -> look(server, 5.2, -56.2, 17.0, 1.5, -59.0, 22.0); // high 3/4 from above the front
                case 980 -> shot(mc, "df4_high34.png");
                case 990 -> look(server, 5.6, -60.9, 17.8, 3.4, -60.3, 20.4); // close-up of the east nose corner
                case 1050 -> shot(mc, "df4_corner_e.png");
                case 1060 -> look(server, -0.6, -60.9, 17.8, 1.6, -60.3, 20.4); // and the west one
                case 1120 -> shot(mc, "df4_corner_w.png");
                case 1130 -> look(server, -0.9, -59.4, 21.0, 0.5, -58.9, 24.0); // matches df4_bulge_ref.jpg (camera ~5.5 blocks from the nose, 30 deg west)
                case 1190 -> shot(mc, "df4_bulge.png");
                case 1340 -> look(server, 3.0, -59.9, 20.6, 1.5, -58.9, 24.0); // matches df4_front_ref.png (low, 20 deg east)
                case 1400 -> shot(mc, "df4_front_ref.png");
                case 1410 -> look(server, -1.2, -59.7, 19.6, 1.5, -58.7, 27.0); // matches df4_front_ref2.jpg (low, 25 deg west)
                case 1440 -> shot(mc, "df4_front_ref2_0.png");
                case 1470 -> look(server, -2.0, -60.4, 19.0, 1.5, -58.6, 27.0);
                case 1500 -> shot(mc, "df4_front_ref2_1.png");
                case 1530 -> look(server, -0.3, -60.4, 21.8, 1.5, -58.6, 27.0);
                case 1560 -> shot(mc, "df4_front_ref2_2.png");
                case 1565 -> look(server, 6.0, -50.5, 33.0, 1.5, -54.5, 38.5); // hood roof: walkway and the cooling fan covers
                case 1600 -> shot(mc, "df4_roof.png");
                case 1605 -> server.execute(() -> stationDoors(server, DoorControl.ALL));
                case 1610 -> look(server, 6.5, -56.5, 22.0, 3.5, -58.0, 25.5); // the east cab door opened at the station
                case 1680 -> shot(mc, "df4_door_open.png");
                case 1690 -> cam(server, 3.0, -53.0, 25.5, 0, 90);
                case 1750 -> shot(mc, "df4_door_top.png");
                case 1760 -> mc.stop();
                default -> { }
            }
            return;
        }
        if (YZ22) {   // the coach stands at BASE (world x 0..2, z 23..50): floor top y -58.25, aisle x 1.5
            switch (tick) {
                case 1 -> org.lwjgl.glfw.GLFW.glfwSetWindowSize(mc.getWindow().getWindow(), 1600, 900);
                case 100 -> server.execute(() -> setup(server));
                case 200 -> server.execute(() -> assemble(server, true));
                case 280 -> cam(server, -24, -55.5, 37, -90, 3);
                case 340 -> shot(mc, "yz22_side.png");
                case 350 -> cam(server, 1.5, -58.25, 25.2, 0, 2);
                case 410 -> shot(mc, "yz22_aisle.png");
                case 420 -> cam(server, 1.5, -58.45, 33.0, 90, 14);
                case 480 -> shot(mc, "yz22_bay_west.png");
                case 490 -> cam(server, 1.5, -58.45, 33.0, -90, 14);
                case 550 -> shot(mc, "yz22_bay_east.png");
                case 560 -> cam(server, 1.5, -58.25, 49.0, 180, 2);
                case 620 -> shot(mc, "yz22_aisle_back.png");
                case 630 -> cam(server, -9, -57.2, 56, -148, 8);
                case 690 -> shot(mc, "yz22_end.png");
                case 700 -> cam(server, -6, -56.6, 28, -90, 0);
                case 760 -> shot(mc, "yz22_lettering.png");
                case 770 -> cam(server, 4.5, -57.8, 32.0, 120, 22);
                case 830 -> shot(mc, "yz22_bay_close.png");
                case 840 -> mc.stop();
                default -> { }
            }
            return;
        }
        switch (tick) {
            case 1 -> org.lwjgl.glfw.GLFW.glfwSetWindowSize(mc.getWindow().getWindow(), 1200, 720);
            case 100 -> server.execute(() -> setup(server));
            case 200 -> server.execute(() -> assemble(server, true));
            case 280 -> cam(server, -17.5, -55.5, 62, -90, 3);
            case 340 -> shot(mc, "train_side.png");
            case 350 -> cam(server, -7, -58, 62, -90, 8);
            case 410 -> shot(mc, "train_side_close.png");
            case 420 -> cam(server, 2.5, -58.3, 50.5, 0, -8);
            case 480 -> shot(mc, "train_inside.png");
            case 490 -> cam(server, 2.5, -58.3, 72.5, 180, 0);
            case 550 -> shot(mc, "train_inside2.png");
            case 560 -> cam(server, -12, -52, 62, -90, 25);
            case 565 -> shot(mc, "train_high.png");
            case 570 -> cam(server, -12, -55, 85, -145, 6);
            case 630 -> shot(mc, "yw22c-exterior.png");
            case 640 -> cam(server, -12, -55.2, 19, -44, 8);
            case 700 -> shot(mc, "df4b-exterior.png");
            case 710 -> cam(server, 1.5, -56.9, 27.5, 180, 12);
            case 770 -> shot(mc, "df4b-desk.png");
            case 780 -> cam(server, 2.5, -58.3, 55.5, 0, 3);
            case 840 -> shot(mc, "yw22c-berths.png");
            case 850 -> { server.execute(() -> doorSetup(server)); cam(server, 10.5, -60.7, 37.0, 0, 0); }
            case 890 -> shot(mc, "door_front.png");
            case 895 -> cam(server, 12.2, -60.6, 37.6, 30, 0);
            case 935 -> shot(mc, "door_closed.png");
            case 936 -> server.execute(() -> toggleDoor(server));
            case 938 -> shot(mc, "door_swing1.png");
            case 940 -> shot(mc, "door_swing2.png");
            case 942 -> shot(mc, "door_swing3.png");
            case 975 -> shot(mc, "door_open.png");
            case 976 -> cam(server, 8.8, -60.6, 42.9, -140, 0);
            case 1000 -> shot(mc, "door_open_back.png");
            case 1005 -> cam(server, -4.4, -56.6, 49.5, -90, 4);
            case 1060 -> shot(mc, "train_door_closed.png");
            case 1061 -> server.execute(() -> stationDoors(server, DoorControl.ALL));
            case 1068 -> shot(mc, "train_door_swing1.png");
            case 1071 -> shot(mc, "train_door_swing2.png");
            case 1074 -> shot(mc, "train_door_swing3.png");
            case 1100 -> shot(mc, "train_door_open.png");
            case 1105 -> cam(server, -5.6, -56.6, 44.5, -58, 6);
            case 1165 -> shot(mc, "train_doors_side.png");
            case 1175 -> server.execute(() -> seatSetup(server));
            case 1176 -> cam(server, 101.5, SEAT_Y + 1.7, 100.5, 0, 6);
            case 1236 -> shot(mc, "seat_aisle.png");
            case 1237 -> cam(server, 101.4, SEAT_Y + 1.3, 107.8, -35, 18);
            case 1280 -> shot(mc, "seat_closeup.png");
            case 1281 -> cam(server, 96, SEAT_Y + 4, 106, -75, 30);
            case 1320 -> shot(mc, "seat_high.png");
            case 1330 -> cam(server, -12, -56.2, 57.5, -90, 0);
            case 1380 -> shot(mc, "win_side.png");
            case 1381 -> cam(server, -4.2, -56.6, 56.5, -90, 0);
            case 1430 -> shot(mc, "win_close.png");
            case 1431 -> cam(server, -3.6, -52.3, 79.6, -130, 9);
            case 1480 -> shot(mc, "roof_end.png");
            case 1481 -> cam(server, -4.2, -52.4, 19.4, -49, 12);
            case 1530 -> shot(mc, "roof_end_df4.png");
            case 1540 -> server.execute(() -> newBlocks(server));
            case 1541 -> cam(server, 194.5, -58.6, 203.5, -90, 6);
            case 1600 -> shot(mc, "c_new.png");
            case 1610 -> cam(server, -5, -57.6, 81.2, -150, 6);
            case 1670 -> shot(mc, "c_end.png");
            case 1680 -> cam(server, -3.0, -57.0, 47.5, -90, 6);
            case 1740 -> shot(mc, "coupling_side.png");
            case 1750 -> cam(server, -1.5, -55.4, 52.5, -150, 22);
            case 1810 -> shot(mc, "coupling_high.png");
            case 1820 -> cam(server, -2.0, -57.2, 72.0, -25, 8);
            case 1880 -> shot(mc, "c_door.png");
            // 1.15 coach details: bogie and underframe from the side, gangway door and bellows from inside, ceiling and berths.
            case 1890 -> cam(server, -6, -59.2, 51.5, -90, -2);
            case 1950 -> shot(mc, "coach_bogie.png");
            case 1960 -> cam(server, 1.5, -58.3, 53.5, 180, -3);
            case 2020 -> shot(mc, "coach_gangway_inside.png");
            case 2030 -> cam(server, 2.5, -58.3, 60.5, 0, -25);
            case 2090 -> shot(mc, "coach_ceiling.png");
            case 2100 -> cam(server, -4.5, -57.4, 49.5, -120, 10);
            case 2160 -> shot(mc, "coach_vestibule_side.png");
            case 2170 -> mc.stop();
            default -> { }
        }
    }

    /** The delivery world: straight track, a Create station on it, a platform, and the unassembled DF4B + YW22C + YZ22 blocks. */
    private static void makeWorld(net.minecraft.server.MinecraftServer server) {
        var level = server.overworld();
        for (var rule : new String[] {"doDaylightCycle", "doWeatherCycle", "doMobSpawning"}) command(server, "gamerule " + rule + " false");
        command(server, "difficulty peaceful");
        command(server, "time set 6000");
        command(server, "weather clear");
        trackAndStation(server);
        loop(level);
        // Platform beside the train: blocks BASE.y-1..BASE.y, top at BASE.y + 1, 4px above the coach floor (BASE.y + 12px); one
        // block lower than before. The station sits in a pit at its edge.
        var stone = net.minecraft.world.level.block.Blocks.SMOOTH_STONE.defaultBlockState();
        var line = net.minecraft.world.level.block.Blocks.YELLOW_CONCRETE.defaultBlockState();
        var stationPos = TARGET.east(3);
        for (int x = stationPos.getX(); x <= stationPos.getX() + 4; x++)
            for (int z = 18; z <= 106; z++)
                for (int y = BASE.getY() - 1; y <= BASE.getY(); y++) {
                    var pos = new BlockPos(x, y, z);
                    if (pos.equals(stationPos) || x == stationPos.getX() && z == stationPos.getZ() && y > stationPos.getY()) continue;
                    level.setBlockAndUpdate(pos, x == stationPos.getX() && y == BASE.getY() ? line : stone);
                }
        var template = level.getStructureManager().getOrCreate(
            ResourceLocation.fromNamespaceAndPath(PlatformDoors.MOD_ID, TRAIN));
        template.placeInWorld(level, BASE, BASE, new StructurePlaceSettings().addProcessor(SchematicProcessor.INSTANCE)
            .setIgnoreEntities(false), level.random, 2);
        command(server, "setworldspawn -6 -60 40");
        command(server, "gamemode creative @p");
        command(server, "tp @p -6.5 -60 40.5 -90 4");
    }

    /**
     * Closes the station's straight (x = BASE.x + 2, z 0..119) into a loop: a parallel straight 40 blocks west, short cross
     * straights at z -15 and 134, and four 90-degree Create curves of radius 15 between them.
     */
    private static void loop(net.minecraft.server.level.ServerLevel level) {
        int y = BASE.getY() - 1, e = BASE.getX() + 2, w = e - 40, s = 0, n = 119, r = 15;
        for (int z = s; z <= n; z++) track(level, new BlockPos(w, y, z), TrackShape.ZO);
        for (int x = w + r; x <= e - r; x++) {
            track(level, new BlockPos(x, y, s - r), TrackShape.XO);
            track(level, new BlockPos(x, y, n + r), TrackShape.XO);
        }
        var px = new net.minecraft.world.phys.Vec3(1, 0, 0); var pz = new net.minecraft.world.phys.Vec3(0, 0, 1);
        curve(level, new BlockPos(e, y, n), pz, new BlockPos(e - r, y, n + r), px);
        curve(level, new BlockPos(w + r, y, n + r), px.reverse(), new BlockPos(w, y, n), pz);
        curve(level, new BlockPos(w, y, s), pz.reverse(), new BlockPos(w + r, y, s - r), px.reverse());
        curve(level, new BlockPos(e - r, y, s - r), px, new BlockPos(e, y, s), pz.reverse());
    }

    private static void track(net.minecraft.server.level.ServerLevel level, BlockPos pos, TrackShape shape) {
        level.setBlockAndUpdate(pos, AllBlocks.TRACK.getDefaultState().setValue(TrackBlock.SHAPE, shape));
    }

    /** A Create curve between two straight track ends, as TrackPlacement builds it; each axis points from its end into the curve. */
    private static void curve(net.minecraft.server.level.ServerLevel level, BlockPos a, net.minecraft.world.phys.Vec3 axisA,
                              BlockPos b, net.minecraft.world.phys.Vec3 axisB) {
        for (var pos : new BlockPos[] {a, b})
            level.setBlock(pos, level.getBlockState(pos).setValue(TrackBlock.HAS_BE, true), 3);
        var up = new net.minecraft.world.phys.Vec3(0, 1, 0);
        var bc = new com.simibubi.create.content.trains.track.BezierConnection(net.createmod.catnip.data.Couple.create(a, b),
            net.createmod.catnip.data.Couple.create(net.minecraft.world.phys.Vec3.atBottomCenterOf(a).add(axisA.scale(.5)),
                net.minecraft.world.phys.Vec3.atBottomCenterOf(b).add(axisB.scale(.5))),
            net.createmod.catnip.data.Couple.create(axisA, axisB), net.createmod.catnip.data.Couple.create(up, up), true, false,
            com.simibubi.create.content.trains.track.TrackMaterial.ANDESITE);
        ((com.simibubi.create.content.trains.track.TrackBlockEntity) level.getBlockEntity(a)).addConnection(bc);
        ((com.simibubi.create.content.trains.track.TrackBlockEntity) level.getBlockEntity(b)).addConnection(bc.secondary());
        for (var pos : new BlockPos[] {a, b})
            com.simibubi.create.content.trains.track.TrackPropagator.onRailAdded(level, pos, level.getBlockState(pos));
    }

    /** Opened delivery world: show the loaded blocks, assemble at the station like a player would, and take the shots. */
    private static void worldTick(Minecraft mc, net.minecraft.server.MinecraftServer server) {
        switch (tick) {
            case 1 -> org.lwjgl.glfw.GLFW.glfwSetWindowSize(mc.getWindow().getWindow(), 1200, 720);
            case 20 -> { command(server, "gamemode spectator @p"); cam(server, 2.5, -58.3, 55.5, 0, 25); }
            case 70 -> shot(mc, "inside_before.png");
            case 80 -> cam(server, -17.5, -55.5, 62, -90, 3);
            case 140 -> shot(mc, "world_before.png");
            case 150 -> server.execute(() -> assemble(server, false));
            case 230 -> cam(server, -17.5, -55.5, 62, -90, 3);
            case 290 -> shot(mc, "coach_side.png");
            case 300 -> cam(server, 2.5, -58.3, 50.5, 0, -8);
            case 360 -> shot(mc, "coach_inside.png");
            case 370 -> cam(server, 2.5, -58.3, 72.5, 180, 0);
            case 430 -> shot(mc, "coach_inside2.png");
            case 440 -> cam(server, 11, -55.5, 62, 90, 3);
            case 500 -> shot(mc, "coach_platform.png");
            case 510 -> cam(server, -9, -57.5, 81, -150, 8);
            case 570 -> shot(mc, "coach_end.png");
            case 580 -> cam(server, -5.5, -59.0, 51.5, -90, 6);
            case 640 -> shot(mc, "coach_underframe.png");
            case 650 -> cam(server, 2.5, -58.3, 82.5, 0, 10);
            case 710 -> shot(mc, "yz22_inside.png");
            case 720 -> cam(server, 1.5, -58.0, 48.5, 135, 45);
            case 780 -> shot(mc, "vestibule.png");
            case 790 -> {
                System.out.println("[DEVSHOT] track graphs: " + com.simibubi.create.Create.RAILWAYS.trackNetworks.values().stream()
                    .map(g -> g.getNodes().size() + " nodes").toList());
                cam(server, -19, 75, 60, 0, 90);
            }
            case 870 -> shot(mc, "loop_top.png");
            case 880 -> mc.stop();
            default -> { }
        }
    }

    private static void command(net.minecraft.server.MinecraftServer server, String text) {
        server.getCommands().performPrefixedCommand(server.createCommandSourceStack().withSuppressedOutput(), text);
    }

    private static void cam(net.minecraft.server.MinecraftServer server, double x, double y, double z, float yaw, float pitch) {
        server.execute(() -> command(server, "tp @p %s %s %s %s %s".formatted(x, y, z, yaw, pitch)));
    }

    private static void look(net.minecraft.server.MinecraftServer server, double x, double y, double z, double tx, double ty, double tz) {
        server.execute(() -> command(server, "tp @p %s %s %s facing %s %s %s".formatted(x, y, z, tx, ty, tz)));
    }

    private static void shot(Minecraft mc, String name) {
        var dir = Path.of(System.getProperty("platform_doors.shot"));
        try (var image = Screenshot.takeScreenshot(mc.getMainRenderTarget())) {
            java.nio.file.Files.createDirectories(dir);
            image.writeToFile(dir.resolve(name));
        } catch (Exception ex) {
            ex.printStackTrace();
        }
    }

    private static void setup(net.minecraft.server.MinecraftServer server) {
        command(server, "gamerule doDaylightCycle false");
        command(server, "gamerule doWeatherCycle false");
        command(server, "time set 6000");
        command(server, "weather clear");
        command(server, "gamemode spectator @p");
        trackAndStation(server);
    }

    private static void trackAndStation(net.minecraft.server.MinecraftServer server) {
        var level = server.overworld();
        var target = TARGET;
        for (int z = 0; z < 120; z++)
            level.setBlockAndUpdate(new BlockPos(BASE.getX() + 2, BASE.getY() - 1, z),
                AllBlocks.TRACK.getDefaultState().setValue(TrackBlock.SHAPE, TrackShape.ZO));
        var stationPos = target.east(3);
        level.setBlockAndUpdate(stationPos, AllBlocks.TRACK_STATION.getDefaultState());
        var station = (StationBlockEntity) level.getBlockEntity(stationPos);
        var binding = new CompoundTag();
        binding.put("TargetTrack", NbtUtils.writeBlockPos(target.subtract(stationPos)));
        binding.putBoolean("TargetDirection", true);
        station.edgePoint.read(binding, level.registryAccess(), false);
    }

    private static final int SEAT_Y = -60;

    /** A 3-wide car section on the plain ground at x 100..102: deck, windowed walls, roof, three bays of seats. */
    private static void seatSetup(net.minecraft.server.MinecraftServer server) {
        var level = server.overworld();
        var seat = PlatformDoors.HARD_SEAT.get().defaultBlockState();
        for (int z = 100; z < 116; z++) {
            for (int x = 100; x <= 102; x++) {
                level.setBlockAndUpdate(new BlockPos(x, SEAT_Y - 1, z), net.minecraft.world.level.block.Blocks.GRAY_CONCRETE.defaultBlockState());
            }
            // Walls stand in the cells outside the floor; ground-level seats are in the lowest cell, so the walls start above.
            for (int x : new int[] {99, 103}) {
                boolean west = x == 99;
                part(level, x, SEAT_Y - 1, z, "yw22c_side", west ? Direction.WEST : Direction.EAST);
                level.setBlockAndUpdate(new BlockPos(x, SEAT_Y - 1, z), level.getBlockState(new BlockPos(x, SEAT_Y - 1, z))
                    .setValue(net.chemicreate.platformdoors.stock.SkirtedStockPartBlock.SKIRT, true));
                for (int y = SEAT_Y + 1; y <= SEAT_Y + 2; y++)
                    part(level, x, y, z, (z % 2 == 0) == west ? "yw22c_window_left" : "yw22c_window_right",
                        west ? Direction.WEST : Direction.EAST);
            }
            for (int x : new int[] {100, 102})
                part(level, x, SEAT_Y + 3, z, "yw22c_eave", x == 100 ? Direction.WEST : Direction.EAST);
            part(level, 101, SEAT_Y + 3, z, "yw22c_roof", Direction.NORTH);
            for (int x : new int[] {99, 103}) level.setBlockAndUpdate(new BlockPos(x, SEAT_Y, z), net.minecraft.world.level.block.Blocks.GREEN_CONCRETE.defaultBlockState());
        }
        // Bays: a south-facing bench at z faces the north-facing one at z + 2; the next bay's backs touch at z + 2 / z + 3.
        for (int z = 102; z < 114; z += 3) {
            for (int x : new int[] {100, 102}) {
                boolean rightSide = x == 100; // the wall is on the passenger's left when facing south at x 100
                level.setBlockAndUpdate(new BlockPos(x, SEAT_Y, z), seat.setValue(HardSeatBlock.FACING, Direction.SOUTH)
                    .setValue(HardSeatBlock.AISLE, rightSide ? DoorHingeSide.LEFT : DoorHingeSide.RIGHT));
                level.setBlockAndUpdate(new BlockPos(x, SEAT_Y, z + 2), seat.setValue(HardSeatBlock.FACING, Direction.NORTH)
                    .setValue(HardSeatBlock.AISLE, rightSide ? DoorHingeSide.RIGHT : DoorHingeSide.LEFT));
            }
        }
        command(server, "time set 6000");
        command(server, "gamemode spectator @p");
    }

    private static void part(net.minecraft.server.level.ServerLevel level, int x, int y, int z, String id, Direction facing) {
        var block = net.minecraft.core.registries.BuiltInRegistries.BLOCK.get(ResourceLocation.fromNamespaceAndPath(PlatformDoors.MOD_ID, id));
        level.setBlockAndUpdate(new BlockPos(x, y, z), block.defaultBlockState().setValue(net.minecraft.world.level.block.HorizontalDirectionalBlock.FACING, facing));
    }

    /** Stone wall at x 200 with the two new side blocks placed against its west face. */
    private static void newBlocks(net.minecraft.server.MinecraftServer server) {
        var level = server.overworld();
        for (int z = 199; z <= 207; z++)
            for (int y = -60; y <= -57; y++) level.setBlockAndUpdate(new BlockPos(200, y, z), net.minecraft.world.level.block.Blocks.STONE_BRICKS.defaultBlockState());
        part(level, 199, -60, 201, "yw22c_lower_side_plate", Direction.WEST);
        part(level, 199, -59, 201, "yw22c_lower_side_plate", Direction.WEST);
        level.setBlockAndUpdate(new BlockPos(199, -59, 201), level.getBlockState(new BlockPos(199, -59, 201))
            .setValue(net.minecraft.world.level.block.state.properties.BlockStateProperties.HALF, net.minecraft.world.level.block.state.properties.Half.TOP));
        part(level, 199, -60, 203, "yw22c_upper_side", Direction.WEST);
        part(level, 199, -59, 203, "yw22c_upper_side", Direction.WEST);
        part(level, 199, -60, 205, "yw22c_side", Direction.WEST);
    }

    private static final BlockPos DOOR = new BlockPos(10, -60, 40);

    private static void doorSetup(net.minecraft.server.MinecraftServer server) {
        var level = server.overworld();
        var door = PlatformDoors.SWING_DOOR.get().defaultBlockState()
            .setValue(net.minecraft.world.level.block.DoorBlock.FACING, net.minecraft.core.Direction.SOUTH);
        level.setBlockAndUpdate(DOOR, door);
        level.setBlockAndUpdate(DOOR.above(), door.setValue(net.minecraft.world.level.block.DoorBlock.HALF,
            net.minecraft.world.level.block.state.properties.DoubleBlockHalf.UPPER));
    }

    private static void toggleDoor(net.minecraft.server.MinecraftServer server) {
        var level = server.overworld();
        PlatformDoors.SWING_DOOR.get().setOpen(null, level, level.getBlockState(DOOR), DOOR, true);
    }

    private static void stationDoors(net.minecraft.server.MinecraftServer server, DoorControl mode) {
        var station = (StationBlockEntity) server.overworld().getBlockEntity(TARGET.east(3));
        station.getBehaviour(DoorControlBehaviour.TYPE).set(mode);
    }

    private static void assemble(net.minecraft.server.MinecraftServer server, boolean place) {
        var level = server.overworld();
        var station = (StationBlockEntity) level.getBlockEntity(TARGET.east(3));
        station.enterAssemblyMode(null);
        if (place) {
            var template = level.getStructureManager().getOrCreate(
                ResourceLocation.fromNamespaceAndPath(PlatformDoors.MOD_ID, TRAIN));
            template.placeInWorld(level, BASE, BASE, new StructurePlaceSettings().addProcessor(SchematicProcessor.INSTANCE)
                .setIgnoreEntities(false), level.random, 2);
        }
        station.assemble(UUID.randomUUID());
        var train = station.getStation().getPresentTrain();
        System.out.println("[DEVSHOT] assembled train: " + (train == null ? "none" : train.carriages.size() + " carriages, doubleEnded " + train.doubleEnded));
        station.exitAssemblyMode();
        stationDoors(server, DoorControl.NONE); // doors stay shut until the shot sequence releases them
    }

    private DevShot() { }
}
