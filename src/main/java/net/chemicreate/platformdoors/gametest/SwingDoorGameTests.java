package net.chemicreate.platformdoors.gametest;

import com.simibubi.create.AllBlocks;
import com.simibubi.create.api.behaviour.interaction.MovingInteractionBehaviour;
import com.simibubi.create.api.behaviour.movement.MovementBehaviour;
import com.simibubi.create.content.decoration.slidingDoor.SlidingDoorBlock;
import com.simibubi.create.content.decoration.slidingDoor.SlidingDoorMovementBehaviour;
import net.chemicreate.platformdoors.PlatformDoors;
import net.chemicreate.platformdoors.door.SwingDoorBlockEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.gametest.framework.GameTest;
import net.minecraft.gametest.framework.GameTestHelper;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.gametest.GameTestHolder;
import net.neoforged.neoforge.gametest.PrefixGameTestTemplate;

@GameTestHolder(PlatformDoors.MOD_ID)
@PrefixGameTestTemplate(false)
public final class SwingDoorGameTests {
    @GameTest(template = "test_empty", timeoutTicks = 120)
    public static void theSwingDoorOpensWithStateCollisionAndCreateSounds(GameTestHelper h) {
        var door = PlatformDoors.SWING_DOOR.get();
        var train = (DoorBlock) AllBlocks.TRAIN_DOOR.get();
        h.assertTrue(door.type().doorOpen() == train.type().doorOpen() && door.type().doorClose() == train.type().doorClose()
            && door.type().doorOpen() == SoundEvents.IRON_DOOR_OPEN && door.type().doorClose() == SoundEvents.IRON_DOOR_CLOSE,
            "Same open and close sound events as Create's train door");
        h.assertTrue(door instanceof SlidingDoorBlock
            && MovementBehaviour.REGISTRY.get(door) instanceof SlidingDoorMovementBehaviour
            && MovingInteractionBehaviour.REGISTRY.get(door) != null, "Station auto-open and contraption behaviours are registered");

        var player = h.makeMockPlayer(GameType.SURVIVAL);
        var pos = new BlockPos(1, 2, 3);
        h.setBlock(pos.below(), Blocks.SMOOTH_STONE);
        var floor = h.absolutePos(pos.below());
        player.setItemInHand(InteractionHand.MAIN_HAND, new ItemStack(PlatformDoors.SWING_DOOR_ITEM.get()));
        h.useBlock(pos.below(), player, new BlockHitResult(Vec3.atBottomCenterOf(floor.above()), Direction.UP, floor, false));
        h.assertBlockPresent(door, pos);
        h.assertBlockPresent(door, pos.above());
        h.assertTrue(h.getBlockState(pos.above()).getValue(DoorBlock.HALF) == DoubleBlockHalf.UPPER, "One item places both halves");
        h.assertTrue(h.getBlockEntity(pos) instanceof SwingDoorBlockEntity, "The lower half carries the animation block entity");

        var abs = h.absolutePos(pos);
        var closed = h.getBlockState(pos).getCollisionShape(h.getLevel(), abs);
        h.assertTrue(thickness(closed, h.getBlockState(pos).getValue(DoorBlock.FACING).getAxis()) > .99, "A closed leaf spans the doorway");
        player.setItemInHand(InteractionHand.MAIN_HAND, ItemStack.EMPTY);
        h.useBlock(pos, player);
        var opened = h.getBlockState(pos);
        h.assertTrue(opened.getValue(DoorBlock.OPEN) && h.getBlockState(pos.above()).getValue(DoorBlock.OPEN), "Right click opens both halves");
        var openShape = opened.getCollisionShape(h.getLevel(), abs);
        h.assertTrue(!openShape.isEmpty() && !openShape.equals(closed) && Math.abs(openShape.bounds().getXsize() * openShape.bounds().getZsize() - .1875) < .001,
            "An open leaf only occupies a 3px strip along the hinge edge");
        h.runAfterDelay(15, () -> {
            h.assertTrue(!h.getBlockState(pos).getValue(SlidingDoorBlock.VISIBLE), "An open door is drawn by the animated renderer");
            h.useBlock(pos, player);
            h.assertTrue(!h.getBlockState(pos).getValue(DoorBlock.OPEN)
                && h.getBlockState(pos).getCollisionShape(h.getLevel(), abs).equals(closed), "Closing restores the collision");
        });
        h.runAfterDelay(35, () -> {
            h.assertTrue(h.getBlockState(pos).getValue(SlidingDoorBlock.VISIBLE), "The static model returns once the leaf has shut");
            var drops = Block.getDrops(h.getBlockState(pos), h.getLevel(), abs, h.getBlockEntity(pos));
            var upperDrops = Block.getDrops(h.getBlockState(pos.above()), h.getLevel(), h.absolutePos(pos.above()), null);
            h.assertTrue(drops.size() == 1 && drops.getFirst().is(PlatformDoors.SWING_DOOR_ITEM.get()) && upperDrops.isEmpty(),
                "Breaking the door drops exactly one door item");
            h.succeed();
        });
    }

    private static double thickness(net.minecraft.world.phys.shapes.VoxelShape shape, Direction.Axis facing) {
        var box = shape.bounds();
        return facing == Direction.Axis.X ? box.getZsize() : box.getXsize();
    }

    @GameTest(template = "test_empty", timeoutTicks = 10)
    public static void theCoachSchematicUsesSwingDoors(GameTestHelper h) {
        var manager = h.getLevel().getStructureManager();
        for (var name : new String[] {"yw22c", "df4b_yw22c"}) {
            var template = manager.getOrCreate(net.minecraft.resources.ResourceLocation.fromNamespaceAndPath(PlatformDoors.MOD_ID, "trains/" + name));
            long count = template.filterBlocks(BlockPos.ZERO, new net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings(), PlatformDoors.SWING_DOOR.get()).size();
            h.assertTrue(count == 12, name + " has six swing doors of two blocks, found " + count);
        }
        h.succeed();
    }

    @GameTest(template = "test_empty", timeoutTicks = 60)
    public static void aPoweredSwingDoorOpensAndCloses(GameTestHelper h) {
        var pos = new BlockPos(1, 2, 3);
        h.setBlock(pos, PlatformDoors.SWING_DOOR.get().defaultBlockState());
        h.setBlock(pos.above(), PlatformDoors.SWING_DOOR.get().defaultBlockState().setValue(DoorBlock.HALF, DoubleBlockHalf.UPPER));
        h.setBlock(pos.north(), Blocks.REDSTONE_BLOCK);
        h.runAfterDelay(4, () -> {
            h.assertTrue(h.getBlockState(pos).getValue(DoorBlock.OPEN), "Redstone opens the door");
            h.setBlock(pos.north(), Blocks.AIR);
        });
        h.runAfterDelay(8, () -> {
            h.assertTrue(!h.getBlockState(pos).getValue(DoorBlock.OPEN), "Losing power closes the door");
            h.succeed();
        });
    }
}
