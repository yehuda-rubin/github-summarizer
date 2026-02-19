# GitHub Repository Summarizer

A FastAPI service that accepts a GitHub repository URL and returns an LLM-generated structured summary including a project description, technologies used, and project structure overview.

---

## Setup Instructions

### 1. Prerequisites

- Python 3.10 or higher
- `pip` package manager

### 2. Clone / Download the Project

```bash
git clone <this-repo-url>
cd github-summarizer
```

### 3. Create a Virtual Environment (Recommended)

```bash
python -m venv .venv
source .venv/bin/activate        # Linux/macOS
.venv\Scripts\activate           # Windows
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Set the API Key

**Linux / macOS:**
```bash
export NEBIUS_API_KEY=your_api_key_here
```

**Windows (CMD):**
```cmd
set NEBIUS_API_KEY=your_api_key_here
```

**Or create a `.env` file in the project root:**
```
NEBIUS_API_KEY=your_api_key_here
```

---

## Running the Server

```bash
uvicorn main:app --host 127.0.0.1 --port 8000
```

The API will be available at `http://localhost:8000`.

Interactive API docs: `http://localhost:8000/docs`

---

## Example Usage

```bash
curl -X POST http://localhost:8000/summarize \
  -H "Content-Type: application/json" \
  -d '{"github_url": "https://github.com/psf/requests"}'
```

**Expected response:**
```json
{
  "summary": "Requests is a simple, elegant HTTP library for Python...",
  "technologies": ["Python", "urllib3", "chardet", "certifi"],
  "structure": "The project is organized with the core library in src/requests/, tests in tests/, and documentation in docs/..."
}
```

---

## Health Check

```bash
curl http://localhost:8000/health
```

---

## LLM Model Choice

**Model: `Qwen/Qwen2.5-72B-Instruct`**

Chosen over Meta-Llama-3.1-70B because Qwen2.5 demonstrates superior instruction-following for structured JSON output tasks, has stronger multilingual code understanding (important for repos in various languages), and consistently produces well-formed JSON without requiring as many retry attempts.

---

## Repository Content Strategy

### What's Included

| Priority | Content | Token Budget |
|----------|---------|-------------|
| 1 | Full README (`.md`, `.rst`, `.txt`) | ~3,000 tokens |
| 2 | Directory tree (file paths only) | ~1,000 tokens |
| 3 | Key config files (`pyproject.toml`, `package.json`, `Dockerfile`, CI workflows, etc.) | ~2,000 tokens |
| 4 | Top-level source files (`.py`, `.js`, `.ts`, `.go`, etc.) | ~4,000 tokens |

**Total budget: ~10,000 tokens sent to LLM**

### What's Skipped (and Why)

- **Binary / media files** — Images, fonts, compiled binaries contain no useful text for summarization.
- **Lock files** (`package-lock.json`, `yarn.lock`, etc.) — Extremely verbose, add zero architectural insight.
- **Dependency directories** (`node_modules/`, `.venv/`, `vendor/`) — Third-party code, not the project itself.
- **Minified files** (`.min.js`, `.min.css`) — Unreadable and redundant with source files.
- **Deep source files** — Files more than one directory level deep (unless in `src/`, `lib/`, `app/`, etc.) are deprioritized to focus on the project's primary architecture.

### Why This Strategy Works

The README gives the human-authored intent of the project. Config files reveal the technology stack, dependencies, and build process. Top-level source files expose the main entry points and architecture. The directory tree provides structural context without blowing the token budget on content. Together these paint a complete picture in ~10,000 tokens.

---

## Error Codes

| HTTP Code | Meaning |
|-----------|---------|
| 400 | Invalid GitHub URL format |
| 404 | Repository not found or private |
| 422 | Repository is empty |
| 429 | GitHub API rate limit exceeded |
| 500 | Unexpected server error |
| 502 | LLM API error or invalid response |
| 504 | Network timeout (GitHub or LLM) |