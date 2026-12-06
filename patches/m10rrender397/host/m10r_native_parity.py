#!/usr/bin/env python3
"""Compare native M10-R band/meter and colour outputs from two assembled Android source trees (Linux, JDK)."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile


def build(source, build_dir, driver, cc, flags):
    native = source / "app/src/main/cpp/m10r"
    if not native.is_dir():
        native = source
    raw = native / "amaze1a"
    inputs = [(raw/"jni.cpp", ["-O2"]),
              (raw/"upstream/amaze_m10r_fix1.cc", ["-O2"]),
              (raw/"upstream/border.cc", ["-O2"]),
              (native/"m10rColour3I.cpp", ["-O3"]),
              (native/"m10rColour3I.cpp", ["-O3", "-DM10R_SATURATION_TILES_ONLY"]),
              (driver, ["-O2"])]
    opts = [*cc, *flags, "-std=c++17", "-fPIC", "-ffp-contract=off", "-fno-fast-math",
            "-pthread", "-I"+str(raw/"upstream/include")]
    build_dir.mkdir(parents=True, exist_ok=True)
    objects = []
    for i, (src, local_flags) in enumerate(inputs):
        obj = build_dir / f"{i}.o"
        subprocess.run([*opts, *local_flags, "-c", src, "-o", obj], check=True)
        objects.append(obj)
    app = build_dir / "m10r-fixtures"
    subprocess.run([*opts, *objects, "-o", app], check=True)
    return app


def compare_programs(old, new, case, work):
    paths = []
    for i, app in enumerate((old, new)):
        path = work / f"{case}-{i}"
        with path.open("wb") as stream:
            subprocess.run([app, case], stdout=stream, check=True)
        paths.append(path)
    digest = hashlib.sha256()
    index = 0
    with paths[0].open("rb") as a, paths[1].open("rb") as b:
        while True:
            first, second = a.read(1024*1024), b.read(1024*1024)
            if first != second:
                offset = next((i for i, (x, y) in enumerate(zip(first, second)) if x != y),
                              min(len(first), len(second)))
                raise SystemExit(f"{case}: first difference at byte {index+offset}")
            if not first:
                break
            digest.update(first)
            index += len(first)
    if index == 0:
        raise SystemExit(f"{case}: missing output")
    print(f"{case}: {index} identical bytes, SHA-256 {digest.hexdigest()}")
    for path in paths:
        path.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    javac = shutil.which("javac")
    jdk = Path(os.environ["JAVA_HOME"]) if "JAVA_HOME" in os.environ else Path(javac).resolve().parents[1]
    flags = ["-I"+str(jdk/"include"), "-I"+str(jdk/"include/linux")]
    driver = Path(__file__).with_suffix(".cpp")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        old, new = [build(src, root/name, driver, [os.environ.get("CXX", "c++")], flags)
                    for name, src in (("old", args.baseline), ("new", args.candidate))]
        for case in ("raw", "colour"):
            compare_programs(old, new, case, root)


if __name__ == "__main__":
    main()
