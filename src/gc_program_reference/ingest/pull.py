"""
Download all raw source files into resources/, and write a provenance
manifest (resources/manifest.json) recording what was pulled, from where,
and when -- this is what normalize.py reads to populate source_url /
retrieved_date on every derived row.

Usage:
    python -m gc_program_reference.ingest.pull
    python -m gc_program_reference.ingest.pull --overwrite
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests

from gc_program_reference.ingest.sources import SOURCES

BASE_DIR = Path(__file__).resolve().parents[3]
RESOURCES_DIR = BASE_DIR / "resources"


def download_file(url: str, dest: Path, overwrite: bool = False) -> bool:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and not overwrite:
        print(f"[skip] {dest} (already exists)")
        return False
    print(f"[download] {url}\n  -> {dest}")
    with requests.get(url, stream=True, timeout=120) as r:
        r.raise_for_status()
        with dest.open("wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
    return True


def pull_all(overwrite: bool = False) -> dict:
    manifest = {"retrieved_at": datetime.now(timezone.utc).isoformat(), "sources": []}
    for key, source in SOURCES.items():
        target_dir = RESOURCES_DIR / source.subdir
        print(f"\n=== {source.name} ===")
        for f in source.files:
            dest = target_dir / f.filename
            try:
                downloaded = download_file(f.url, dest, overwrite=overwrite)
            except Exception as e:  # noqa: BLE001
                print(f"[error] {f.url}: {e}", file=sys.stderr)
                continue
            manifest["sources"].append(
                {
                    "source_key": key,
                    "filename": f.filename,
                    "url": f.url,
                    "fiscal_year": f.fiscal_year,
                    "license_note": source.license_note,
                    "downloaded_this_run": downloaded,
                    "local_path": str(dest.relative_to(BASE_DIR)),
                }
            )
    manifest_path = RESOURCES_DIR / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2))
    print(f"\nWrote manifest: {manifest_path}")
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)
    pull_all(overwrite=args.overwrite)


if __name__ == "__main__":
    main()
