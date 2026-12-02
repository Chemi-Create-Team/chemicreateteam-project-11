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
 * Rolling-stock bogeys drawn on Create's small bogey block: a static frame (side frames, axle boxes, springs, brake
 * rigging) and spoked wheelsets that follow Create's wheel angle. Nothing of Create's standard small bogey is drawn.
 * DF4B: three axles; YW22C: two axles. Numbers match tools/generate_df4_bogie.py.
 */
public final class Df4BogeyRenderer implements BogeyRenderer {
    /** Create turns the wheel angle for the small bogey's 6.5px radius; bigger wheels turn slower. */
    private static final float CREATE_RADIUS = 6.5f / 16f;
    /** Loaded early by PlatformDoorClient so the models are registered before baking. */
    public static final PartialModel FRAME = partial("df4_bogie_frame");
    public static final PartialModel WHEELSET = partial("df4_bogie_wheelset");
    public static final PartialModel COACH_FRAME = partial("yw22c_bogie_frame");
    public static final PartialModel COACH_WHEELSET = partial("yw22c_bogie_wheelset");
    public static final PartialModel DRIVE_FRAME = partial("yw22c_drive_bogie_frame");

    private final PartialModel frameModel, wheelModel;
    private final float[] axles;
    private final float axleHeight, spin;

    private Df4BogeyRenderer(PartialModel frame, PartialModel wheels, float height, float radius, float... axles) {
        frameModel = frame;
        wheelModel = wheels;
        axleHeight = height;
        spin = CREATE_RADIUS / radius;
        this.axles = axles;
    }

    private static PartialModel partial(String name) {
        return PartialModel.of(ResourceLocation.fromNamespaceAndPath(PlatformDoors.MOD_ID, "block/" + name));
    }

    public static BogeyStyle.SizeRenderer create() {
        var r = new Df4BogeyRenderer(FRAME, WHEELSET, .979f, .625f, -1.7f, 0f, 1.7f);
        return new BogeyStyle.SizeRenderer(r, r.visual());
    }

    public static BogeyStyle.SizeRenderer createCoach() {
        var r = new Df4BogeyRenderer(COACH_FRAME, COACH_WHEELSET, .904f, .55f, -1.3f, 1.3f);
        return new BogeyStyle.SizeRenderer(r, r.visual());
    }

    public static BogeyStyle.SizeRenderer createCoachDrive() {
        var r = new Df4BogeyRenderer(DRIVE_FRAME, COACH_WHEELSET, .904f, .55f, -1.3f, 1.3f);
        return new BogeyStyle.SizeRenderer(r, r.visual());
    }

    private com.simibubi.create.content.trains.bogey.BogeyVisualizer visual() {
        return (ctx, partialTick, moving) -> new Visual(ctx);
    }

    @Override
    public void render(CompoundTag data, float angle, float partialTick, PoseStack pose,
                       MultiBufferSource buffers, int light, int overlay, boolean moving) {
        var buffer = buffers.getBuffer(RenderType.cutoutMipped());
        var state = Blocks.AIR.defaultBlockState();
        CachedBuffers.partial(frameModel, state).light(light).overlay(overlay).renderInto(pose, buffer);
        var wheelset = CachedBuffers.partial(wheelModel, state);
        for (float z : axles) {
            wheelset.translate(0, axleHeight, z).rotateXDegrees(angle * spin)
                .light(light).overlay(overlay).renderInto(pose, buffer);
        }
    }

    private final class Visual implements BogeyVisual {
        private final TransformedInstance frame;
        private final TransformedInstance[] wheelsets;

        Visual(VisualizationContext ctx) {
            var provider = ctx.instancerProvider();
            frame = provider.instancer(InstanceTypes.TRANSFORMED, SpecialModels.smoothLit(frameModel)).createInstance();
            var wheels = provider.instancer(InstanceTypes.TRANSFORMED, SpecialModels.smoothLit(wheelModel));
            wheelsets = new TransformedInstance[axles.length];
            for (int i = 0; i < axles.length; i++) wheelsets[i] = wheels.createInstance();
        }

        @Override
        public void update(CompoundTag data, float angle, PoseStack pose) {
            frame.setTransform(pose).setChanged();
            for (int i = 0; i < wheelsets.length; i++) {
                wheelsets[i].setTransform(pose).translate(0, axleHeight, axles[i])
                    .rotateXDegrees(angle * spin).setChanged();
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
