package net.chemicreate.platformdoors.client;

import java.util.function.Consumer;

import com.mojang.blaze3d.vertex.PoseStack;
import com.simibubi.create.content.trains.bogey.BogeyStyle;
import com.simibubi.create.content.trains.bogey.BogeyRenderer;
import com.simibubi.create.content.trains.bogey.BogeyVisual;
import com.simibubi.create.foundation.render.SpecialModels;
import dev.engine_room.flywheel.lib.model.baked.PartialModel;
import net.chemicreate.platformdoors.PlatformDoors;
import net.minecraft.resources.ResourceLocation;
import dev.engine_room.flywheel.api.instance.Instance;
import dev.engine_room.flywheel.api.visualization.VisualizationContext;
import dev.engine_room.flywheel.lib.instance.InstanceTypes;
import dev.engine_room.flywheel.lib.instance.TransformedInstance;
import net.createmod.catnip.render.CachedBuffers;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.level.block.Blocks;

/**
 * The DF4B three-axle bogey: a static cast frame (side beams, axle boxes, springs, motors, brake rigging) and three
 * spoked wheelsets that follow Create's wheel angle. Nothing of Create's standard small bogey is drawn.
 */
public final class Df4BogeyRenderer implements BogeyRenderer {
    private static final float AXLE_PITCH = 1.5f;
    private static final float AXLE_HEIGHT = 12f / 16f;
    /** Loaded early by PlatformDoorClient so the models are registered before baking. */
    public static final PartialModel FRAME = partial("df4_bogie_frame");
    public static final PartialModel WHEELSET = partial("df4_bogie_wheelset");

    private static PartialModel partial(String name) {
        return PartialModel.of(ResourceLocation.fromNamespaceAndPath(PlatformDoors.MOD_ID, "block/" + name));
    }

    public static BogeyStyle.SizeRenderer create() {
        return new BogeyStyle.SizeRenderer(new Df4BogeyRenderer(), Visual::new);
    }

    @Override
    public void render(CompoundTag data, float angle, float partialTick, PoseStack pose,
                       MultiBufferSource buffers, int light, int overlay, boolean moving) {
        var buffer = buffers.getBuffer(RenderType.cutoutMipped());
        var state = Blocks.AIR.defaultBlockState();
        CachedBuffers.partial(FRAME, state).light(light).overlay(overlay).renderInto(pose, buffer);
        var wheelset = CachedBuffers.partial(WHEELSET, state);
        for (int axle = -1; axle <= 1; axle++) {
            wheelset.translate(0, AXLE_HEIGHT, axle * AXLE_PITCH).rotateXDegrees(angle)
                .light(light).overlay(overlay).renderInto(pose, buffer);
        }
    }

    private static final class Visual implements BogeyVisual {
        private final TransformedInstance frame;
        private final TransformedInstance[] wheelsets;

        Visual(VisualizationContext ctx, float partialTick, boolean moving) {
            var provider = ctx.instancerProvider();
            frame = provider.instancer(InstanceTypes.TRANSFORMED, SpecialModels.smoothLit(FRAME)).createInstance();
            var wheels = provider.instancer(InstanceTypes.TRANSFORMED, SpecialModels.smoothLit(WHEELSET));
            wheelsets = new TransformedInstance[]{wheels.createInstance(), wheels.createInstance(), wheels.createInstance()};
        }

        @Override
        public void update(CompoundTag data, float angle, PoseStack pose) {
            frame.setTransform(pose).setChanged();
            for (int i = 0; i < wheelsets.length; i++) {
                wheelsets[i].setTransform(pose).translate(0, AXLE_HEIGHT, (i - 1) * AXLE_PITCH)
                    .rotateXDegrees(angle).setChanged();
            }
        }

        @Override
        public void updateLight(int light) {
            frame.light(light).setChanged();
            for (var wheelset : wheelsets) wheelset.light(light).setChanged();
        }

        @Override
        public void hide() {
            frame.setZeroTransform().setChanged();
            for (var wheelset : wheelsets) wheelset.setZeroTransform().setChanged();
        }

        @Override
        public void collectCrumblingInstances(Consumer<Instance> consumer) {
            consumer.accept(frame);
            for (var wheelset : wheelsets) consumer.accept(wheelset);
        }

        @Override
        public void delete() {
            frame.delete();
            for (var wheelset : wheelsets) wheelset.delete();
        }
    }
}
