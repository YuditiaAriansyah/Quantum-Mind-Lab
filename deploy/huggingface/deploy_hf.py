"""Deploy the web app to a Hugging Face Space (Docker SDK).

Uploads only git-tracked files needed to build the container (Dockerfile,
.dockerignore, web_app/), so local user data (SQLite DB, journal entries,
backups) never leaves this machine. Space README comes from this folder.

Usage (from the repo root):
    pip install huggingface_hub
    hf auth login                     # paste a token with write access
    python deploy/huggingface/deploy_hf.py <username>/<space-name>
"""
import subprocess
import sys
from pathlib import Path

from huggingface_hub import CommitOperationAdd, HfApi

ROOT = Path(__file__).resolve().parents[2]
SPACE_README = Path(__file__).with_name("README.md")


def tracked_files():
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, check=True,
                         capture_output=True, text=True).stdout.splitlines()
    return [f for f in out if f in ("Dockerfile", ".dockerignore") or f.startswith("web_app/")]


def main():
    if len(sys.argv) != 2 or "/" not in sys.argv[1]:
        sys.exit("Usage: python deploy/huggingface/deploy_hf.py <username>/<space-name>")
    repo_id = sys.argv[1]

    files = tracked_files()
    ops = [CommitOperationAdd(path_in_repo=f, path_or_fileobj=str(ROOT / f)) for f in files]
    ops.append(CommitOperationAdd(path_in_repo="README.md", path_or_fileobj=str(SPACE_README)))

    api = HfApi()
    api.create_repo(repo_id, repo_type="space", space_sdk="docker", exist_ok=True)
    api.create_commit(repo_id, repo_type="space", operations=ops,
                      commit_message="Deploy Quantum Mind web app")
    print(f"Uploaded {len(ops)} files. Build logs: https://huggingface.co/spaces/{repo_id}")


if __name__ == "__main__":
    main()
