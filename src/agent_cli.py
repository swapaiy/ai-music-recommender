"""
Command line entry point for the agentic recommender.

Takes a free-text request (as a CLI argument, or interactively if omitted),
runs it through the parse -> score -> critique -> optional retry loop in
agent.py, and prints the resulting recommendations plus an explanation of
any adjustment the agent made.

Usage:
    python3 -m src.agent_cli "something chill and mellow to study to"
    python3 -m src.agent_cli   # prompts interactively
"""

import sys

from src.agent import run_agent
from src.main import format_table
from src.recommender import load_songs


def main() -> None:
    if len(sys.argv) > 1:
        text = " ".join(sys.argv[1:])
    else:
        text = input("Describe what you want to listen to: ").strip()

    songs = load_songs("data/songs.csv")
    genres = sorted({song["genre"] for song in songs})
    moods = sorted({song["mood"] for song in songs})

    print(f'\nRequest: "{text}"')

    result = run_agent(text, songs, genres, moods, k=5)

    if result.parse_fallback:
        print("\n[warning] Could not parse your request into a profile; used a default profile instead.")

    print(f"\nProfile used: {result.profile}\n")
    print(format_table(result.recommendations))

    if result.adjusted:
        print(f"\n[agent adjusted results] {result.adjustment_explanation}")


if __name__ == "__main__":
    main()
