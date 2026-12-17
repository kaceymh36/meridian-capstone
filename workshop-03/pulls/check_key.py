"""Check for the exact Census key without logging credentials or file contents.

Exit codes: 0 = no matches, 1 = matches, 2 = check incomplete.
Only matching file names and commit IDs are printed.
"""

import os
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
from census_counties import ROOT, load_key


def git(*args):
    return subprocess.run(
        ["git", *args], cwd=ROOT, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, check=True,
    ).stdout


def main():
    key = load_key().encode("utf-8")
    matches = set()
    blob_matches = {}

    def contains_key(object_id):
        if object_id not in blob_matches:
            blob_matches[object_id] = key in git("cat-file", "blob", object_id)
        return blob_matches[object_id]

    # Git's own ignore rules select the files eligible for a new commit.
    paths = git("ls-files", "--cached", "--others", "--exclude-standard", "-z")
    for name in set(paths.split(b"\0")) - {b""}:
        path = ROOT / os.fsdecode(name)
        if path.is_symlink():
            content = os.fsencode(os.readlink(path))
        elif path.is_file():
            content = path.read_bytes()
        elif not path.exists():
            continue  # A tracked file deleted from the working tree.
        else:
            raise RuntimeError("Unsupported working-tree entry")
        if key in content:
            matches.add(name)

    # Staged contents can differ from the files currently on disk.
    for entry in git("ls-files", "--stage", "-z").split(b"\0"):
        if not entry:
            continue
        metadata, name = entry.split(b"\t", 1)
        mode, object_id, stage = metadata.split()
        if mode == b"160000":
            raise RuntimeError("Submodule requires a separate check")
        if contains_key(object_id.decode("ascii")):
            matches.add(name)

    # Inspect full snapshots, including files later deleted, on all refs/reflogs.
    commits = git("rev-list", "--all", "--reflog").splitlines()
    for commit in commits:
        commit_id = commit.decode("ascii")
        if key in git("cat-file", "commit", commit_id):
            matches.add(commit)
        for entry in git("ls-tree", "-r", "-z", commit_id).split(b"\0"):
            if not entry:
                continue
            metadata, name = entry.split(b"\t", 1)
            mode, kind, object_id = metadata.split()
            if key in name or (kind == b"blob" and contains_key(object_id.decode("ascii"))):
                matches.update((commit, name))

    for name in sorted(matches):
        # Even a malicious file name must never cause the key to be printed.
        print(os.fsdecode(name.replace(key, b"[REDACTED]")))
    return 1 if matches else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        # Exception details can contain credentials; communicate failure by status.
        sys.exit(2)
