"""Bind the local package to the game inputs, allowing release-only commits."""
import hashlib
from pathlib import Path
import plistlib
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
INPUTS = ('Game/Config', 'Game/Content', 'Game/Source', 'Game/Build/Mac/Resources',
          'Game/Overburden.uproject', 'tools/pack.sh', 'tools/mac_version.py')


def fingerprint(root=ROOT):
    files = subprocess.check_output(
        ['git', 'ls-files', '-z', '--cached', '--others', '--exclude-standard', '--', *INPUTS],
        cwd=root).split(b'\0')
    # Include licensed runtime inputs even though they are intentionally untracked.
    paths = {root / name.decode() for name in files if name}
    paths.update((root / 'Game/Content/Mannequin').rglob('*.uasset'))
    paths.add(root / 'Game/Content/Film/SM_Flyer.uasset')
    result = hashlib.sha256()
    for path in sorted(paths):
        result.update(path.relative_to(root).as_posix().encode() + b'\0')
        with path.open('rb') as source:
            file_hash = hashlib.sha256()
            for chunk in iter(lambda: source.read(1024 * 1024), b''):
                file_hash.update(chunk)
            result.update(file_hash.digest())
    return result.hexdigest()


if __name__ == '__main__':
    current = fingerprint()
    if len(sys.argv) == 1:
        print(current)
    elif plistlib.loads(Path(sys.argv[1]).read_bytes()).get('CleanSplitInputs') != current:
        sys.exit('Local app does not match the game inputs. Rebuild with tools/pack.sh.')
