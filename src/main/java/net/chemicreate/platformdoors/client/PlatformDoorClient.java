package net.chemicreate.platformdoors.client;

import com.simibubi.create.AllBlocks;
import com.simibubi.create.content.decoration.copycat.CopycatModel;
import net.chemicreate.platformdoors.PlatformDoors;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.client.resources.model.ModelResourceLocation;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.client.event.EntityRenderersEvent;
import net.neoforged.neoforge.client.event.ModelEvent;
import net.neoforged.neoforge.client.model.BakedModelWrapper;
import net.neoforged.neoforge.client.model.data.ModelData;

@Mod(value = PlatformDoors.MOD_ID, dist = Dist.CLIENT)
public final class PlatformDoorClient {
    public PlatformDoorClient(IEventBus bus) {
        if (System.getProperty("platform_doors.shot") != null || System.getProperty("platform_doors.makeWorld") != null) DevShot.register();
        java.util.Objects.requireNonNull(Df4BogeyRenderer.FRAME);
        java.util.Objects.requireNonNull(SwingDoorRenderer.END_LEAVES); // registers the end door leaf partial models // class init registers the partial models
        bus.addListener(EntityRenderersEvent.RegisterRenderers.class,
            event -> event.registerBlockEntityRenderer(PlatformDoors.UNIT_ENTITY.get(), PlatformDoorRenderer::new));
        bus.addListener(EntityRenderersEvent.RegisterRenderers.class,
            event -> event.registerBlockEntityRenderer(PlatformDoors.SWING_DOOR_ENTITY.get(), SwingDoorRenderer::new));
        bus.addListener(ModelEvent.RegisterAdditional.class, event -> {
            for (var part : PlatformDoorRenderer.Part.values()) event.register(part.model);
        });
        bus.addListener(ModelEvent.ModifyBakingResult.class, event -> event.getModels().replaceAll((id, model) -> {
            if (!id.id().getNamespace().equals(PlatformDoors.MOD_ID) || !id.getVariant().contains("half="))
                return model;
            return new BakedModelWrapper<BakedModel>(model) {
                @Override public TextureAtlasSprite getParticleIcon(ModelData data) {
                    var skin = data.get(CopycatModel.MATERIAL_PROPERTY);
                    if (skin != null && !AllBlocks.COPYCAT_BASE.has(skin))
                        return Minecraft.getInstance().getBlockRenderer().getBlockModel(skin).getParticleIcon(ModelData.EMPTY);
                    return originalModel.getParticleIcon(data);
                }
            };
        }));
        bus.addListener(ModelEvent.BakingCompleted.class, event -> PlatformDoorRenderer.clearModels());
    }
}
