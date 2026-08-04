"""
Reliability tests for the agentic loop in src/agent.py.

These use a mocked Gemini client (no network calls, no API cost, fully
deterministic) so the grader can run the suite without a live API key.
A separate live smoke-test script exercises the real API for demo evidence.
"""

from unittest.mock import MagicMock

from src.agent import (
    DEFAULT_PROFILE,
    critique_recommendations,
    parse_request,
    run_agent,
)

GENRES = ["pop", "lofi", "rock"]
MOODS = ["happy", "chill", "intense"]

SONGS = [
    {"id": 1, "title": "Sunny Days", "artist": "A", "genre": "pop", "mood": "happy",
     "energy": 0.8, "tempo_bpm": 120, "valence": 0.9, "danceability": 0.8, "acousticness": 0.2},
    {"id": 2, "title": "Chill Lofi Loop", "artist": "B", "genre": "lofi", "mood": "chill",
     "energy": 0.35, "tempo_bpm": 80, "valence": 0.6, "danceability": 0.5, "acousticness": 0.9},
    {"id": 3, "title": "Heavy Riffs", "artist": "C", "genre": "rock", "mood": "intense",
     "energy": 0.9, "tempo_bpm": 160, "valence": 0.5, "danceability": 0.4, "acousticness": 0.1},
]


def make_mock_client(response_texts):
    """Builds a mock Gemini client whose models.generate_content() returns the
    given response texts in order, one per call."""
    client = MagicMock()
    responses = [MagicMock(text=text) for text in response_texts]
    client.models.generate_content.side_effect = responses
    return client


# --- parse_request ---

def test_parse_request_valid_json():
    client = make_mock_client(['{"genre": "pop", "mood": "happy", "energy": 0.8, "likes_acoustic": false}'])
    profile, fell_back = parse_request("upbeat pop please", GENRES, MOODS, client=client)
    assert fell_back is False
    assert profile == {"genre": "pop", "mood": "happy", "energy": 0.8, "likes_acoustic": False}


def test_parse_request_strips_markdown_fences():
    client = make_mock_client(['```json\n{"genre": "lofi", "mood": "chill", "energy": 0.3, "likes_acoustic": true}\n```'])
    profile, fell_back = parse_request("something to study to", GENRES, MOODS, client=client)
    assert fell_back is False
    assert profile["genre"] == "lofi"


def test_parse_request_falls_back_on_invalid_json():
    client = make_mock_client(["not json at all"])
    profile, fell_back = parse_request("garbled request", GENRES, MOODS, client=client)
    assert fell_back is True
    assert profile == DEFAULT_PROFILE


def test_parse_request_falls_back_on_unknown_genre():
    client = make_mock_client(['{"genre": "opera", "mood": "happy", "energy": 0.5, "likes_acoustic": false}'])
    profile, fell_back = parse_request("something operatic", GENRES, MOODS, client=client)
    assert fell_back is True
    assert profile == DEFAULT_PROFILE


def test_parse_request_falls_back_on_out_of_range_energy():
    client = make_mock_client(['{"genre": "pop", "mood": "happy", "energy": 5.0, "likes_acoustic": false}'])
    profile, fell_back = parse_request("very high energy", GENRES, MOODS, client=client)
    assert fell_back is True


def test_parse_request_falls_back_on_missing_keys():
    client = make_mock_client(['{"genre": "pop", "mood": "happy"}'])
    profile, fell_back = parse_request("incomplete", GENRES, MOODS, client=client)
    assert fell_back is True


# --- critique_recommendations ---

def build_recs():
    from src.recommender import recommend_songs
    profile = {"genre": "pop", "mood": "happy", "energy": 0.8, "likes_acoustic": False}
    return profile, recommend_songs(profile, SONGS, k=2)


def test_critique_good_match():
    profile, recs = build_recs()
    client = make_mock_client(['{"good_match": true, "adjustment": null, "explanation": "fits the vibe"}'])
    result = critique_recommendations("upbeat pop please", profile, recs, GENRES, MOODS, client=client)
    assert result["good_match"] is True
    assert result["adjustment"] is None


def test_critique_with_adjustment():
    profile, recs = build_recs()
    client = make_mock_client([
        '{"good_match": false, "adjustment": {"mood": "intense"}, "explanation": "user wanted something more intense"}'
    ])
    result = critique_recommendations("something intense", profile, recs, GENRES, MOODS, client=client)
    assert result["good_match"] is False
    assert result["adjustment"] == {"mood": "intense"}


def test_critique_falls_back_on_malformed_response():
    profile, recs = build_recs()
    client = make_mock_client(["garbage, not json"])
    result = critique_recommendations("anything", profile, recs, GENRES, MOODS, client=client)
    assert result["good_match"] is True
    assert result["adjustment"] is None


def test_critique_falls_back_on_invalid_adjustment_genre():
    profile, recs = build_recs()
    client = make_mock_client([
        '{"good_match": false, "adjustment": {"genre": "opera"}, "explanation": "bad"}'
    ])
    result = critique_recommendations("anything", profile, recs, GENRES, MOODS, client=client)
    assert result["good_match"] is True
    assert result["adjustment"] is None


# --- run_agent (full loop) ---

def test_run_agent_no_adjustment_needed():
    client = make_mock_client([
        '{"genre": "pop", "mood": "happy", "energy": 0.8, "likes_acoustic": false}',
        '{"good_match": true, "adjustment": null, "explanation": "fits the vibe"}',
    ])
    result = run_agent("upbeat pop please", SONGS, GENRES, MOODS, k=2, client=client)
    assert result.adjusted is False
    assert result.parse_fallback is False
    assert len(result.recommendations) == 2
    assert result.profile["genre"] == "pop"


def test_run_agent_retries_with_adjustment():
    client = make_mock_client([
        '{"genre": "pop", "mood": "happy", "energy": 0.5, "likes_acoustic": false}',
        '{"good_match": false, "adjustment": {"genre": "rock", "mood": "intense"}, "explanation": "user actually wanted heavier music"}',
    ])
    result = run_agent("give me something heavy", SONGS, GENRES, MOODS, k=2, client=client)
    assert result.adjusted is True
    assert result.profile["genre"] == "rock"
    assert result.profile["mood"] == "intense"
    assert result.adjustment_explanation == "user actually wanted heavier music"
    assert client.models.generate_content.call_count == 2


def test_run_agent_only_retries_once():
    """Even if the critique keeps saying good_match=false, run_agent only calls
    the critique once (single retry), never looping indefinitely."""
    client = make_mock_client([
        '{"genre": "pop", "mood": "happy", "energy": 0.5, "likes_acoustic": false}',
        '{"good_match": false, "adjustment": {"genre": "rock"}, "explanation": "adjusted"}',
    ])
    run_agent("anything", SONGS, GENRES, MOODS, k=2, client=client)
    assert client.models.generate_content.call_count == 2
