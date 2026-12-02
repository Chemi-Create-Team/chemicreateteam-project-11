package net.chemicreate.platformdoors.door;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.DoorHingeSide;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/**
 * The 22-series coach's L-shaped end door: a vestibule corner cell holding the 4px end wall and the side entry door.
 * <ul>
 * <li>Side door leaf: on the face opposite {@code facing} (facing points into the car, like a vanilla door).</li>
 * <li>End wall: on the hinge side, i.e. {@code facing.getClockWise()} for a RIGHT hinge, {@code facing.getCounterClockWise()} for LEFT.
 *     The leaf swings 90 degrees inward about the wall's inner face and ends up lying against the end wall.</li>
 * </ul>
 * Coach along z (ends z=0 north, z=27 south; sides x=0 west, x=2 east): (x0,z0) facing=east hinge=left; (x0,z27) east/right;
 * (x2,z0) west/right; (x2,z27) west/left. All Create train-door behaviour comes from {@link SwingDoorBlock}.
 */
public class EndDoorBlock extends SwingDoorBlock {
    /** [facing index][right][open]; model frame facing=south, hinge=right: wall x0..4, leaf z0..3 (open: the leaf is drawn at x4..7 but has no collision). */
    private static final VoxelShape[][][] SHAPES = new VoxelShape[4][2][2];
    private static final double[][][] BOXES = {
        {{0, 0, 4, 16}, {4, 0, 16, 3}},      // closed: wall + leaf
        {{0, 0, 4, 16}}};                    // open: wall only (with the leaf box only 9px stayed free, under the 9.6px player)

    static {
        for (var facing : Direction.Plane.HORIZONTAL)
            for (int right = 0; right < 2; right++)
                for (int open = 0; open < 2; open++) {
                    VoxelShape shape = Shapes.empty();
                    for (double[] b : BOXES[open]) {
                        double x0 = right == 1 ? b[0] : 16 - b[2], x1 = right == 1 ? b[2] : 16 - b[0], z0 = b[1], z1 = b[3];
                        for (int i = 0; i < (int) (facing.toYRot() / 90); i++) {
                            double nx0 = 16 - z1, nx1 = 16 - z0, nz0 = x0, nz1 = x1;
                            x0 = nx0; x1 = nx1; z0 = nz0; z1 = nz1;
                        }
                        shape = Shapes.or(shape, Block.box(x0, 0, z0, x1, 16, z1));
                    }
                    SHAPES[facing.get2DDataValue()][right][open] = shape;
                }
    }

    public EndDoorBlock(Properties properties) { super(properties); }

    @Override public VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return SHAPES[state.getValue(FACING).get2DDataValue()][state.getValue(HINGE) == DoorHingeSide.RIGHT ? 1 : 0][state.getValue(OPEN) ? 1 : 0];
    }
}
