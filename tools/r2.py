"""Keeps the big reel videos in Cloudflare R2 instead of git / GitHub Pages (same setup as roadtrip-liveroad's
tools/r2.py). Which folders live in R2, the bucket and its public address are set in r2.json:

    {"bucket": "roadtrip-audio", "prefix": "reels/", "host": "https://audio.suryarao.in/",
     "folders": ["deep-generative-models"]}

A video data/<folder>/<file> is stored in the bucket as <prefix><folder>/<file> and played from
<host><prefix><folder>/<file>. The MP4s of those folders are not in git (.gitignore); data/r2-uploaded.json, which
records the MD5 of every video in the bucket, is. build.js reads it, so the site points at R2 for those videos, even
on a computer that doesn't have the files.

    python tools/r2.py sync                    # upload new or changed videos of the R2 folders
    python tools/r2.py sync --dry              # only show what would change
    python tools/r2.py delete <folder>/<file>  # remove one video from the bucket and the record
    node build.js                              # then rebuild videos.json, posters and share pages

Needs wrangler (npm install -g wrangler) logged in to the Cloudflare account that owns the bucket (wrangler login).
"""
import hashlib
import json
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / 'r2.json').read_text(encoding='utf8'))
DONE = ROOT / 'data' / 'r2-uploaded.json'
EXT = {'.mp4': 'video/mp4', '.m4v': 'video/mp4', '.webm': 'video/webm', '.mov': 'video/quicktime'}


def wrangler(*args):
    exe = shutil.which('wrangler') or shutil.which('wrangler.cmd')
    if not exe:
        sys.exit('wrangler not found: npm install -g wrangler, then wrangler login')
    r = subprocess.run([exe, 'r2', 'object', *args, '--remote'], capture_output=True, text=True, encoding='utf8')
    return r.returncode == 0, (r.stderr or r.stdout)[-300:]


def load():
    return json.loads(DONE.read_text(encoding='utf8')) if DONE.exists() else {}


def save(done):
    DONE.write_text(json.dumps(done, indent=1, sort_keys=True), encoding='utf8')


def sync(dry):
    done, up = load(), []
    for folder in CFG['folders']:
        d = ROOT / 'data' / folder
        for f in sorted(d.iterdir()) if d.is_dir() else []:
            if f.suffix.lower() in EXT:
                key = f'{folder}/{f.name}'
                md5 = hashlib.md5(f.read_bytes()).hexdigest()
                if done.get(key) != md5:
                    up.append((key, f, md5))
    print(f'{len(up)} to upload, {len(done)} in the bucket ({CFG["bucket"]}/{CFG["prefix"]})')
    for key, f, _ in up:
        print(f'  {key}  {f.stat().st_size / 1e6:.1f} MB')
    if dry:
        return 0

    def put(item):
        key, f, md5 = item
        ok, err = wrangler('put', f'{CFG["bucket"]}/{CFG["prefix"]}{key}', '--file', str(f),
                           '--content-type', EXT[f.suffix.lower()], '--cache-control', 'public, max-age=86400')
        return key, md5, ok, err

    failed = 0
    with ThreadPoolExecutor(4) as pool:
        for key, md5, ok, err in pool.map(put, up):
            if ok:
                done[key] = md5
                print(f'  uploaded {key}', flush=True)
            else:
                failed += 1
                print(f'  FAILED {key}: {err.strip()}')
    save(done)
    print(f'uploaded {len(up) - failed}, {failed} failed; run node build.js, then commit data/r2-uploaded.json')
    return 1 if failed else 0


def delete(key):
    done = load()
    ok, err = wrangler('delete', f'{CFG["bucket"]}/{CFG["prefix"]}{key}')
    if not ok:
        sys.exit(f'FAILED delete {key}: {err.strip()}')
    done.pop(key, None)
    save(done)
    print(f'deleted {key}')
    return 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf8')
    a = sys.argv[1:]
    if a[:1] == ['sync']:
        sys.exit(sync('--dry' in a))
    if a[:1] == ['delete'] and len(a) == 2:
        sys.exit(delete(a[1]))
    sys.exit(__doc__)
