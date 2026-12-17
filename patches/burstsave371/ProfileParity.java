package com.particlesdevs.photoncamera.processing;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;

/** Compare every stored tone and look-table byte with the parent on the same JVM. */
public final class ProfileParity {
    public static void main(String[] args) throws Exception {
        byte[] curves = Files.readAllBytes(Path.of(args[0]));
        double[][] matrices = {
                {1,0,0, 0,1,0, 0,0,1},
                {1.09,-.12,.03, .04,.88,.08, -.06,.39,.67},
                {.96,.04,0, -.08,1.22,-.14, .02,.18,.80}
        };
        double[] gains = {0.25, 0.75, 1, Math.sqrt(2), 4};
        for (int contrast = 0; contrast < 5; contrast++) {
            byte[] curve = Arrays.copyOfRange(curves, contrast * 2048, (contrast + 1) * 2048);
            for (int bank = 0; bank < 5; bank++) {
                double[] matrix = matrices[(contrast + bank) % matrices.length];
                double gain = gains[(2 * contrast + bank) % gains.length];
                M9DngProfile370 parent = new M9DngProfile370(matrix, gain, curve, bank);
                M9DngProfile candidate = new M9DngProfile(matrix, gain, curve, bank);
                if (!Arrays.equals(parent.tone, candidate.tone) || !Arrays.equals(parent.look, candidate.look)) {
                    throw new AssertionError("DNG profile differs for contrast " + contrast + ", saturation " + bank);
                }
            }
        }
        System.out.println("All 25 DNG saturation/contrast combinations matched byte-for-byte.");
    }
}
