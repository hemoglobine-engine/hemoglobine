"""Stage the checked-in edition without changing the Compendium or its checkers."""
from hashlib import sha256
from pathlib import Path

# The supplied audit covers the original chapters, examples, notes, code and tables.
MANIFEST = "8d1fdae8cc662aa1a3d3473f4c92d48a4f41607bcf9c97aeb2c6b10a9439db96"


def stage_book(book: Path, directory: Path) -> Path:
    manifest = (book / "audit/SHA256SUMS").read_bytes()
    if sha256(manifest).hexdigest() != MANIFEST:
        raise ValueError(f"{book}: unexpected Compendium audit manifest")
    root = directory / "animation-compendium"
    root.mkdir()
    for row in manifest.decode("utf-8").splitlines():
        digest, name = row.split("  ", 1)
        data = (book / name).read_bytes()
        if sha256(data).hexdigest() != digest:
            raise ValueError(f"{book / name} differs from the recorded Compendium edition")
        # Use exactly the bytes we checked. Ignore unlisted local files and caches.
        target = root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    return root
