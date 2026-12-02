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

    /** End door leaves, indexed [upper][right]; drawn in the facing=south frame and rotated into place. */
    public static final dev.engine_room.flywheel.lib.model.baked.PartialModel[][] END_LEAVES = new dev.engine_room.flywheel.lib.model.baked.PartialModel[2][2];
    /** The end wall ("妻角") of the end door: Create hides the block model while the door is open or moving on a train, so the
     *  renderer draws the static wall as well as the swinging leaf. */
    public static final dev.engine_room.flywheel.lib.model.baked.PartialModel[][] END_WALLS = new dev.engine_room.flywheel.lib.model.baked.PartialModel[2][2];
    static {
        for (int u = 0; u < 2; u++) for (int r = 0; r < 2; r++) {
            String name = "block/yw22c_end_door_" + (u == 1 ? "upper_" : "lower_") + (r == 1 ? "right" : "left");
            END_LEAVES[u][r] = dev.engine_room.flywheel.lib.model.baked.PartialModel.of(net.minecraft.resources.ResourceLocation.fromNamespaceAndPath(
                net.chemicreate.platformdoors.PlatformDoors.MOD_ID, name + "_leaf"));
            END_WALLS[u][r] = dev.engine_room.flywheel.lib.model.baked.PartialModel.of(net.minecraft.resources.ResourceLocation.fromNamespaceAndPath(
                net.chemicreate.platformdoors.PlatformDoors.MOD_ID, name + "_wall"));
        }
    }

    /** 1.15 gangway door: leaves [upper][right] and the static bellows ring frames [upper], drawn in the facing=south frame. */
    public static final dev.engine_room.flywheel.lib.model.baked.PartialModel[][] SWING_LEAVES = new dev.engine_room.flywheel.lib.model.baked.PartialModel[2][2];
    public static final dev.engine_room.flywheel.lib.model.baked.PartialModel[] SWING_FRAMES = new dev.engine_room.flywheel.lib.model.baked.PartialModel[2];
    static {
        for (int u = 0; u < 2; u++) {
            String half = u == 1 ? "upper" : "lower";
            SWING_FRAMES[u] = dev.engine_room.flywheel.lib.model.baked.PartialModel.of(net.minecraft.resources.ResourceLocation.fromNamespaceAndPath(
                net.chemicreate.platformdoors.PlatformDoors.MOD_ID, "block/swing_door_" + half + "_frame"));
            for (int r = 0; r < 2; r++)
                SWING_LEAVES[u][r] = dev.engine_room.flywheel.lib.model.baked.PartialModel.of(net.minecraft.resources.ResourceLocation.fromNamespaceAndPath(
                    net.chemicreate.platformdoors.PlatformDoors.MOD_ID, "block/swing_door_" + half + "_" + (r == 1 ? "right" : "left") + "_leaf"));
        }
    }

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
        if (state.getBlock() instanceof net.chemicreate.platformdoors.door.EndDoorBlock) {
            // Pivot in the facing=south frame: the wall's inner face (x 4 / 12 px), the leaf's back face (z -1.5 px).
            float pivotX = (right ? 4f : 12f) / 16, pivotZ = -1.5f / 16;
            var buf = buffer.getBuffer(RenderType.cutoutMipped());
            for (int u = 0; u < 2; u++) {
                CachedBuffers.partial(END_WALLS[u][right ? 1 : 0], state)
                    .translate(.5f, u == 1 ? .998f : 0, .5f).rotateYDegrees(-facing.toYRot()).translate(-.5f, 0, -.5f)
                    .light(light).renderInto(ms, buf);
                CachedBuffers.partial(END_LEAVES[u][right ? 1 : 0], state)
                    .translate(.5f, u == 1 ? .998f : 0, .5f).rotateYDegrees(-facing.toYRot()).translate(-.5f, 0, -.5f)
                    .translate(pivotX, 0, pivotZ).rotateYDegrees(right ? -angle : angle).translate(-pivotX, 0, -pivotZ)
                    .light(light).renderInto(ms, buf);
            }
            return;
        }
        if (state.is(net.chemicreate.platformdoors.PlatformDoors.SWING_DOOR.get())) {
            // The coach's gangway door: the bellows ring stays, only the leaf swings about the hinge edge (south frame: 0.75px in).
            float pivotX = right ? INSET : 1 - INSET, pivotZ = INSET;
            var buf = buffer.getBuffer(RenderType.cutoutMipped());
            for (int u = 0; u < 2; u++) {
                float y = u == 1 ? .998f : 0;
                CachedBuffers.partial(SWING_FRAMES[u], state)
                    .translate(.5f, y, .5f).rotateYDegrees(-facing.toYRot()).translate(-.5f, 0, -.5f)
                    .light(light).renderInto(ms, buf);
                CachedBuffers.partial(SWING_LEAVES[u][right ? 1 : 0], state)
                    .translate(.5f, y, .5f).rotateYDegrees(-facing.toYRot()).translate(-.5f, 0, -.5f)
                    .translate(pivotX, 0, pivotZ).rotateYDegrees(right ? -angle : angle).translate(-pivotX, 0, -pivotZ)
                    .light(light).renderInto(ms, buf);
            }
            return;
        }
        Direction hinge = right ? facing.getClockWise() : facing.getCounterClockWise();
        // Pivot: the leaf's inner face at the hinge edge. The DF4 cab door's mesh sits in the body skin 3..7.2px outside its cell
        // (tools/generate_df4_sides.py), so it hinges at the cell corner 3px out and opens against the cab wall.
        boolean df4 = state.is(net.chemicreate.platformdoors.PlatformDoors.DF4_DOOR.get());
        float out = df4 ? .5f + 3f / 16 : .5f - INSET, side = df4 ? .5f : .5f - INSET;
        float px = .5f - facing.getStepX() * out + hinge.getStepX() * side;
        float pz = .5f - facing.getStepZ() * out + hinge.getStepZ() * side;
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
