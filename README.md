# 🎵 Music Recommender Simulation — Applied AI System

## Base Project

This system extends **Module 3: Music Recommender Simulation**, a rule-based
content scoring recommender originally built for the Modules 1-3 coursework.
The original project scored songs against a user's stated genre, mood,
energy, and acoustic preferences using a fixed weighted formula, ranked the
catalog, and printed the top matches for a handful of named test profiles
via a command-line table. It had no natural-language input and no way to
verify whether a result actually matched what a user meant.

This project adds an **agentic workflow** on top of that unmodified scoring
engine: a free-text request is parsed into a profile by an LLM, scored by
the original `recommend_songs()` logic unchanged, then critiqued by a
second LLM call that can trigger one adjustment-and-retry if the results
don't fit the request.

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

3. Run the original rule-based demo:

```bash
python -m src.main
```

4. To use the agentic workflow, set up a free Google Gemini API key (get one
   at [aistudio.google.com](https://aistudio.google.com/apikey) — no billing
   required):

```bash
echo "GOOGLE_API_KEY=your-key-here" > .env
```

Then run:

```bash
python -m src.agent_cli "something chill and mellow to study to"
```

Or run it interactively (it will prompt you for a request):

```bash
python -m src.agent_cli
```

### Running Tests

Run the full test suite (recommender + mocked agent reliability tests, no
API key required) with:

```bash
pytest
```

`tests/test_recommender.py` covers the original scoring engine.
`tests/test_agent.py` covers the agentic loop using a mocked Gemini
client, so it runs deterministically with no API cost.

---

## Agentic Workflow (Applied AI System Extension)

### Architecture Overview

See [`diagrams/architecture.mmd`](diagrams/architecture.mmd) for the full
Mermaid source. In short:

1. A free-text request comes in through `src/agent_cli.py`.
2. `parse_request()` (LLM call #1, in `src/agent.py`) turns it into a
   profile (`genre`, `mood`, `energy`, `likes_acoustic`), validated against
   the actual genre/mood vocabulary in `data/songs.csv` and range-checked;
   malformed output falls back to a safe default profile instead of
   crashing.
3. The **unmodified** `recommend_songs()` from `src/recommender.py` scores
   the catalog against that profile — the LLM never touches scoring
   directly, only the profile that feeds it.
4. `critique_recommendations()` (LLM call #2) judges whether the results
   plausibly match the original request and can propose an adjustment.
5. If the critique is malformed or says the results are fine, the original
   recommendations are returned as-is. If it flags a mismatch with a valid
   adjustment, the profile is patched and `recommend_songs()` runs once
   more (a single retry, not a loop) — the response includes an
   explanation of what changed and why.

### Design Decisions

- **The scoring engine was left untouched.** The agentic layer only
  produces and adjusts the *input* profile; this keeps the original,
  already-tested rule-based logic as the single source of truth for
  ranking, and makes the new LLM calls easy to reason about and test in
  isolation.
- **One retry, not a loop.** An unbounded critique/retry loop risks
  runaway API costs and non-termination if the LLM keeps rejecting its own
  results. Capping it at one adjustment keeps behavior predictable and
  bounded.
- **Guardrails validate every LLM response against the real data
  vocabulary** (not just JSON-shape) before it's allowed to reach
  `recommend_songs()`, since an LLM can otherwise invent a genre or mood
  that doesn't exist in the catalog and silently produce a garbage score.
- **Mocked tests for correctness, a separate live script for demo
  evidence.** Reliability tests need to be deterministic and free to run;
  a small separate smoke-test script exercises the real Gemini API for
  reproducible-execution evidence below.
- **LLM provider: Google Gemini (`gemini-2.0-flash`), not a paid API.**
  Chosen specifically because Google AI Studio issues free-tier API keys
  with no billing account required, which keeps the project runnable by
  any grader without needing to add a payment method anywhere.

### Testing Summary

`tests/test_agent.py` has 13 tests covering: valid parsing, markdown-fence
stripping, fallback on invalid JSON / unknown genre-or-mood / out-of-range
energy / missing keys, critique fallback on malformed responses and
invalid adjustments, the full run_agent loop with and without an
adjustment, and confirmation that the critique/retry step never fires more
than once. All 15 tests in the suite (2 original + 13 new) pass with a
mocked LLM client, at zero API cost.

### Sample Interactions

**Example 1 — straightforward request, no adjustment needed:**

```
$ python -m src.agent_cli "give me something heavy and intense to work out to"

Request: "give me something heavy and intense to work out to"

Profile used: {'genre': 'metal', 'mood': 'intense', 'energy': 0.9, 'likes_acoustic': False}

# | Title          | Score | Reasons
--+----------------+-------+---------------------------------------------
1 | Iron Cathedral | 3.40  | genre match (+2.0), energy closeness (+1.40)
2 | Storm Runner   | 2.48  | mood match (+1.0), energy closeness (+1.48)
3 | Gym Hero       | 2.46  | mood match (+1.0), energy closeness (+1.46)
4 | Skyline Pulse  | 1.43  | energy closeness (+1.43)
5 | Sunrise City   | 1.38  | energy closeness (+1.38)
```

**Example 2 — open-ended request, LLM fills in a concrete profile:**

```
$ python -m src.agent_cli "surprise me with something totally different from what I'd normally ask for"

Request: "surprise me with something totally different from what I'd normally ask for"

Profile used: {'genre': 'synthwave', 'mood': 'euphoric', 'energy': 0.8, 'likes_acoustic': False}

# | Title            | Score | Reasons
--+------------------+-------+---------------------------------------------
1 | Night Drive Loop | 3.42  | genre match (+2.0), energy closeness (+1.42)
2 | Skyline Pulse    | 2.28  | mood match (+1.0), energy closeness (+1.28)
3 | Sunrise City     | 1.47  | energy closeness (+1.47)
4 | Concrete Dreams  | 1.47  | energy closeness (+1.47)
5 | Rooftop Lights   | 1.44  | energy closeness (+1.44)
```

**Example 3 — adversarial request that triggers the critique/retry path:**

```
$ python -m src.agent_cli "I want calm classical music but it needs to feel aggressive and intense"

Request: "I want calm classical music but it needs to feel aggressive and intense"

Profile used: {'genre': 'classical', 'mood': 'intense', 'energy': 0.3, 'likes_acoustic': True}

# | Title               | Score | Reasons
--+---------------------+-------+--------------------------------------------------------------------
1 | Moonlit Sonatina    | 3.85  | genre match (+2.0), energy closeness (+1.35), acoustic bonus (+0.5)
2 | Wildflower Road     | 2.00  | energy closeness (+1.50), acoustic bonus (+0.5)
3 | Spacewalk Thoughts  | 1.97  | energy closeness (+1.47), acoustic bonus (+0.5)
4 | Library Rain        | 1.92  | energy closeness (+1.42), acoustic bonus (+0.5)
5 | Coffee Shop Stories | 1.90  | energy closeness (+1.40), acoustic bonus (+0.5)

[agent adjusted results] The recommendations consist mostly of peaceful and relaxed songs from unrelated genres like folk, lofi, and jazz rather than intense classical music.
```

Example 3 is the adversarial "calm genre + aggressive mood" edge case first identified in the base project's Phase 4 evaluation (see `## Anticipated Biases` above). The critique step correctly flagged that the genre-dominant scoring produced results that didn't match the user's stated intensity, and reported that back rather than silently returning a bad match.

### Reproducible Execution Evidence

Setup and full test run:

```
$ python -m venv .venv && source .venv/bin/activate
$ pip install -r requirements.txt
$ echo "GOOGLE_API_KEY=<your-key>" > .env

$ pytest -v
tests/test_agent.py::test_parse_request_valid_json PASSED
tests/test_agent.py::test_parse_request_strips_markdown_fences PASSED
tests/test_agent.py::test_parse_request_falls_back_on_invalid_json PASSED
tests/test_agent.py::test_parse_request_falls_back_on_unknown_genre PASSED
tests/test_agent.py::test_parse_request_falls_back_on_out_of_range_energy PASSED
tests/test_agent.py::test_parse_request_falls_back_on_missing_keys PASSED
tests/test_agent.py::test_critique_good_match PASSED
tests/test_agent.py::test_critique_with_adjustment PASSED
tests/test_agent.py::test_critique_falls_back_on_malformed_response PASSED
tests/test_agent.py::test_critique_falls_back_on_invalid_adjustment_genre PASSED
tests/test_agent.py::test_run_agent_no_adjustment_needed PASSED
tests/test_agent.py::test_run_agent_retries_with_adjustment PASSED
tests/test_agent.py::test_run_agent_only_retries_once PASSED
tests/test_recommender.py::test_recommend_returns_songs_sorted_by_score PASSED
tests/test_recommender.py::test_explain_recommendation_returns_non_empty_string PASSED

15 passed in 0.4s
```

15/15 tests pass: 2 cover the original rule-based scorer, 13 cover the agentic loop's guardrails (schema validation, catalog-vocabulary checks, fallback behavior) and orchestration (no-adjustment path, adjustment/retry path, single-retry cap) — all against a mocked LLM client, at zero API cost and fully deterministic.

The three live runs above (Examples 1-3) are real `python -m src.agent_cli` output against the Gemini API (`gemini-flash-latest`), captured directly from the terminal, demonstrating: end-to-end system behavior on two different free-text inputs, the agentic critique/retry feature actually firing on the adversarial input, and the guardrail/reliability suite passing independently of any live API call.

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

### What the Agentic Extension Taught Me

Adding the agentic layer showed how much of "making an LLM reliable" is
really about constraining it rather than trusting it: the interesting work
wasn't the prompts, it was deciding what the LLM was *not* allowed to do —
not allowed to invent genres outside the catalog, not allowed to touch
scoring directly, not allowed to retry more than once. Keeping the
original rule-based scorer as an untouched, deterministic core made the
whole system much easier to test and debug than if the LLM had been
woven into the scoring logic itself. (The graded responsible-AI reflection
— system limitations, misuse, and AI-collaboration notes — is in
[`model_card.md`](model_card.md).)



