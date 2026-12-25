"""Run the production DNG profile generator side by side with its 3.70 parent."""
from pathlib import Path
import subprocess
import sys
import tempfile


def verify_profiles(parent, candidate):
    package = Path('app/src/main/java/com/particlesdevs/photoncamera/processing')
    with tempfile.TemporaryDirectory(prefix='m9-profile-parity-') as tmp:
        output = Path(tmp)
        baseline = output / 'M9DngProfile370.java'
        baseline.write_text((parent / package / 'M9DngProfile.java').read_text()
                            .replace('M9DngProfile', 'M9DngProfile370'))
        subprocess.run(['java', 'com.sun.tools.javac.Main', '-d', output, baseline,
                        candidate / package / 'M9Saturation.java', candidate / package / 'M9DngProfile.java',
                        Path(__file__).with_name('ProfileParity.java')], check=True)
        subprocess.run(['java', '-Xmx192m', '-cp', output,
                        'com.particlesdevs.photoncamera.processing.ProfileParity',
                        candidate / 'app/src/main/assets/m9/m9_contrast_srgb_firmware.bin'], check=True)


if __name__ == '__main__':
    verify_profiles(*map(Path, sys.argv[1:]))
