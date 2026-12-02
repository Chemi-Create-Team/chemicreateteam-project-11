package net.chemicreate.platformdoors.gametest;

import com.google.gson.JsonParser;
import com.simibubi.create.api.behaviour.movement.MovementBehaviour;
import com.simibubi.create.content.contraptions.actors.seat.SeatBlock;
import com.simibubi.create.content.contraptions.actors.seat.SeatEntity;
import com.simibubi.create.content.contraptions.actors.seat.SeatMovementBehaviour;
import com.simibubi.create.content.contraptions.bearing.BearingContraption;
import java.io.InputStreamReader;
import net.chemicreate.platformdoors.PlatformDoors;
import net.chemicreate.platformdoors.stock.HardSeatBlock;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.DyeColor;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.properties.DoorHingeSide;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

@GameTestHolder(PlatformDoors.MOD_ID)
@PrefixGameTestTemplate(false)
public final class HardSeatGameTests {
    private static double[] extentX(String side) throws Exception {
        try (var in = HardSeatBlock.class.getResourceAsStream("/assets/platform_doors/models/block/hard_seat_" + side + ".json")) {
            double min = 99, max = -99;
            for (var element : JsonParser.parseReader(new InputStreamReader(in)).getAsJsonObject().getAsJsonArray("elements")) {
                var from = element.getAsJsonObject().getAsJsonArray("from"); var to = element.getAsJsonObject().getAsJsonArray("to");
                min = Math.min(min, from.get(0).getAsDouble()); max = Math.max(max, to.get(0).getAsDouble());
            }
            return new double[] {min, max};
        }
    }

    @GameTest(template = "test_empty", timeoutTicks = 10)
    public static void seatsInTheOuterColumnsLeaveATenPixelAisle(GameTestHelper h) throws Exception {
        var right = extentX("right"); // column 0: wall face at 1.5 px, aisle end 3 px into the middle column
        var left = extentX("left");   // column 2, mirrored
        h.assertTrue(right[0] == 1.5 && right[1] == 19, "Left column seat spans 1.5..19 px, found " + right[0] + ".." + right[1]);
        double gap = (32 + left[0]) - (0 + right[1]);
        h.assertTrue(gap == 10 && gap == HardSeatBlock.AISLE_WIDTH, "The aisle between the seats is 10 px, found " + gap);
        h.assertTrue(left[0] + right[1] == 16 && left[1] + right[0] == 16, "The two models mirror each other");
        h.succeed();
    }

    @GameTest(template = "test_empty", timeoutTicks = 10)
    public static void legsReachTheCoachFloorFourPixelsBelowTheCell(GameTestHelper h) throws Exception {
        // The 22-series coach floor top is 12 px above the bogey row base, the seat's cell (row 1) starts at 16 px.
        for (var side : new String[] {"right", "left"}) {
            try (var in = HardSeatBlock.class.getResourceAsStream("/assets/platform_doors/models/block/hard_seat_" + side + ".json")) {
                double low = 99;
                for (var element : JsonParser.parseReader(new InputStreamReader(in)).getAsJsonObject().getAsJsonArray("elements"))
                    low = Math.min(low, element.getAsJsonObject().getAsJsonArray("from").get(1).getAsDouble());
                h.assertTrue(low == -4, "The " + side + " model's legs end 4 px below the block, found " + low);
            }
        }
        h.succeed();
    }

    @GameTest(template = "test_empty", timeoutTicks = 20)
    public static void theAisleSideFollowsTheClickedHalf(GameTestHelper h) {
        var player = h.makeMockPlayer(GameType.SURVIVAL);
        player.setYRot(0); // faces south, so the passenger's right hand is west
        for (int i = 0; i < 2; i++) {
            var pos = new BlockPos(1 + 2 * i, 2, 3);
            h.setBlock(pos.below(), Blocks.SMOOTH_STONE);
            var floor = h.absolutePos(pos.below());
            player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(PlatformDoors.HARD_SEAT_ITEM.get()));
            double x = i == 0 ? .2 : .8; // west half, then east half
            h.useBlock(pos.below(), player, new BlockHitResult(new Vec3(floor.getX() + x, floor.getY() + 1, floor.getZ() + .5), Direction.UP, floor, false));
            var state = h.getBlockState(pos);
            h.assertTrue(state.is(PlatformDoors.HARD_SEAT.get()) && state.getValue(HardSeatBlock.FACING) == Direction.SOUTH, "Placed facing the player");
            h.assertTrue(state.getValue(HardSeatBlock.AISLE) == (i == 0 ? DoorHingeSide.RIGHT : DoorHingeSide.LEFT), "Aisle on the clicked half, side " + i);
            var shape = state.getShape(h.getLevel(), h.absolutePos(pos)).bounds();
            h.assertTrue(shape.minX >= 0 && shape.maxX <= 1 && shape.minZ >= 0 && shape.maxZ <= 1 && shape.maxY == 1.5, "Shape stays inside the block, back 24 px tall");
        }
        h.succeed();
    }

    @GameTest(template = "test_empty", timeoutTicks = 40)
    public static void sittingUsesCreateSeatEntityAndIgnoresDye(GameTestHelper h) {
        var pos = new BlockPos(1, 2, 1);
        h.setBlock(pos, PlatformDoors.HARD_SEAT.get().defaultBlockState());
        h.assertTrue(PlatformDoors.HARD_SEAT.get() instanceof SeatBlock && PlatformDoors.HARD_SEAT.get().getColor() == DyeColor.BLUE, "A blue Create SeatBlock");
        var player = h.makeMockPlayer(GameType.SURVIVAL);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Items.LIME_DYE));
        h.useBlock(pos, player);
        h.assertBlockPresent(PlatformDoors.HARD_SEAT.get(), pos);
        var box = new AABB(h.absolutePos(pos)).inflate(.5);
        h.assertTrue(!h.getLevel().getEntitiesOfClass(SeatEntity.class, box).isEmpty() && player.getVehicle() instanceof SeatEntity,
            "Right click seats the player on a Create SeatEntity, dye does not recolour");
        h.succeed();
    }

    @GameTest(template = "test_empty", timeoutTicks = 20)
    public static void aContraptionTreatsTheHardSeatAsASeat(GameTestHelper h) throws Exception {
        h.assertTrue(MovementBehaviour.REGISTRY.get(PlatformDoors.HARD_SEAT.get()) instanceof SeatMovementBehaviour, "Create's seat movement behaviour is registered");
        var pos = new BlockPos(1, 2, 1);
        h.setBlock(pos, PlatformDoors.HARD_SEAT.get().defaultBlockState());
        var contraption = new BearingContraption(false, Direction.UP);
        contraption.assemble(h.getLevel(), h.absolutePos(pos.below()));
        h.setBlock(pos.east(4), com.simibubi.create.AllBlocks.SEATS.get(DyeColor.BLUE).get());
        var reference = new BearingContraption(false, Direction.UP);
        reference.assemble(h.getLevel(), h.absolutePos(pos.east(4).below()));
        // Exactly one seat on each side: equal counts alone would also pass if neither seat were recognised.
        h.assertTrue(contraption.getSeats().size() == 1 && reference.getSeats().size() == 1 && contraption.getBlocks().size() == 1,
            "The contraption lists the seat like Create's own: " + contraption.getSeats().size() + " vs " + reference.getSeats().size()
            + ", blocks " + contraption.getBlocks().size());
        h.succeed();
    }
}
