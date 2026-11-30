package net.chemicreate.platformdoors.gametest;

import com.simibubi.create.AllItems;
import net.chemicreate.platformdoors.PlatformDoors;
import net.chemicreate.platformdoors.block.PlatformDoorBlock;
import net.chemicreate.platformdoors.block.PlatformDoorBlockEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

@GameTestHolder(PlatformDoors.MOD_ID)
@PrefixGameTestTemplate(false)
public class PlatformDoorGameTests {
    private static void place(GameTestHelper h, BlockPos pos, PlatformDoorBlock block, Player player) {
        h.setBlock(pos.below(), Blocks.SMOOTH_STONE);
        var floor = h.absolutePos(pos.below());
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(block));
        h.useBlock(pos.below(), player, new BlockHitResult(Vec3.atBottomCenterOf(floor.above()), Direction.UP, floor, false));
        h.assertBlockPresent(block, pos);
        h.assertBlockPresent(block, pos.above());
    }

    @GameTest(template = "test_empty", timeoutTicks = 100)
    public static void aPoweredPocketOpensBothLeavesAndClosesOnPowerLoss(GameTestHelper h) {
        var player = h.makeMockPlayer(GameType.SURVIVAL);
        var pocket = new BlockPos(1, 2, 3);
        var left = pocket.east();
        var right = left.east();
        place(h, pocket, PlatformDoors.HALF_POCKET.get(), player);
        place(h, left, PlatformDoors.HALF_DOOR.get(), player);
        place(h, right, PlatformDoors.HALF_DOOR.get(), player);
        place(h, right.east(), PlatformDoors.HALF_POCKET.get(), player);
        h.assertTrue(h.getBlockState(left.above()).getValue(PlatformDoorBlock.HALF) == DoubleBlockHalf.UPPER,
            "Both halves are placed by one item");
        var upper = h.getBlockState(left.above());
        h.assertTrue(Math.abs(upper.getShape(h.getLevel(), h.absolutePos(left.above())).max(Direction.Axis.Y) - 5 / 16d) < .001
            && upper.getCollisionShape(h.getLevel(), h.absolutePos(left.above())).max(Direction.Axis.Y) == .5,
            "Half-height leaf looks 21px high and blocks a jump up to 24px");
        h.setBlock(pocket.north(), Blocks.REDSTONE_BLOCK);
        h.runAfterDelay(6, () -> {
            var entity = (PlatformDoorBlockEntity) h.getBlockEntity(left);
            float progress = entity.progress(0);
            h.assertTrue(progress > 0 && progress < 1, "The leaf takes time to reach the pocket");
            var shape = h.getBlockState(left).getCollisionShape(h.getLevel(), h.absolutePos(left));
            double width = shape.max(Direction.Axis.X) - shape.min(Direction.Axis.X);
            h.assertTrue(Math.abs(width - (1 - progress)) < .001, "Collision follows the moving leaf");
        });
        h.runAfterDelay(22, () -> {
            for (var p : new BlockPos[]{left, right, left.above(), right.above()}) {
                var state = h.getBlockState(p);
                h.assertTrue(state.getValue(PlatformDoorBlock.OPEN) && state.getCollisionShape(h.getLevel(), h.absolutePos(p)).isEmpty(),
                    "Both doorways are clear, including their upper halves");
            }
            h.assertTrue(h.getBlockState(left).getValue(PlatformDoorBlock.RIGHT) != h.getBlockState(right).getValue(PlatformDoorBlock.RIGHT),
                "The two leaves slide into opposite pockets");
            h.setBlock(pocket.north(), Blocks.AIR);
        });
        h.runAfterDelay(44, () -> {
            h.assertTrue(!h.getBlockState(left).getValue(PlatformDoorBlock.OPEN) && !h.getBlockState(right).getValue(PlatformDoorBlock.OPEN),
                "Both leaves close when power is removed");
            h.succeed();
        });
    }

    @GameTest(template = "test_empty")
    public static void upperPanelAcceptsAndReturnsOneCopycatMaterial(GameTestHelper h) {
        var player = h.makeMockPlayer(GameType.SURVIVAL);
        var pos = new BlockPos(3, 2, 3);
        place(h, pos, PlatformDoors.FULL_POCKET.get(), player);
        var material = Blocks.BLUE_TERRACOTTA;
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(material, 2));
        h.useBlock(pos.above(), player);
        var entity = (PlatformDoorBlockEntity) h.getBlockEntity(pos);
        h.assertTrue(entity.getMaterial().is(material) && player.getMainHandItem().getCount() == 1,
            "Applying the skin from the upper half consumes exactly one block");
        var saved = entity.saveWithoutMetadata(h.getLevel().registryAccess());
        h.assertTrue(saved.contains("Material"), "Copycat material is saved with the pocket");
        player.setItemInHand(InteractionHand.MAIN_HAND, AllItems.WRENCH.asStack());
        h.useBlock(pos.above(), player);
        h.assertTrue(!entity.getMaterial().is(material) && player.getInventory().countItem(material.asItem()) == 1,
            "Wrenching the upper panel returns the stored material once");
        h.succeed();
    }

    @GameTest(template = "test_empty")
    public static void breakingTheTopDropsOneUnitAndItsSkin(GameTestHelper h) {
        var player = h.makeMockPlayer(GameType.SURVIVAL);
        var pos = new BlockPos(3, 2, 3);
        place(h, pos, PlatformDoors.FULL_FENCE.get(), player);
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(Blocks.BLACK_CONCRETE));
        h.useBlock(pos, player);
        h.getLevel().destroyBlock(h.absolutePos(pos.above()), true);
        h.assertTrue(h.getBlockState(pos).isAir() && h.getBlockState(pos.above()).isAir(), "Breaking the top clears both halves");
        var drops = h.getLevel().getEntitiesOfClass(ItemEntity.class, new AABB(h.absolutePos(pos)).inflate(2));
        int units = 0, skins = 0;
        for (var drop : drops) {
            var stack = drop.getItem();
            if (stack.is(PlatformDoors.FULL_FENCE.get().asItem())) units += stack.getCount();
            if (stack.is(Blocks.BLACK_CONCRETE.asItem())) skins += stack.getCount();
        }
        h.assertTrue(units == 1 && skins == 1, "Expected one fence and one material, got " + units + " and " + skins);
        h.succeed();
    }
}
