package net.chemicreate.platformdoors.client;

import java.util.function.Consumer;

import com.mojang.blaze3d.vertex.PoseStack;
import com.simibubi.create.AllPartialModels;
import com.simibubi.create.content.trains.bogey.BogeyStyle;
import com.simibubi.create.content.trains.bogey.StandardBogeyRenderer;
import com.simibubi.create.content.trains.bogey.StandardBogeyVisual;
import com.simibubi.create.foundation.render.SpecialModels;
import dev.engine_room.flywheel.api.instance.Instance;
import dev.engine_room.flywheel.api.visualization.VisualizationContext;
import dev.engine_room.flywheel.lib.instance.InstanceTypes;
import dev.engine_room.flywheel.lib.instance.TransformedInstance;
import net.createmod.catnip.render.CachedBuffers;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.level.block.Blocks;

/** One articulated bogey per end of the locomotive; all three wheelsets follow Create's wheel angle. */
public final class Df4BogeyRenderer extends StandardBogeyRenderer {
    private static final float AXLE_PITCH = 1.5f;
    private static final float AXLE_HEIGHT = 12f / 16f;

    public static BogeyStyle.SizeRenderer create() {
        return new BogeyStyle.SizeRenderer(new Df4BogeyRenderer(), Visual::new);
    }

    @Override
    public void render(CompoundTag data, float angle, float partialTick, PoseStack pose,
                       MultiBufferSource buffers, int light, int overlay, boolean moving) {
        super.render(data, angle, partialTick, pose, buffers, light, overlay, moving);
        var buffer = buffers.getBuffer(RenderType.cutoutMipped());
        var state = Blocks.AIR.defaultBlockState();
        CachedBuffers.partial(AllPartialModels.BOGEY_FRAME, state)
            .scale(1, 1, AXLE_PITCH).light(light).overlay(overlay).renderInto(pose, buffer);
        var wheelset = CachedBuffers.partial(AllPartialModels.SMALL_BOGEY_WHEELS, state);
        for (int axle = -1; axle <= 1; axle++) {
            wheelset.translate(0, AXLE_HEIGHT, axle * AXLE_PITCH).rotateXDegrees(angle)
                .light(light).overlay(overlay).renderInto(pose, buffer);
        }
    }

    private static final class Visual extends StandardBogeyVisual {
        private final TransformedInstance frame;
        private final TransformedInstance[] wheelsets;

        Visual(VisualizationContext ctx, float partialTick, boolean moving) {
            super(ctx, partialTick, moving);
            var provider = ctx.instancerProvider();
            frame = provider.instancer(InstanceTypes.TRANSFORMED, SpecialModels.smoothLit(AllPartialModels.BOGEY_FRAME))
                .createInstance();
            var wheels = provider.instancer(InstanceTypes.TRANSFORMED, SpecialModels.smoothLit(AllPartialModels.SMALL_BOGEY_WHEELS));
            wheelsets = new TransformedInstance[]{wheels.createInstance(), wheels.createInstance(), wheels.createInstance()};
        }

        @Override
        public void update(CompoundTag data, float angle, PoseStack pose) {
            super.update(data, angle, pose);
            frame.setTransform(pose).scale(1, 1, AXLE_PITCH).setChanged();
            for (int i = 0; i < wheelsets.length; i++) {
                wheelsets[i].setTransform(pose).translate(0, AXLE_HEIGHT, (i - 1) * AXLE_PITCH)
                    .rotateXDegrees(angle).setChanged();
            }
        }

        @Override
        public void updateLight(int light) {
            super.updateLight(light);
            frame.light(light).setChanged();
            for (var wheelset : wheelsets) wheelset.light(light).setChanged();
        }

        @Override
        public void hide() {
            super.hide();
            frame.setZeroTransform().setChanged();
            for (var wheelset : wheelsets) wheelset.setZeroTransform().setChanged();
        }

        @Override
        public void collectCrumblingInstances(Consumer<Instance> consumer) {
            super.collectCrumblingInstances(consumer);
            consumer.accept(frame);
            for (var wheelset : wheelsets) consumer.accept(wheelset);
        }

        @Override
        public void delete() {
            super.delete();
            frame.delete();
            for (var wheelset : wheelsets) wheelset.delete();
        }
    }
}
