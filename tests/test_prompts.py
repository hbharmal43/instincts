from backend.app.core import prompts
from backend.app.schemas.analyze import ClaimCandidate, SearchResult


def test_claim_prompt_contains_transcript():
    transcript = "Gravity is fake"
    prompt = prompts.build_claim_extraction_user_prompt(transcript)
    assert transcript in prompt
    assert "13 specific factual claims" in prompt


def test_fact_check_prompt_includes_json():
    claims = [ClaimCandidate(text="The sky is green")]
    grouped = {
        "The sky is green": [
            SearchResult(title="NOAA", url="https://noaa.gov", snippet="Sky is blue"),
        ]
    }
    prompt = prompts.build_fact_check_user_prompt(
        transcript="Testing transcript",
        claims=claims,
        grouped_results=grouped,
    )

    assert "Testing transcript" in prompt
    assert "The sky is green" in prompt
    assert "noaa.gov" in prompt.lower()
