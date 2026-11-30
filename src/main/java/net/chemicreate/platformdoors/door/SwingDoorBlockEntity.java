package net.chemicreate.platformdoors.door;

import com.simibubi.create.content.decoration.slidingDoor.SlidingDoorBlock;
import com.simibubi.create.content.decoration.slidingDoor.SlidingDoorBlockEntity;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.entity.BlockEntityType;
import net.minecraft.world.level.block.state.BlockState;

/** Create's sliding door block entity (same timing, sound and station hooks); the renderer swings the leaf instead. */
public class SwingDoorBlockEntity extends SlidingDoorBlockEntity {
    public SwingDoorBlockEntity(BlockEntityType<?> type, BlockPos pos, BlockState state) {
        super(type, pos, state);
    }

    @Override public void tick() {
        // A door that was placed or loaded open while still "visible" would draw both its static model and the animated leaf.
        if (level != null && !level.isClientSide() && isOpen(getBlockState()) && isVisible(getBlockState()))
            level.setBlock(worldPosition, getBlockState().setValue(SlidingDoorBlock.VISIBLE, false), 3);
        super.tick();
    }

    @Override public boolean shouldRenderSpecial(BlockState state) {
        return super.shouldRenderSpecial(state);
    }
}
