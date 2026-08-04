# 🎵 Music Recommender Simulation — Applied AI System

## Base Project

This extends the Module 3 rule-based recommender. The original system
scored songs by genre, mood, energy, and acoustic traits, ranked the
catalog, and printed top matches. It had no natural-language input or a
check that the output matched the request.

The extension adds an agentic layer: text request → LLM profile → unchanged
`recommend_songs()` → LLM critique → optional single adjustment.

## Project Summary

The recommender matches song traits to a user profile. Genre is the
strongest signal, mood is secondary, energy is scored by closeness, and
acousticness is a small bonus. It works for core tastes but can overvalue
genre and miss rare or mixed requests.

---

## How the System Works

- Exact-match scoring for `genre` and `mood`.
- Energy scored by `1 - abs(song.energy - user.target_energy)`.
- Acoustic bonus when the user likes acoustic tracks.

### Score formula

```
score = 2.0                          if song.genre == user.favorite_genre else 0
      + 1.0                          if song.mood  == user.favorite_mood  else 0
      + 1.5 * (1 - abs(song.energy - user.target_energy))
      + 0.5                          if user.likes_acoustic and song.acousticness > 0.5 else 0
```

### Features used

- `favorite_genre`
- `favorite_mood`
- `target_energy`
- `likes_acoustic`

### Biases

- Genre dominates recommendations.
- Small catalog means sparse coverage.
- Content-based scoring limits discovery.

---

## Getting Started

1. Create a virtual environment:
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Run the rule-based demo:
   ```bash
   python -m src.main
   ```
4. For the agentic workflow, add a Gemini API key:
   ```bash
   echo "GOOGLE_API_KEY=your-key-here" > .env
   ```

Run the agentic demo:

```bash
python -m src.agent_cli "something chill and mellow to study to"
```

### Running Tests

```bash
pytest
```

`tests/test_recommender.py` covers the scorer.
`tests/test_agent.py` covers the agentic workflow with mocked Gemini.

---

## Agentic Workflow

1. `src/agent_cli.py` receives the request.
2. `parse_request()` converts it to a validated profile.
3. `recommend_songs()` scores the catalog unchanged.
4. `critique_recommendations()` checks whether the output fits.
5. If needed, one adjustment is applied and the recommendations rerun.

### Design decisions

- Keep the original scorer unchanged.
- Allow only one retry.
- Validate LLM outputs against actual genre/mood labels.
- Use mocked tests for deterministic validation.

---

## Testing

The suite covers parsing, fallback behavior, critique handling,
single-retry behavior, and original scoring correctness.

---

## Example

```
$ python -m src.agent_cli "give me something heavy and intense to work out to"

Profile used: {'genre': 'metal', 'mood': 'intense', 'energy': 0.9, 'likes_acoustic': False}
```

The system scores and ranks songs according to the fixed rule-based logic.

---

## Limitations

- Tiny catalog limits recommendation quality.
- No lyrics, language, or deeper music semantics.
- Genre can overshadow mood and energy.

---

## Reflection

This project shows how a deterministic scorer can be combined with LLM-based
input parsing and critique, while keeping the scoring logic fixed and
guarded against invalid LLM output.
