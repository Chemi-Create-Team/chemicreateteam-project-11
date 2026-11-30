package net.chemicreate.platformdoors.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.simibubi.create.foundation.blockEntity.renderer.SafeBlockEntityRenderer;
import java.lang.reflect.Field;
import net.chemicreate.platformdoors.door.SwingDoorBlockEntity;
import net.createmod.catnip.animation.LerpedFloat;
import net.createmod.catnip.render.CachedBuffers;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.blockentity.BlockEntityRendererProvider;
import net.minecraft.core.Direction;
import net.minecraft.world.level.block.DoorBlock;
import net.minecraft.world.level.block.state.properties.DoorHingeSide;
import net.minecraft.world.level.block.state.properties.DoubleBlockHalf;

/**
 * Draws the leaf rotating about its hinge. Both on the world and on a contraption, Create ticks the same
 * 0..1 animation as for its sliding doors; it is only turned into a 0..90 degree swing here.
 */
public final class SwingDoorRenderer extends SafeBlockEntityRenderer<SwingDoorBlockEntity> {
    private static final Field ANIMATION = animation();
    /** Hinge axis inset (px) from the leaf's hinge end and from its back edge; keeps the opened leaf inside the cell. */
    private static final float INSET = .75f / 16;

    public SwingDoorRenderer(BlockEntityRendererProvider.Context context) { }

    private static Field animation() {
        try {
            var field = com.simibubi.create.content.decoration.slidingDoor.SlidingDoorBlockEntity.class.getDeclaredField("animation");
            field.setAccessible(true);
            return field;
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException("Create's door animation field moved", e);
        }
    }

    @Override protected void renderSafe(SwingDoorBlockEntity be, float partialTicks, PoseStack ms, MultiBufferSource buffer, int light, int overlay) {
        var state = be.getBlockState();
        if (!be.shouldRenderSpecial(state)) return;
        float t;
        try {
            t = ((LerpedFloat) ANIMATION.get(be)).getValue(partialTicks);
        } catch (IllegalAccessException e) {
            throw new IllegalStateException(e);
        }
        t = Math.max(0, Math.min(1, t));
        float angle = 90 * t * t * (3 - 2 * t);
        Direction facing = state.getValue(DoorBlock.FACING);
        boolean right = state.getValue(DoorBlock.HINGE) == DoorHingeSide.RIGHT;
        Direction hinge = right ? facing.getClockWise() : facing.getCounterClockWise();
        float px = .5f - facing.getStepX() * (.5f - INSET) + hinge.getStepX() * (.5f - INSET);
        float pz = .5f - facing.getStepZ() * (.5f - INSET) + hinge.getStepZ() * (.5f - INSET);
        var vb = buffer.getBuffer(RenderType.cutoutMipped());
        for (var half : DoubleBlockHalf.values()) {
            CachedBuffers.block(state.setValue(DoorBlock.OPEN, false).setValue(DoorBlock.HALF, half))
                .translate(px, half == DoubleBlockHalf.UPPER ? .998f : 0, pz)
                .rotateYDegrees(right ? -angle : angle)
                .translate(-px, 0, -pz)
                .light(light).renderInto(ms, vb);
        }
    }
}
