import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

import pymupdf


GITHUB_API_BASE = "https://api.github.com"
OUTPUT_DIR = Path("texts")


def _parse_env_line(raw_line: str) -> tuple[str, str] | None:
    """Parse a single .env line into a (key, value) pair, or None if ignored."""
    line = raw_line.strip()
    if not line or line.startswith("#"):
        return None
    line = line.removeprefix("export ").strip()
    if "=" not in line:
        return None
    key, value = (part.strip() for part in line.split("=", 1))
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        value = value[1:-1]
    return key, value


def load_dotenv(env_path: Path = Path(".env")) -> None:
    """Load key=value pairs from a .env file into os.environ if not already set."""
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        parsed = _parse_env_line(raw_line)
        if parsed is not None:
            key, value = parsed
            os.environ.setdefault(key, value)


def get_github_config() -> tuple[str, str, str]:
    """Load environment variables and return (token, owner, repo), exiting if any are missing."""
    load_dotenv()
    required = ("GITHUB_TOKEN", "GITHUB_OWNER", "GITHUB_REPO")
    values = {name: os.environ.get(name, "").strip() for name in required}
    missing = [name for name, value in values.items() if not value]
    if missing:
        print(
            f"Error: Missing required environment variable(s): {', '.join(missing)}.",
            file=sys.stderr,
        )
        sys.exit(1)
    return values["GITHUB_TOKEN"], values["GITHUB_OWNER"], values["GITHUB_REPO"]


def fetch_github_bytes(url: str, token: str, accept: str = "application/vnd.github+json") -> bytes:
    """Send an authenticated GET request to the GitHub REST API and return raw bytes."""
    request = urllib.request.Request(
        url,
        headers={
            "Accept": accept,
            "Authorization": f"Bearer {token}",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "read-pdf-test-python",
        },
    )
    with urllib.request.urlopen(request) as response:
        return response.read()


def list_pdf_entries(owner: str, repo: str, token: str, ref: str = "HEAD") -> list[tuple[str, str]]:
    """Return a list of (path, sha) tuples for all PDF files in the repository."""
    url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/git/trees/{ref}?recursive=1"
    tree_data = json.loads(fetch_github_bytes(url, token))

    if tree_data.get("truncated"):
        print("Warning: Repository tree was truncated by GitHub API.", file=sys.stderr)

    return [
        (item["path"], item["sha"])
        for item in tree_data.get("tree", [])
        if item.get("type") == "blob" and item.get("path", "").lower().endswith(".pdf")
    ]


def fetch_blob_bytes(owner: str, repo: str, sha: str, token: str) -> bytes:
    """Download raw file bytes for a Git blob SHA."""
    url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/git/blobs/{sha}"
    return fetch_github_bytes(url, token, accept="application/vnd.github.raw+json")


def extract_pdf_text(pdf_bytes: bytes) -> str:
    """Extract text from PDF bytes in memory using PyMuPDF."""
    with pymupdf.open(stream=pdf_bytes, filetype="pdf") as doc:
        return "\n".join(page.get_text() for page in doc)


def export_pdf_text(owner: str, repo: str, path: str, sha: str, token: str, output_dir: Path) -> None:
    """Fetch a PDF blob, extract its text in memory, and write it to a .txt file."""
    pdf_bytes = fetch_blob_bytes(owner, repo, sha, token)
    text = extract_pdf_text(pdf_bytes)
    output_path = (output_dir / path).with_suffix(".txt")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(text, encoding="utf-8")
    print(f"Extracted: {path} -> {output_path} ({len(text)} chars)")


def main() -> None:
    token, owner, repo = get_github_config()

    try:
        pdf_entries = list_pdf_entries(owner, repo, token)
    except urllib.error.HTTPError as e:
        print(f"GitHub API error ({e.code}): {e.read().decode('utf-8', errors='replace')}", file=sys.stderr)
        sys.exit(1)

    if not pdf_entries:
        print("No PDF files found in the repository.")
        return

    for path, sha in pdf_entries:
        export_pdf_text(owner, repo, path, sha, token, OUTPUT_DIR)


if __name__ == "__main__":
    main()
