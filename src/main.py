"""
Command line runner for the Music Recommender Simulation.

This file helps you quickly run and test your recommender.

You will implement the functions in recommender.py:
- load_songs
- score_song
- recommend_songs
"""

from src.recommender import load_songs, recommend_songs


# Named test profiles: three realistic tastes, plus one adversarial edge case
# (a genre/mood combo that never co-occurs in the catalog) used in Phase 4 evaluation.
PROFILES = [
    ("High-Energy Pop", {"genre": "pop", "mood": "happy", "energy": 0.85, "likes_acoustic": False}),
    ("Chill Lofi", {"genre": "lofi", "mood": "chill", "energy": 0.35, "likes_acoustic": True}),
    ("Deep Intense Rock", {"genre": "rock", "mood": "intense", "energy": 0.9, "likes_acoustic": False}),
    ("Edge Case: Calm Genre + Aggressive Mood", {"genre": "classical", "mood": "aggressive", "energy": 0.9, "likes_acoustic": False}),
]


def format_table(recommendations) -> str:
    """Renders (song, score, explanation) tuples as an aligned ASCII table with a reasons column."""
    headers = ["#", "Title", "Score", "Reasons"]
    rows = [
        [str(rank), song["title"], f"{score:.2f}", explanation]
        for rank, (song, score, explanation) in enumerate(recommendations, start=1)
    ]

    widths = [
        max(len(headers[i]), *(len(row[i]) for row in rows)) if rows else len(headers[i])
        for i in range(len(headers))
    ]

    def fmt_row(cols):
        return " | ".join(col.ljust(width) for col, width in zip(cols, widths))

    separator = "-+-".join("-" * width for width in widths)
    lines = [fmt_row(headers), separator] + [fmt_row(row) for row in rows]
    return "\n".join(lines)


def main() -> None:
    songs = load_songs("data/songs.csv")
    print(f"Loaded songs: {len(songs)}")

    for label, user_prefs in PROFILES:
        recommendations = recommend_songs(user_prefs, songs, k=5)

        print(f"\n=== {label} ({user_prefs}) ===\n")
        print(format_table(recommendations))
        print()


if __name__ == "__main__":
    main()
