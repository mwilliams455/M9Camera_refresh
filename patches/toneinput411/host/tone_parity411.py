#!/usr/bin/env python3
"""4.11 (TONEINPUT411): compare the M10-R native RAW reconstruction and colour kernel with 4.10.

RAW reconstruction must be identical. The colour kernel must equal 4.10's once TONECAL1A is
applied again to each output pixel, and must differ without it, so the comparison is shown to see
the change. Usage: tone_parity411.py BASELINE_4_10_TREE CANDIDATE_TREE
"""
import argparse
import os
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "m10rrender397/host"))
import m10r_native_parity as p397  # noqa: E402


def native(tree):
    path = tree / "app/src/main/cpp/m10r"
    return path if path.is_dir() else tree


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    javac = shutil.which("javac")
    jdk = Path(os.environ["JAVA_HOME"]) if "JAVA_HOME" in os.environ else Path(javac).resolve().parents[1]
    flags = ["-I"+str(jdk/"include"), "-I"+str(jdk/"include/linux")]
    driver = Path(__file__).with_suffix(".cpp")
    cc = [os.environ.get("CXX", "c++")]
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        old = p397.build(args.baseline, root/"old", driver, cc, flags)
        unchanged = ["-I"+str(native(args.candidate)), "-DM10R_TONE_CACHE_UNUSED"]
        new = p397.build(args.candidate, root/"new", driver, cc, flags + unchanged + ["-DM10R_REAPPLY_TONECAL1A"])
        bare = p397.build(args.candidate, root/"bare", driver, cc, flags + unchanged)
        p397.compare_programs(old, new, "raw", root)
        try:
            p397.compare_programs(old, bare, "colour", root)
        except SystemExit as difference:
            print(f"without TONECAL1A re-applied the colour output differs from 4.10 ({difference})")
        else:
            raise SystemExit("colour: identical to 4.10 without TONECAL1A; the fixture does not see the change")
        p397.compare_programs(old, new, "colour", root)
        print("TONEINPUT411: RAW reconstruction identical to 4.10; colour identical to 4.10 once "
              "TONECAL1A is applied again; the tone cache is no longer used")


if __name__ == "__main__":
    main()
