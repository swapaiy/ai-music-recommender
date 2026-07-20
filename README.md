# 🎵 Music Recommender Simulation

## Project Summary


I built a music recommender that looks at song traits (genre, mood, energy, how acoustic it is) and compares them to what you like. Genre gets the most weight because it's pretty consistent, while mood can change day to day. Energy gets compared by how close it is to what you want. For acoustic songs, it just checks if you like them or not. The recommender finds good matches, but it tends to rely too heavily on genre and struggles with songs that don't fit the main styles in the catalog.

---

## How The System Works

I built a simple content-based recommender (no multi-user data) that scores
each song against one user's profile. It uses a few different rule types:

- Exact-match categorical (genre, mood) — fixed points for matches. Genre
  is weighted more because it's usually more stable than mood.
- Numeric closeness (energy) — score = 1 - abs(song.energy -
  user.target_energy) so songs near the desired energy score best.
- Threshold/boolean (acousticness) — a small bonus if a song crosses the
  acoustic threshold and the user likes acoustic tracks.

Per-feature points are summed into a single song score (the Scoring Rule).
The Ranking Rule then sorts the catalog, breaks ties, and returns the top k
results. This keeps scoring and list-level policies separate (e.g., avoid
repeating an artist in the final list).

### Song features used

- `genre` — exact match with `favorite_genre`
- `mood` — exact match with `favorite_mood`
- `energy` — scored by closeness to `target_energy`
- `acousticness` — small bonus if the user likes acoustic and the song is acoustic

### UserProfile features used

- `favorite_genre` — preferred genre
- `favorite_mood` — preferred mood
- `target_energy` — desired energy level
- `likes_acoustic` — acoustic preference

### Algorithm Recipe

```
score = 2.0                          if song.genre == user.favorite_genre else 0
      + 1.0                          if song.mood  == user.favorite_mood  else 0
      + 1.5 * (1 - abs(song.energy - user.target_energy))
      + 0.5                          if user.likes_acoustic and song.acousticness > 0.5 else 0
```

Genre is the strongest signal, mood is second, energy uses closeness, and
acousticness is a simple bonus.

**Sample profile:** chill/lofi listener with `favorite_genre="lofi"`,
`favorite_mood="chill"`, `target_energy=0.35`, `likes_acoustic=True`.
That profile ranks *Library Rain* highest and puts *Storm Runner* and *Iron
Cathedral* near the bottom.

### Data Flow

```mermaid
flowchart LR
    A["Input: UserProfile"] --> B["Process: loop over every song in the catalog, compute score_song(user, song)"]
    B --> C["Output: sort all scored songs, take top k"]
```

### Anticipated Biases

- Genre dominates, so good songs that match mood or energy can get buried.
- New or unlabeled songs get little chance because this is content-based.
- The tiny catalog means few genres are well represented.

---

## Getting Started

### Setup

1. Create a virtual environment (optional but recommended):

   ```bash
   python -m venv .venv
   source .venv/bin/activate      # Mac or Linux
   .venv\Scripts\activate         # Windows

2. Install dependencies

```bash
pip install -r requirements.txt
```

3. Run the app:

```bash
python -m src.main
```

### Running Tests

Run the starter tests with:

```bash
pytest
```

You can add more tests in `tests/test_recommender.py`.

---

## Sample Recommendation Output

`python -m src.main` runs several named test profiles (see Phase 4
evaluation) and prints each as a formatted table. Output for the
"High-Energy Pop" profile (`genre=pop, mood=happy, energy=0.85,
likes_acoustic=False`):

```
=== High-Energy Pop ({'genre': 'pop', 'mood': 'happy', 'energy': 0.85, 'likes_acoustic': False}) ===

# | Title           | Score | Reasons
--+-----------------+-------+----------------------------------------------------------------
1 | Sunrise City    | 4.46  | genre match (+2.0), mood match (+1.0), energy closeness (+1.46)
2 | Gym Hero        | 3.38  | genre match (+2.0), energy closeness (+1.38)
3 | Rooftop Lights  | 2.37  | mood match (+1.0), energy closeness (+1.36)
4 | Storm Runner    | 1.41  | energy closeness (+1.41)
5 | Concrete Dreams | 1.40  | energy closeness (+1.40)
   because: energy closeness (+1.42)
```

**Screenshot or video** *(optional)*: 

---

## Experiments You Tried

Use this section to document the experiments you ran. For example:

- What happened when you changed the weight on genre from 2.0 to 0.5
- What happened when you added tempo or valence to the score
- How did your system behave for different types of users
---

I ran a few quick experiments and noted the results:

- Lowered genre weight from 2.0 to 0.5: recommendations became more diverse by mood and energy, but sometimes surfaced songs that felt off-genre.
- Increased energy multiplier (1.5 -> 2.0): high-energy targets got better matches, low-energy profiles suffered slightly.
- Added a simple tempo feature (+0.5 for tempo within ±10 BPM): improved matches for workout/playlist-style profiles.
- Tested a user with an uncommon favorite_genre: the sparse catalog led to weak matches, confirming the system needs more data or collaborative signals.

## Limitations and Risks

- It only works on a tiny catalog, so it can miss better songs outside the small set it knows.
- It doesn't understand lyrics, language, or deeper musical context.
- It tends to over-favor genre matches, which can hide good songs that fit the user's mood or energy.

You will go deeper on this in your model card.

---

## Reflection

Read and complete `model_card.md`:

[**Model Card**](model_card.md)

I learned that recommenders turn simple feature comparisons into useful predictions: by weighting stable signals like genre more heavily and scoring numeric attributes by closeness, the system can surface songs that match a listener's core tastes and current vibe. Even this small content-based approach highlights how design choices (weights, thresholds) directly shape recommendations.

I also learned where bias creeps in: over-weighting genre can hide good matches in other dimensions, sparse catalogs make some users invisible, and absence of collaborative data prevents discovery of great but atypical songs. These limitations can unfairly favor well-represented genres and artists.



