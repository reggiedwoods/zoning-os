"""make sources: copy each manifest file from SOURCE_PDF_DIR and verify its sha256."""

import hashlib
import os
import shutil
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "data" / "sources.toml"
TARGET = ROOT / "data" / "source"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def copy_sources(source_dir: Path, manifest: Path = MANIFEST, target: Path = TARGET) -> list[str]:
    """Returns one problem per missing or mismatched file."""
    target.mkdir(parents=True, exist_ok=True)
    sources = tomllib.loads(manifest.read_text())["sources"]
    problems = []
    for source in sources:
        origin = source_dir / source["file"]
        if not origin.is_file():
            problems.append(f"missing: {origin}")
            continue
        actual = sha256(origin)
        if actual != source["sha256"]:
            problems.append(f"sha256 mismatch: {source['file']} is {actual}")
            continue
        shutil.copy2(origin, target / source["file"])
    return problems


def main() -> int:
    source_dir = Path(os.environ.get("SOURCE_PDF_DIR") or Path.home() / "Downloads")
    problems = copy_sources(source_dir)
    for problem in problems:
        sys.stderr.write(problem + "\n")
    if not problems:
        sys.stdout.write(f"copied sources into {TARGET}\n")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
