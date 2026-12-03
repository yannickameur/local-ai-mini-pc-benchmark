"""Read candidate blobs as data and validate against the trusted base checkout."""
import argparse
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from validate_contributions import ROOT, catalog, evidence_file, validate_pr

ALLOWED = re.compile(
    r"data/(?:machines|models|artifacts|campaigns)/[a-z0-9][a-z0-9_-]*\.json"
    r"|data/evidence/[a-z0-9][a-z0-9_-]*(?:/[a-zA-Z0-9_. -]+)+"
)


def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args])


def check(base, head):
    if not all(re.fullmatch(r"[a-f0-9]{40}", value) for value in (base, head)):
        raise ValueError("expected full commit hashes")
    validate_pr(ROOT, base, head)
    changes = [p for p in git("diff", "--no-renames", "--name-only", "-z", base, head).decode().split("\0") if p]
    if not changes:
        raise ValueError("contribution has no changes")
    if len(changes) > 500:
        raise ValueError("contribution exceeds 500 changed files")
    with tempfile.TemporaryDirectory() as work:
        snapshot = Path(work)
        # Existing evidence may refer to archives. Candidate content is added solely as validated data paths.
        for directory in ("data", "machines", "results", "docs"):
            shutil.copytree(ROOT / directory, snapshot / directory, symlinks=True)
        for path in changes:
            if not ALLOWED.fullmatch(path) or any(part in (".","..") for part in Path(path).parts):
                raise ValueError(f"{path}: use a data-only PR for benchmark contributions")
            entry = git("ls-tree", "-z", head, "--", path)
            match = re.fullmatch(rb"100644 blob ([a-f0-9]{40})\t[^\0]+\0", entry)
            if not match:
                raise ValueError(f"{path}: additions or edits must be regular non-executable files")
            blob = match[1].decode()
            if int(git("cat-file", "-s", blob)) > 8_000_000:
                raise ValueError(f"{path}: file exceeds 8 MB")
            target = snapshot / path
            if target.is_symlink() or not target.parent.resolve().is_relative_to(snapshot):
                raise ValueError(f"{path}: unsafe destination")
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                raise ValueError(f"{path}: published data is append-only for external submissions")
            target.write_bytes(git("cat-file", "blob", blob))
            if path.startswith("data/evidence/"):
                evidence_file(snapshot, path)
        catalog(snapshot, trusted=ROOT)
    print("Contribution validated as data. Performance reproduction is a separate review.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base")
    parser.add_argument("head")
    args = parser.parse_args()
    try:
        check(args.base,args.head)
    except (ValueError,OSError,subprocess.CalledProcessError) as error:
        parser.exit(1,f"Contribution validation failed: {error}\n")
