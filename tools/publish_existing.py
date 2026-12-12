"""Upload a supplied, reviewed ZIP as a new draft GitHub prerelease."""
import argparse
import hashlib
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

REPO = 'thisfunny/IranHPdb'

def gh(*args):
    return subprocess.run(['gh', *args], check=True, capture_output=True, text=True).stdout

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--tag', required=True)
    p.add_argument('--archive', type=Path, required=True)
    p.add_argument('--target', required=True, help='Full reviewed commit SHA')
    p.add_argument('--notes', type=Path, required=True)
    a = p.parse_args()
    if not re.fullmatch(r'v[0-9][A-Za-z0-9._-]*', a.tag):
        p.error('Use a version tag beginning with v and a digit.')
    if not re.fullmatch(r'[0-9a-f]{40}', a.target):
        p.error('Target must be a full commit SHA.')
    if not a.archive.is_file() or a.archive.suffix.lower() != '.zip' or not a.notes.is_file():
        p.error('Archive ZIP and release notes must exist.')
    gh('auth', 'status')
    # Listing failures are fatal, not interpreted as absence.
    releases = gh('api', '--paginate', f'repos/{REPO}/releases', '--jq', '.[].tag_name').splitlines()
    tags = gh('api', '--paginate', f'repos/{REPO}/tags', '--jq', '.[].name').splitlines()
    if a.tag in releases or a.tag in tags:
        p.error('Release or tag already exists; refusing to overwrite.')
    gh('api', f'repos/{REPO}/commits/{a.target}', '--jq', '.sha')
    with zipfile.ZipFile(a.archive) as z:
        if z.testzip() is not None:
            p.error('ZIP integrity check failed.')
    with a.archive.open('rb') as f:
        digest = hashlib.file_digest(f, 'sha256').hexdigest()
    with tempfile.TemporaryDirectory() as tmp:
        checksum = Path(tmp) / (a.archive.name + '.sha256')
        checksum.write_text(f'{digest}  {a.archive.name}\n', encoding='ascii')
        print(gh('release', 'create', a.tag, str(a.archive.resolve()), str(checksum),
                 '--repo', REPO, '--target', a.target, '--draft', '--prerelease',
                 '--title', f'IranHpDB {a.tag}', '--notes-file', str(a.notes.resolve())))
    print(f'Draft only. Verify both uploaded assets before publishing. SHA-256: {digest}')

if __name__ == '__main__':
    main()
