"""Compare signed colour code against the 4.07 installer and the fresh build."""
import json
from pathlib import Path
import sys
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "exactperf1a"))
from native_provenance import sections, sha

# Executable sections from the signed 4.07 reference installer.
PARENT = {
    "arm64-v8a": {
        "libm10rcolour3i.so": "80d92a52d34518fcc01ee10e8865b2e1f0908648bddff18a4e311081e94cbd56",
        "libm10rsaturation159.so": "eb8b2fd7ece19a7607961b92c164543340a0aa45927ebdf6e8034ba85411746b",
    },
    "armeabi-v7a": {
        "libm10rcolour3i.so": "7c65b12f6781a66f3a204cb07dd76d21aeb8769871164723f0361013e87b1155",
        "libm10rsaturation159.so": "514b71e786d68057e55515e279524613b4d3e3e895acd4a4374c79da5ec8513e",
    },
}


def verify(apk, objects):
    report = {}
    with ZipFile(apk) as package:
        for abi, names in PARENT.items():
            for library, reference in names.items():
                path = f"lib/{abi}/{library}"
                digest = sha(sections(package.read(path))[".text"])
                if digest == reference:
                    raise ValueError(f"{path} still contains the 4.07 colour code")
                matches = objects.glob(f"**/obj/{abi}/{library}")
                if not any(sha(sections(p.read_bytes())[".text"]) == digest for p in matches):
                    raise ValueError(f"{path} does not match the fresh native build")
                report[path] = {"parent407TextSha256": reference, "packagedTextSha256": digest}
    return report


if __name__ == "__main__":
    apk, objects, output = map(Path, sys.argv[1:])
    output.write_text(json.dumps({"status": "PASS", "libraries": verify(apk, objects)}, indent=2) + "\n")
