import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import ValidationError

from github_client import fetch_repo_content, GitHubAPIError
from llm_client import summarize_repo, LLMError
from models import SummarizeRequest, SummarizeResponse, ErrorResponse

app = FastAPI(title="GitHub Repository Summarizer", version="1.0.0")


def error_response(message: str, status_code: int) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=ErrorResponse(message=message).model_dump(),
    )


@app.post(
    "/summarize",
    response_model=SummarizeResponse,
    responses={
        400: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
        502: {"model": ErrorResponse},
        504: {"model": ErrorResponse},
    },
)
async def summarize(request: Request):
    # Parse and validate request body
    try:
        body = await request.json()
    except Exception:
        return error_response("Invalid JSON in request body", 400)

    try:
        req = SummarizeRequest(**body)
    except ValidationError as e:
        msg = e.errors()[0]["msg"] if e.errors() else "Invalid request"
        return error_response(msg, 400)

    # Fetch repository content
    try:
        repo_content = await fetch_repo_content(req.github_url)
    except GitHubAPIError as e:
        return error_response(str(e), e.status_code)
    except httpx.TimeoutException:
        return error_response("Request to GitHub timed out", 504)
    except httpx.HTTPStatusError as e:
        return error_response(f"GitHub API error: {e.response.status_code}", 502)
    except Exception as e:
        return error_response(f"Unexpected error fetching repository: {e}", 500)

    # Call LLM
    try:
        result = await summarize_repo(repo_content)
    except LLMError as e:
        if "timed out" in str(e).lower():
            return error_response(str(e), 504)
        return error_response(str(e), 502)
    except Exception as e:
        return error_response(f"Unexpected error during summarization: {e}", 500)

    # Validate LLM output shape
    try:
        response = SummarizeResponse(
            summary=result.get("summary", ""),
            technologies=result.get("technologies", []),
            structure=result.get("structure", ""),
        )
    except Exception as e:
        return error_response(f"LLM response missing required fields: {e}", 502)

    return response


@app.get("/health")
async def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=False)