import base64
import re
from pathlib import PurePosixPath
from typing import Optional

import httpx

from config import config


class GitHubAPIError(Exception):
    def __init__(self, message: str, status_code: int):
        super().__init__(message)
        self.status_code = status_code


def _parse_owner_repo(github_url: str) -> tuple[str, str]:
    match = re.match(r"https://github\.com/([^/]+)/([^/]+)/?$", github_url)
    if not match:
        raise GitHubAPIError("Invalid GitHub URL", 400)
    return match.group(1), match.group(2)


def _is_skipped_path(path: str) -> bool:
    parts = path.split("/")
    for part in parts[:-1]:
        if part.lower() in config.SKIP_DIRS:
            return True
    filename = parts[-1].lower()
    if filename in config.SKIP_FILENAMES:
        return True
    if filename.endswith(".min.js") or filename.endswith(".min.css"):
        return True
    suffix = PurePosixPath(path).suffix.lower()
    if suffix in config.SKIP_EXTENSIONS:
        return True
    return False


def _classify_file(path: str) -> Optional[str]:
    """Returns 'readme', 'config', 'source', or None (skip)."""
    if _is_skipped_path(path):
        return None
    filename = PurePosixPath(path).name.lower()
    if filename in config.README_FILENAMES:
        return "readme"
    if filename in config.CONFIG_FILENAMES:
        return "config"
    # .github/workflows yml
    if path.startswith(".github/workflows/") and path.endswith(".yml"):
        return "config"
    suffix = PurePosixPath(path).suffix.lower()
    if suffix in config.SOURCE_EXTENSIONS:
        # Only top-level or one level deep source files
        depth = path.count("/")
        if depth <= 1:
            return "source"
        # Also include files in a top-level src/lib/app/core directory
        top_dir = path.split("/")[0].lower() if "/" in path else ""
        if top_dir in {"src", "lib", "app", "core", "cmd", "pkg"}:
            return "source"
        return None
    return None


async def _fetch_text(client: httpx.AsyncClient, url: str) -> str:
    resp = await client.get(url, timeout=config.HTTP_TIMEOUT)
    if resp.status_code == 404:
        raise GitHubAPIError("Repository not found or is private", 404)
    if resp.status_code == 403:
        raise GitHubAPIError(
            "GitHub API rate limit exceeded. Please try again later.", 429
        )
    resp.raise_for_status()
    return resp.text


async def _fetch_json(client: httpx.AsyncClient, url: str):
    resp = await client.get(url, timeout=config.HTTP_TIMEOUT)
    if resp.status_code == 404:
        raise GitHubAPIError("Repository not found or is private", 404)
    if resp.status_code == 403:
        raise GitHubAPIError(
            "GitHub API rate limit exceeded. Please try again later.", 429
        )
    resp.raise_for_status()
    return resp.json()


def _truncate(text: str, char_budget: int, path: str) -> str:
    if len(text) <= char_budget:
        return text
    lines = text.splitlines()
    result_lines = []
    used = 0
    for line in lines:
        if used + len(line) + 1 > char_budget:
            result_lines.append(f"[... truncated at {len(result_lines)} lines ...]")
            break
        result_lines.append(line)
        used += len(line) + 1
    return "\n".join(result_lines)


async def fetch_repo_content(github_url: str) -> str:
    owner, repo = _parse_owner_repo(github_url)
    headers = {"Accept": "application/vnd.github+json"}
    if config.GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {config.GITHUB_TOKEN}"

    async with httpx.AsyncClient(headers=headers) as client:
        # 1. Get repo tree
        tree_url = f"{config.GITHUB_API_BASE}/repos/{owner}/{repo}/git/trees/HEAD?recursive=1"
        tree_data = await _fetch_json(client, tree_url)

        if "tree" not in tree_data:
            raise GitHubAPIError("Empty or unresolvable repository tree", 422)

        blobs = {item["path"]: item for item in tree_data["tree"] if item["type"] == "blob"}

        if not blobs:
            raise GitHubAPIError("Repository has no files", 422)

        # Classify files
        readmes, configs, sources = [], [], []
        for path in sorted(blobs.keys()):
            cat = _classify_file(path)
            if cat == "readme":
                readmes.append(path)
            elif cat == "config":
                configs.append(path)
            elif cat == "source":
                sources.append(path)

        # 2. Directory tree (just paths, budget capped)
        all_paths = sorted(blobs.keys())
        tree_text = "\n".join(all_paths)
        tree_text = _truncate(tree_text, config.TREE_CHAR_BUDGET, "tree")

        sections: list[str] = [f"## Directory Tree\n```\n{tree_text}\n```"]

        async def fetch_file_content(path: str) -> str:
            url = f"{config.GITHUB_API_BASE}/repos/{owner}/{repo}/contents/{path}"
            data = await _fetch_json(client, url)
            if isinstance(data, dict) and data.get("encoding") == "base64":
                raw = base64.b64decode(data["content"]).decode("utf-8", errors="replace")
                return raw
            return ""

        # 3. READMEs
        readme_used = 0
        for path in readmes:
            if readme_used >= config.README_CHAR_BUDGET:
                break
            content = await fetch_file_content(path)
            budget_left = config.README_CHAR_BUDGET - readme_used
            content = _truncate(content, budget_left, path)
            sections.append(f"## {path}\n```\n{content}\n```")
            readme_used += len(content)

        # 4. Config files
        config_used = 0
        for path in configs:
            if config_used >= config.CONFIG_CHAR_BUDGET:
                break
            content = await fetch_file_content(path)
            budget_left = config.CONFIG_CHAR_BUDGET - config_used
            content = _truncate(content, budget_left, path)
            sections.append(f"## {path}\n```\n{content}\n```")
            config_used += len(content)

        # 5. Source files
        source_used = 0
        for path in sources:
            if source_used >= config.SOURCE_CHAR_BUDGET:
                break
            content = await fetch_file_content(path)
            budget_left = config.SOURCE_CHAR_BUDGET - source_used
            content = _truncate(content, budget_left, path)
            sections.append(f"## {path}\n```\n{content}\n```")
            source_used += len(content)

        return "\n\n".join(sections)