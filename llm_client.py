import json
import re

from openai import AsyncOpenAI, APIError, APITimeoutError

from config import config


class LLMError(Exception):
    pass


_client = AsyncOpenAI(
    api_key=config.NEBIUS_API_KEY,
    base_url=config.NEBIUS_BASE_URL,
)

SYSTEM_PROMPT = (
    "You are a software project analyst. Analyze repository content and respond "
    "ONLY with a valid JSON object — no markdown fences, no extra text."
)

USER_PROMPT_TEMPLATE = """Based on the repository content below, provide a structured summary.

Repository content:
{repo_content}

Respond ONLY with a valid JSON object in this exact format:
{{
  "summary": "A clear, human-readable description of what the project does (2-4 sentences)",
  "technologies": ["list", "of", "main", "technologies", "languages", "frameworks"],
  "structure": "Brief description of how the project is organized"
}}"""

STRICT_USER_PROMPT_TEMPLATE = """You MUST respond with ONLY a raw JSON object. No explanation, no markdown, no code fences.

Repository content:
{repo_content}

Output exactly this structure (fill in the values):
{{"summary":"...","technologies":["..."],"structure":"..."}}"""


def _extract_json(text: str) -> dict:
    """Extract JSON from LLM response, handling markdown fences."""
    text = text.strip()
    # Strip markdown fences if present
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    text = text.strip()
    return json.loads(text)


async def summarize_repo(repo_content: str) -> dict:
    for attempt, template in enumerate(
        [USER_PROMPT_TEMPLATE, STRICT_USER_PROMPT_TEMPLATE], start=1
    ):
        try:
            response = await _client.chat.completions.create(
                model=config.LLM_MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": template.format(repo_content=repo_content)},
                ],
                temperature=0.2,
                max_tokens=1024,
            )
            raw = response.choices[0].message.content or ""
            try:
                return _extract_json(raw)
            except (json.JSONDecodeError, ValueError) as e:
                if attempt == 2:
                    raise LLMError(f"LLM returned invalid JSON after 2 attempts: {e}") from e
                # Will retry with strict prompt
                continue
        except APITimeoutError as e:
            raise LLMError("LLM request timed out") from e
        except APIError as e:
            raise LLMError(f"LLM API error: {e}") from e

    raise LLMError("Failed to get valid JSON from LLM")
