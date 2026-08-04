"""
Agentic workflow layer on top of the rule-based recommender.

Loop: free-text request -> LLM parses it into a user profile -> the existing,
unmodified recommend_songs() scores the catalog -> a second LLM call critiques
whether the results match the vibe -> if not, one adjustment + retry -> return
recommendations plus an explanation of any adjustment made.

The LLM never scores songs itself; it only ever produces the profile that
recommend_songs() consumes, and reviews the resulting titles/reasons.
"""

import json
import logging
import os
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from google import genai
from dotenv import load_dotenv

from src.recommender import recommend_songs

load_dotenv()

logger = logging.getLogger(__name__)

MODEL = "gemini-flash-latest"

DEFAULT_PROFILE = {
    "genre": "pop",
    "mood": "happy",
    "energy": 0.6,
    "likes_acoustic": False,
}


class GuardrailError(Exception):
    """Raised when an LLM response fails schema validation."""


@dataclass
class AgentResult:
    profile: Dict
    recommendations: List[Tuple[Dict, float, str]]
    adjusted: bool
    adjustment_explanation: Optional[str]
    parse_fallback: bool


def _client() -> genai.Client:
    return genai.Client(api_key=os.environ["GOOGLE_API_KEY"])


def _extract_json(text: str) -> Dict:
    """Strips markdown code fences (if present) and parses the remaining text as JSON."""
    stripped = text.strip()
    if stripped.startswith("```"):
        stripped = stripped.split("```")[1]
        if stripped.startswith("json"):
            stripped = stripped[len("json"):]
    return json.loads(stripped.strip())


def _validate_profile(data: Dict, genres: List[str], moods: List[str]) -> Dict:
    """Guardrail: enforce required keys, types, and known catalog vocab before this ever
    reaches recommend_songs(). Raises GuardrailError on any violation."""
    required = {"genre", "mood", "energy", "likes_acoustic"}
    missing = required - data.keys()
    if missing:
        raise GuardrailError(f"missing keys: {missing}")

    if data["genre"] not in genres:
        raise GuardrailError(f"unknown genre: {data['genre']!r}")
    if data["mood"] not in moods:
        raise GuardrailError(f"unknown mood: {data['mood']!r}")
    if not isinstance(data["energy"], (int, float)) or not (0.0 <= data["energy"] <= 1.0):
        raise GuardrailError(f"energy out of range: {data['energy']!r}")
    if not isinstance(data["likes_acoustic"], bool):
        raise GuardrailError(f"likes_acoustic not a bool: {data['likes_acoustic']!r}")

    return {
        "genre": data["genre"],
        "mood": data["mood"],
        "energy": float(data["energy"]),
        "likes_acoustic": data["likes_acoustic"],
    }


def parse_request(text: str, genres: List[str], moods: List[str], client: Optional[genai.Client] = None) -> Tuple[Dict, bool]:
    """Calls the LLM to turn a free-text request into a user profile dict.

    Returns (profile, fell_back). On any malformed/invalid LLM output, logs a
    warning and falls back to DEFAULT_PROFILE rather than raising, so a single
    bad LLM response never crashes the recommender.
    """
    client = client or _client()
    prompt = f"""A user wants song recommendations. Convert their request into a JSON object
with exactly these keys: genre, mood, energy, likes_acoustic.

- genre must be exactly one of: {genres}
- mood must be exactly one of: {moods}
- energy is a float between 0.0 (calm) and 1.0 (high energy)
- likes_acoustic is a boolean

Respond with ONLY the JSON object, no other text.

User request: "{text}\""""

    response = client.models.generate_content(model=MODEL, contents=prompt)
    raw = response.text

    try:
        data = _extract_json(raw)
        profile = _validate_profile(data, genres, moods)
        return profile, False
    except (json.JSONDecodeError, GuardrailError) as e:
        logger.warning("parse_request: falling back to default profile (%s); raw response: %r", e, raw)
        return dict(DEFAULT_PROFILE), True


def critique_recommendations(
    text: str,
    profile: Dict,
    recommendations: List[Tuple[Dict, float, str]],
    genres: List[str],
    moods: List[str],
    client: Optional[genai.Client] = None,
) -> Dict:
    """Calls the LLM to judge whether the recommendations match the user's original vibe.

    Returns a dict: {"good_match": bool, "adjustment": dict | None, "explanation": str}.
    On malformed LLM output, falls back to {"good_match": True, "adjustment": None, ...}
    so a bad critique response can't force a retry loop.
    """
    client = client or _client()
    titles = [
        f"{song['title']} (genre={song['genre']}, mood={song['mood']}, energy={song['energy']})"
        for song, _score, _reason in recommendations
    ]
    prompt = f"""A user asked for song recommendations with this request: "{text}"

Their request was translated into this profile: {profile}
The system recommended these songs: {titles}

Judge whether these recommendations plausibly match the user's original request.
Respond with ONLY a JSON object with exactly these keys:
- good_match: boolean
- adjustment: null, or an object with any of {{genre, mood, energy, likes_acoustic}} to change
  (only include this if good_match is false; genre must be one of {genres}, mood one of {moods})
- explanation: a one-sentence explanation of your judgment
"""

    response = client.models.generate_content(model=MODEL, contents=prompt)
    raw = response.text

    try:
        data = _extract_json(raw)
        if "good_match" not in data or not isinstance(data["good_match"], bool):
            raise GuardrailError("missing/invalid good_match")
        if "explanation" not in data or not isinstance(data["explanation"], str):
            raise GuardrailError("missing/invalid explanation")

        adjustment = data.get("adjustment")
        if adjustment is not None:
            if not isinstance(adjustment, dict):
                raise GuardrailError("adjustment not an object")
            if "genre" in adjustment and adjustment["genre"] not in genres:
                raise GuardrailError(f"unknown adjustment genre: {adjustment['genre']!r}")
            if "mood" in adjustment and adjustment["mood"] not in moods:
                raise GuardrailError(f"unknown adjustment mood: {adjustment['mood']!r}")

        return {
            "good_match": data["good_match"],
            "adjustment": adjustment,
            "explanation": data["explanation"],
        }
    except (json.JSONDecodeError, GuardrailError) as e:
        logger.warning("critique_recommendations: ignoring malformed critique (%s); raw response: %r", e, raw)
        return {"good_match": True, "adjustment": None, "explanation": "critique unavailable; kept original results"}


def run_agent(
    text: str,
    songs: List[Dict],
    genres: List[str],
    moods: List[str],
    k: int = 5,
    client: Optional[genai.Client] = None,
) -> AgentResult:
    """Runs the full parse -> score -> critique -> optional single retry loop."""
    client = client or _client()

    profile, parse_fallback = parse_request(text, genres, moods, client=client)
    recommendations = recommend_songs(profile, songs, k=k)

    critique = critique_recommendations(text, profile, recommendations, genres, moods, client=client)

    if critique["good_match"] or not critique["adjustment"]:
        return AgentResult(
            profile=profile,
            recommendations=recommendations,
            adjusted=False,
            adjustment_explanation=None,
            parse_fallback=parse_fallback,
        )

    adjusted_profile = {**profile, **critique["adjustment"]}
    adjusted_recommendations = recommend_songs(adjusted_profile, songs, k=k)

    return AgentResult(
        profile=adjusted_profile,
        recommendations=adjusted_recommendations,
        adjusted=True,
        adjustment_explanation=critique["explanation"],
        parse_fallback=parse_fallback,
    )
