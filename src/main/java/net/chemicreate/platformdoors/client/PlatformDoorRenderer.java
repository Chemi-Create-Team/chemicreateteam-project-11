package net.chemicreate.platformdoors.client;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import com.simibubi.create.foundation.model.BakedQuadHelper;
import net.chemicreate.platformdoors.PlatformDoors;
import net.chemicreate.platformdoors.block.PlatformDoorBlock;
import net.chemicreate.platformdoors.block.PlatformDoorBlockEntity;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.LightTexture;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.Sheets;
import net.minecraft.client.renderer.block.model.BakedQuad;
import net.minecraft.client.renderer.blockentity.BlockEntityRenderer;
import net.minecraft.client.renderer.blockentity.BlockEntityRendererProvider;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.client.resources.model.ModelResourceLocation;
import net.minecraft.core.Direction;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.RandomSource;
import net.minecraft.world.inventory.InventoryMenu;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.neoforged.neoforge.client.RenderTypeHelper;
import net.neoforged.neoforge.client.model.data.ModelData;

public final class PlatformDoorRenderer implements BlockEntityRenderer<PlatformDoorBlockEntity> {
    enum Part {
        HALF_POCKET("half_pocket"), HALF_LEAF("half_door"), HALF_FENCE("half_fence"),
        FULL_POCKET("full_pocket"), FULL_LEAF("full_leaf"), FULL_FENCE("full_fence"), HEADER("full_header");

        final ModelResourceLocation model;
        Part(String name) {
            model = ModelResourceLocation.standalone(ResourceLocation.fromNamespaceAndPath(PlatformDoors.MOD_ID, "block/" + name));
        }
    }

    private enum Lamp { RED, DARK, AMBER, GREEN }
    private record Key(Part part, Direction facing, BlockState skin) {}
    private record Face(BakedQuad quad, Direction normal, int tint, BakedQuad[] lens) {}
    private record Surface(BakedQuad sample, RenderType layer) {}

    private static final Map<Key, Map<RenderType, List<Face>>> MODELS = new LinkedHashMap<>(64, .75f, true) {
        @Override protected boolean removeEldestEntry(Map.Entry<Key, Map<RenderType, List<Face>>> entry) {
            return size() > 512;
        }
    };

    public PlatformDoorRenderer(BlockEntityRendererProvider.Context context) {}
    static void clearModels() { MODELS.clear(); }

    @Override public void render(PlatformDoorBlockEntity be, float partialTick, PoseStack pose,
        MultiBufferSource buffers, int light, int overlay) {
        var state = be.getBlockState();
        if (be.getLevel() == null || !(state.getBlock() instanceof PlatformDoorBlock unit)) return;
        Direction facing = state.getValue(PlatformDoorBlock.FACING);
        var skin = be.hasCustomMaterial() ? be.getMaterial() : null;
        boolean full = unit.fullHeight();
        Part part = switch (unit.kind()) {
            case LEAF -> full ? Part.FULL_LEAF : Part.HALF_LEAF;
            case FENCE -> full ? Part.FULL_FENCE : Part.HALF_FENCE;
            case POCKET -> full ? Part.FULL_POCKET : Part.HALF_POCKET;
        };
        float slide = be.progress(partialTick);
        Lamp lamp = slide <= 0 ? Lamp.RED : slide >= 1 ? Lamp.GREEN
            : (be.getLevel().getGameTime() / 3) % 2 == 0 ? Lamp.AMBER : Lamp.DARK;
        pose.pushPose();
        pose.rotateAround(Axis.YP.rotationDegrees(-facing.toYRot()), .5f, 0, .5f);
        if (unit.kind() == PlatformDoorBlock.Kind.LEAF) {
            if (full) draw(new Key(Part.HEADER, facing, skin), be, pose, buffers, light, overlay, lamp);
            pose.translate(state.getValue(PlatformDoorBlock.RIGHT) ? slide : -slide, 0, 0);
        }
        draw(new Key(part, facing, skin), be, pose, buffers, light, overlay, lamp);
        pose.popPose();
    }

    @Override public AABB getRenderBoundingBox(PlatformDoorBlockEntity be) {
        var state = be.getBlockState();
        var bounds = new AABB(be.getBlockPos()).expandTowards(0, 1, 0);
        if (state.getBlock() instanceof PlatformDoorBlock unit && unit.kind() == PlatformDoorBlock.Kind.LEAF) {
            var side = state.getValue(PlatformDoorBlock.FACING).getCounterClockWise();
            if (!state.getValue(PlatformDoorBlock.RIGHT)) side = side.getOpposite();
            bounds = bounds.expandTowards(side.getStepX(), 0, side.getStepZ());
        }
        return bounds;
    }

    private static void draw(Key key, PlatformDoorBlockEntity be, PoseStack pose, MultiBufferSource buffers,
        int light, int overlay, Lamp lamp) {
        var mc = Minecraft.getInstance();
        for (var entry : MODELS.computeIfAbsent(key, PlatformDoorRenderer::bake).entrySet()) {
            var out = buffers.getBuffer(entry.getKey());
            for (var face : entry.getValue()) {
                BakedQuad quad = face.lens == null ? face.quad : face.lens[lamp.ordinal()];
                boolean lit = face.lens != null && (lamp == Lamp.AMBER || lamp == Lamp.GREEN);
                float shade = lit ? 1 : be.getLevel().getShade(face.normal, quad.isShade());
                int rgb = face.tint < 0 ? 0xffffff : mc.getBlockColors().getColor(key.skin, be.getLevel(), be.getBlockPos(), face.tint);
                out.putBulkData(pose.last(), quad, ((rgb >> 16) & 255) / 255f * shade,
                    ((rgb >> 8) & 255) / 255f * shade, (rgb & 255) / 255f * shade, 1,
                    lit ? LightTexture.FULL_BRIGHT : light, overlay);
            }
        }
    }

    private static Map<RenderType, List<Face>> bake(Key key) {
        var mc = Minecraft.getInstance();
        var model = mc.getModelManager().getModel(key.part.model);
        var random = RandomSource.create(42);
        var layers = new LinkedHashMap<RenderType, List<Face>>();
        var materialFaces = new HashMap<Direction, List<Surface>>();
        for (var quad : model.getQuads(null, null, random, ModelData.EMPTY, null)) {
            Direction dir = quad.getDirection();
            if (dir.getAxis().isHorizontal()) dir = Direction.from2DDataValue(dir.get2DDataValue() + key.facing.get2DDataValue());
            if (quad.getTintIndex() == 0 && key.skin != null) {
                var sides = materialFaces.computeIfAbsent(dir, face -> surfaces(key.skin, face));
                for (var side : sides) {
                    var mapped = copyMaterialFace(quad, side.sample, key.facing);
                    layers.computeIfAbsent(side.layer, ignored -> new ArrayList<>())
                        .add(new Face(mapped, dir, side.sample.getTintIndex(), null));
                }
                if (!sides.isEmpty()) continue;
                quad = retexture(quad, mc.getBlockRenderer().getBlockModel(key.skin).getParticleIcon(ModelData.EMPTY));
            }
            BakedQuad[] lens = null;
            if (quad.getTintIndex() == 1) {
                var atlas = mc.getTextureAtlas(InventoryMenu.BLOCK_ATLAS);
                lens = new BakedQuad[Lamp.values().length];
                for (var lamp : Lamp.values()) {
                    var sprite = atlas.apply(ResourceLocation.fromNamespaceAndPath(PlatformDoors.MOD_ID,
                        "block/lamp_" + lamp.name().toLowerCase(java.util.Locale.ROOT)));
                    lens[lamp.ordinal()] = retexture(quad, sprite);
                }
            }
            layers.computeIfAbsent(Sheets.cutoutBlockSheet(), ignored -> new ArrayList<>()).add(new Face(quad, dir, -1, lens));
        }
        return layers;
    }

    private static List<Surface> surfaces(BlockState skin, Direction face) {
        BakedModel model = Minecraft.getInstance().getBlockRenderer().getBlockModel(skin);
        var random = RandomSource.create(42);
        var sides = new ArrayList<Surface>();
        for (var layer : model.getRenderTypes(skin, random, ModelData.EMPTY)) {
            var sheet = RenderTypeHelper.getEntityRenderType(layer, true);
            random.setSeed(42);
            var quads = model.getQuads(skin, face, random, ModelData.EMPTY, layer);
            if (quads.isEmpty()) {
                random.setSeed(42);
                for (var quad : model.getQuads(skin, null, random, ModelData.EMPTY, layer))
                    if (quad.getDirection() == face) sides.add(new Surface(quad, sheet));
            } else for (var quad : quads) sides.add(new Surface(quad, sheet));
        }
        return sides;
    }

    /** Project onto the material's actual face UVs, retaining rotated log grain and resource-pack UV rotations. */
    private static BakedQuad copyMaterialFace(BakedQuad panel, BakedQuad materialFace, Direction facing) {
        var face = materialFace.getDirection();
        int[] source = materialFace.getVertices();
        float[] us = new float[4], vs = new float[4];
        int corners = 0;
        for (int i = 0; i < 4; i++) {
            Vec3 p = BakedQuadHelper.getXYZ(source, i);
            double x = switch (face) {
                case NORTH -> 1 - p.x;
                case EAST -> 1 - p.z;
                case WEST -> p.z;
                default -> p.x;
            };
            double y = switch (face) {
                case UP -> p.z;
                case DOWN -> 1 - p.z;
                default -> 1 - p.y;
            };
            // A partial decorative quad has no UV information for the rest of its face.
            if (Math.abs(x - Math.round(x)) > .001 || Math.abs(y - Math.round(y)) > .001)
                return retexture(panel, materialFace.getSprite());
            int corner = (x > .5 ? 1 : 0) + (y > .5 ? 2 : 0);
            corners |= 1 << corner;
            us[corner] = BakedQuadHelper.getU(source, i);
            vs[corner] = BakedQuadHelper.getV(source, i);
        }
        if (corners != 15) return retexture(panel, materialFace.getSprite());
        int[] result = panel.getVertices().clone();
        var sprite = panel.getSprite();
        for (int i = 0; i < 4; i++) {
            float u = (BakedQuadHelper.getU(result, i) - sprite.getU0()) / (sprite.getU1() - sprite.getU0());
            float v = (BakedQuadHelper.getV(result, i) - sprite.getV0()) / (sprite.getV1() - sprite.getV0());
            if (face.getAxis().isVertical()) {
                float x = u, z = face == Direction.UP ? v : 1 - v;
                u = switch (facing) { case WEST -> 1 - z; case NORTH -> 1 - x; case EAST -> z; default -> x; };
                z = switch (facing) { case WEST -> x; case NORTH -> 1 - z; case EAST -> 1 - x; default -> z; };
                v = face == Direction.UP ? z : 1 - z;
            }
            BakedQuadHelper.setU(result, i, us[0] + u * (us[1] - us[0]) + v * (us[2] - us[0]));
            BakedQuadHelper.setV(result, i, vs[0] + u * (vs[1] - vs[0]) + v * (vs[2] - vs[0]));
        }
        return new BakedQuad(result, -1, panel.getDirection(), materialFace.getSprite(), panel.isShade(), panel.hasAmbientOcclusion());
    }

    private static BakedQuad retexture(BakedQuad quad, TextureAtlasSprite target) {
        var source = quad.getSprite();
        int[] vertices = quad.getVertices().clone();
        for (int i = 0; i < 4; i++) {
            float u = (BakedQuadHelper.getU(vertices, i) - source.getU0()) / (source.getU1() - source.getU0());
            float v = (BakedQuadHelper.getV(vertices, i) - source.getV0()) / (source.getV1() - source.getV0());
            BakedQuadHelper.setU(vertices, i, target.getU(u));
            BakedQuadHelper.setV(vertices, i, target.getV(v));
        }
        return new BakedQuad(vertices, -1, quad.getDirection(), target, quad.isShade(), quad.hasAmbientOcclusion());
    }
}
