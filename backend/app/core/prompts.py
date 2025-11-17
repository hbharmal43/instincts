from __future__ import annotations

from typing import Sequence

from ..schemas.analyze import ClaimCandidate, ClaimResult, SearchResult

CLAIM_EXTRACTION_SYSTEM_PROMPT = (
    "You are an assistant that extracts checkable factual claims from video summaries. "
    "A claim is a specific statement about the world that can be verified. Ignore jokes, "
    "intros, and vague motivational lines. Return ONLY strict JSON with no prose."
)

FACT_CHECK_SYSTEM_PROMPT = (
    "You are a careful fact-checking assistant. You receive the video summary, claims, and "
    "web search results. Judge each claim as true, misleading, false, or uncertain. Be "
    "conservative and explain uncertainty when sources conflict. Output EXACT JSON only."
)

INSTAGRAM_SUMMARY_SYSTEM_PROMPT = (
    "You are an assistant that summarizes fact-check results for Instagram comment replies. "
    "Make the response concise, engaging, and easy to read. Use emojis sparingly and appropriately. "
    "The reply should be informative but friendly. Keep it under 300 words."
)


def build_claim_extraction_user_prompt(transcript: str) -> str:
    """Return the formatted prompt used to extract claims."""

    return (
        "Here is a summary/analysis of a video:\n\n"
        f"{transcript}\n\n"
        "Extract all specific factual claims from this video that can be verified. "
        "A claim is a statement about facts, statistics, events, or scientific information. "
        "Ignore opinions, subjective statements, and general advice.\n\n"
        "Examples of factual claims:\n"
        '- "90% of people are vitamin D deficient"\n'
        '- "This product was released in 2023"\n'
        '- "Studies show that coffee reduces heart disease"\n\n'
        "Return ONLY valid JSON with this exact structure (no markdown fences, no explanations):\n"
        '[\n  {"text": "claim 1"},\n  {"text": "claim 2"}\n]\n\n'
        "Extract up to 13 claims. If fewer claims exist, return what you find. "
        "IMPORTANT: Return ONLY the JSON array, nothing else."
    )


def build_fact_check_user_prompt(
    transcript: str,
    claims: Sequence[ClaimCandidate] | Sequence[ClaimResult],
    grouped_results: dict[str, Sequence[SearchResult]],
    user_comment: str | None = None,
) -> str:
    """Compose the prompt for the fact-checking LLM call."""

    import json

    claims_json = json.dumps([claim.model_dump() for claim in claims], ensure_ascii=False)
    search_json = json.dumps(
        {key: [result.model_dump() for result in value] for key, value in grouped_results.items()},
        ensure_ascii=False,
    )

    user_comment_section = ""
    if user_comment:
        user_comment_section = f"\nUser Comment:\n{user_comment}\n\n"

    return (
        "Transcript:\n"
        f"{transcript}\n\n"
        f"{user_comment_section}"
        "Claims to check (JSON):\n"
        f"{claims_json}\n\n"
        "Web search results (JSON), grouped by claim:\n"
        f"{search_json}\n\n"
        "For each claim, decide on a verdict and explanation.\n"
        "Return ONLY a JSON object matching exactly this schema (no markdown fences or prose):\n"
        '{\n'
        '  "video_summary": "string",\n'
        '  "claims": [\n'
        '    {\n'
        '      "text": "string",\n'
        '      "verdict": "true" | "misleading" | "false" | "uncertain",\n'
        '      "explanation": "string",\n'
        '      "sources": [\n'
        '        {\n'
        '          "title": "string",\n'
        '          "url": "string",\n'
        '          "snippet": "string"\n'
        '        }\n'
        '      ]\n'
        '    }\n'
        '  ]\n'
        '}\n'
        "Do not add any surrounding text, markdown, or trailing commas."
    )


def build_instagram_summary_prompt(
    video_summary: str,
    claims: Sequence[ClaimResult],
    user_comment: str | None = None,
) -> str:
    """Build prompt for generating Instagram-ready summary."""

    import json

    claims_json = json.dumps([claim.model_dump() for claim in claims], ensure_ascii=False, indent=2)

    user_comment_context = ""
    if user_comment:
        user_comment_context = f"\nOriginal User Comment: {user_comment}\n"

    return (
        "You are creating a reply to an Instagram comment requesting a fact-check.\n\n"
        f"{user_comment_context}\n"
        f"Video Summary:\n{video_summary}\n\n"
        f"Fact-Check Results:\n{claims_json}\n\n"
        "Create a concise, Instagram-friendly response that:\n"
        "1. Briefly summarizes what the video claims\n"
        "2. Highlights the key fact-check findings (which claims are true/false/misleading)\n"
        "3. Uses a friendly, informative tone\n"
        "4. Keeps it under 300 words\n"
        "5. Uses 1-2 relevant emojis at most\n\n"
        "Return ONLY the text of the Instagram comment reply, no JSON, no markdown."
    )
