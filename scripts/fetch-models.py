"""Download public upstream assets and lock the revisions used locally."""

import json
from pathlib import Path
import re


ASSETS = {
    "RadixArk/Qwen4-35B-A3B-NVFP4": "target",
    "RadixArk/Qwen4-35B-A3B-Dflash2": "draft",
}


def main():
    try:
        from huggingface_hub import HfApi, snapshot_download
    except ImportError:
        raise SystemExit('Install the download client with python3 -m pip install "huggingface_hub>=1,<2".')

    models = Path(__file__).resolve().parents[1] / "models"
    models.mkdir(exist_ok=True)
    lock = models / "revisions.json"
    if lock.exists():
        revisions = json.loads(lock.read_text(encoding="utf-8"))
    else:
        api = HfApi()
        revisions = {repo: api.model_info(repo, token=False).sha for repo in ASSETS}
    if not isinstance(revisions, dict) or set(revisions) != set(ASSETS) or any(
        not isinstance(sha, str) or not re.fullmatch("[0-9a-f]{40}", sha)
        for sha in revisions.values()
    ):
        raise SystemExit("Expected one full public commit SHA per model repository in models/revisions.json.")
    if not lock.exists():
        pending = lock.with_suffix(".tmp")
        pending.write_text(json.dumps(revisions, indent=2) + "\n", encoding="utf-8")
        pending.replace(lock)

    for repo, directory in ASSETS.items():
        snapshot_download(repo_id=repo, revision=revisions[repo],
                          local_dir=models / directory, token=False)
    print("Public assets ready. Keep models/revisions.json to reproduce this asset set.")


if __name__ == "__main__":
    main()
