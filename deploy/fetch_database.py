"""Download database/medfinder.db at container start if it is not there yet.

The 234 MB catalog cannot live in git. On the cloud host it sits in a PRIVATE
Hugging Face dataset repo and is fetched with a read token kept as a host secret:

    MEDFINDER_DB_REPO   e.g. "your-name/medfinder-db" (dataset repo)
    MEDFINDER_DB_FILE   file name inside it (default medfinder.db)
    HF_TOKEN            read token (secret; never printed)

Exits non-zero only when the database is missing and cannot be fetched, so the
host shows a clear error instead of a site that returns 500 on every search.
"""

import os
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TARGET = ROOT / "database" / "medfinder.db"


def main():
    if TARGET.is_file() and TARGET.stat().st_size > 1_000_000:
        print(f"Database present: {TARGET} ({TARGET.stat().st_size // 1_000_000} MB)")
        return 0
    repo = os.environ.get("MEDFINDER_DB_REPO", "").strip()
    if not repo:
        print("MEDFINDER_DB_REPO is not set and database/medfinder.db is missing.", file=sys.stderr)
        return 1
    filename = os.environ.get("MEDFINDER_DB_FILE", "medfinder.db").strip() or "medfinder.db"
    from huggingface_hub import hf_hub_download

    print(f"Downloading {filename} from dataset {repo} ...")
    cached = hf_hub_download(
        repo_id=repo, filename=filename, repo_type="dataset",
        token=os.environ.get("HF_TOKEN") or None,
    )
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(cached, TARGET)
    print(f"Database ready: {TARGET.stat().st_size // 1_000_000} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
