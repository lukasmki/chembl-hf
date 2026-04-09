"""Download ChEMBL 36 release files from EBI FTP."""

import hashlib
import subprocess
import sys
from pathlib import Path

BASE_URL = "https://ftp.ebi.ac.uk/pub/databases/chembl/ChEMBLdb/releases/chembl_36"

FILES = {
    "chembl_36_sqlite.tar.gz": "5.2G SQLite database (full schema)",
    "chembl_36_chemreps.txt.gz": "274M chemical representations flat file",
    "chembl_uniprot_mapping.txt": "1.1M ChEMBL target → UniProt mapping",
    "checksums.txt": "SHA-256 checksums for all release files",
}


def download(dest_dir: Path, files: list[str] | None = None) -> None:
    dest_dir.mkdir(parents=True, exist_ok=True)
    targets = files or list(FILES.keys())

    # Always grab checksums first so we can verify
    if "checksums.txt" not in targets:
        targets = ["checksums.txt"] + targets

    for name in targets:
        url = f"{BASE_URL}/{name}"
        out = dest_dir / name
        if out.exists():
            print(f"[skip] {name} already exists")
            continue
        print(f"[download] {name}  ({FILES.get(name, '')})")
        # -C - resumes partial downloads
        result = subprocess.run(
            ["curl", "-C", "-", "-L", "-o", str(out), url],
            check=False,
        )
        if result.returncode != 0:
            print(f"[error] curl exited {result.returncode} for {name}", file=sys.stderr)
            sys.exit(1)


def verify(dest_dir: Path) -> None:
    checksums_file = dest_dir / "checksums.txt"
    if not checksums_file.exists():
        print("[warn] checksums.txt not found, skipping verification")
        return

    lines = checksums_file.read_text().splitlines()
    # Format: "<sha256>  <filename>"
    entries = {}
    for line in lines:
        parts = line.split(None, 1)
        if len(parts) == 2:
            sha, fname = parts
            entries[fname.strip()] = sha.strip()

    all_ok = True
    for name, expected_sha in entries.items():
        path = dest_dir / name
        if not path.exists():
            continue
        actual_sha = _sha256(path)
        if actual_sha == expected_sha:
            print(f"[ok] {name}")
        else:
            print(f"[FAIL] {name}: expected {expected_sha}, got {actual_sha}", file=sys.stderr)
            all_ok = False

    if not all_ok:
        sys.exit(1)


def extract(dest_dir: Path) -> Path:
    archive = dest_dir / "chembl_36_sqlite.tar.gz"
    if not archive.exists():
        raise FileNotFoundError(f"{archive} not found — run download() first")
    print(f"[extract] {archive.name} → {dest_dir}/")
    subprocess.run(["tar", "-xzf", str(archive), "-C", str(dest_dir)], check=True)
    db_path = dest_dir / "chembl_36" / "chembl_36.db"
    if not db_path.exists():
        # Some releases put the db directly in dest_dir
        db_path = dest_dir / "chembl_36.db"
    return db_path


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()
