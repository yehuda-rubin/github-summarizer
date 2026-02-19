import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    NEBIUS_API_KEY: str = os.getenv("NEBIUS_API_KEY", "")
    NEBIUS_BASE_URL: str = "https://api.studio.nebius.com/v1/"
    LLM_MODEL: str = "meta-llama/Llama-3.3-70B-Instruct"

    GITHUB_TOKEN: str = os.getenv("GITHUB_TOKEN", "")
    GITHUB_API_BASE: str = "https://api.github.com"
    HTTP_TIMEOUT: int = 30

    # Token budgets (approximate chars, ~4 chars/token)
    README_CHAR_BUDGET: int = 12_000
    TREE_CHAR_BUDGET: int = 4_000
    CONFIG_CHAR_BUDGET: int = 8_000
    SOURCE_CHAR_BUDGET: int = 16_000

    README_FILENAMES = {"readme.md", "readme.rst", "readme.txt"}
    CONFIG_FILENAMES = {
        "pyproject.toml", "setup.py", "setup.cfg", "package.json",
        "cargo.toml", "go.mod", "pom.xml", "build.gradle",
        "makefile", "dockerfile", "docker-compose.yml",
    }
    SOURCE_EXTENSIONS = {
        ".py", ".js", ".ts", ".go", ".rs", ".java",
        ".cpp", ".c", ".cs", ".rb",
    }
    SKIP_EXTENSIONS = {
        ".png", ".jpg", ".jpeg", ".gif", ".ico", ".pdf", ".exe",
        ".bin", ".woff", ".woff2", ".ttf", ".eot", ".svg", ".mp4",
        ".mp3", ".zip", ".tar", ".gz", ".lock",
    }
    SKIP_DIRS = {
        "node_modules", ".git", "__pycache__", "dist", "build",
        ".venv", "vendor", ".idea", ".vscode",
    }
    SKIP_FILENAMES = {
        "package-lock.json", "yarn.lock", "poetry.lock",
        "pipfile.lock", "cargo.lock",
    }


config = Config()