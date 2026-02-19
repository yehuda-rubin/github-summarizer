# GitHub Repository Summarizer

A FastAPI service that accepts a GitHub repository URL and returns an LLM-generated structured summary including a project description, technologies used, and project structure overview.

---

## Setup Instructions

### 1. Prerequisites

- Python 3.10 or higher
- `pip` package manager

### 2. Clone / Download the Project

```bash
git clone https://github.com/yehuda-rubin/github-summarizer.git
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

## Sending Requests to the API

Once the server is running, you can test it from any terminal. Replace the `github_url` value with any public GitHub repository you want to summarize.

---

### 🐧 Linux / macOS (bash/zsh)

```bash
curl -X POST http://localhost:8000/summarize \
  -H "Content-Type: application/json" \
  -d '{"github_url": "https://github.com/psf/requests"}'
```

---

### 🪟 Windows — PowerShell

> ⚠️ In PowerShell, `curl` is actually `Invoke-WebRequest` and does **not** work like Linux curl. Use `Invoke-RestMethod` instead:

```powershell
Invoke-RestMethod `
  -Uri "http://localhost:8000/summarize" `
  -Method Post `
  -Headers @{"Content-Type" = "application/json"} `
  -Body '{"github_url": "https://github.com/psf/requests"}'
```

To see the full response without truncation:

```powershell
Invoke-RestMethod `
  -Uri "http://localhost:8000/summarize" `
  -Method Post `
  -Headers @{"Content-Type" = "application/json"} `
  -Body '{"github_url": "https://github.com/psf/requests"}' | ConvertTo-Json
```

---

### 🪟 Windows — CMD (Command Prompt)

> ⚠️ In CMD, double quotes inside the JSON body must be escaped with `\"`, and the entire `-d` value must be wrapped in double quotes:

```cmd
curl.exe -X POST http://localhost:8000/summarize ^
  -H "Content-Type: application/json" ^
  -d "{\"github_url\": \"https://github.com/psf/requests\"}"
```

> Note: Use `curl.exe` explicitly (not `curl`) to avoid CMD resolving it to PowerShell's Invoke-WebRequest alias.

---

### Expected Response (all platforms)

```json
{
  "summary": "Requests is a simple, elegant HTTP library for Python...",
  "technologies": ["Python", "urllib3", "chardet", "certifi"],
  "structure": "The project is organized with the core library in src/requests/, tests in tests/, and documentation in docs/..."
}
```

---

## Health Check

**Linux / macOS:**
```bash
curl http://localhost:8000/health
```

**PowerShell:**
```powershell
Invoke-RestMethod -Uri "http://localhost:8000/health"
```

**CMD:**
```cmd
curl.exe http://localhost:8000/health
```

---

## LLM Model Choice

**Model: `meta-llama/Llama-3.3-70B-Instruct`**

Chosen because it is the most capable publicly available model on Nebius Token Factory, with strong instruction-following for structured JSON output and broad code understanding across Python, JavaScript, Go, Rust, and more.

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