# 🎧 Model Card: Music Recommender Simulation

## 1. Model Name

**VibeModel**

---

## 2. Intended Use

VibeModel is a classroom demo that shows how a content-based recommender
matches user preferences to songs. You tell it your favorite genre, mood,
energy level, and whether you like acoustic tracks—then it ranks songs
based on those attributes. No learning from history, no user comparisons,
no real-time adaptation. It's not how Spotify actually works.

---

## 3. How the Model Works

I score each song against what you want: +2 for genre match, +1 for mood
match, up to +1.5 for energy closeness, +0.5 if you want acoustic and the
song is. Genre scores highest because it's stable; mood shifts more often.
I rank songs by total score and explain why each one made the cut. This is
exactly what I designed in Phase 2.

---

## 4. Data

Started with 10 songs, expanded to 18 to test if the scoring could actually
distinguish between tastes. I have 15 genres across 14 moods, but genre
coverage is skewed lofi has 3 songs, the rest have 1 each. Each song has
6 attributes (genre, mood, energy, tempo_bpm, valence, danceability,
acousticness), but I only score on genre, mood, energy, and acousticness.
The rest are loaded but unused.

---

## 5. Strengths

This model reliably surfaces a clearly relevant song when a track in the
catalog matches the user's genre, mood, and energy. Energy closeness works
well for both calm and high-energy targets, and the explanations make each
recommendation easy to understand.

---

## 6. Limitations and Bias

Genre is currently overweighted, so a single genre match can beat better
mood/energy fits. The catalog is sparse (most genres have one song), and
there's no exploration or collaborative signal, so unexpected but good
recommendations won't appear.

---

## 7. Evaluation

I ran four profile tests and one weight-shift experiment. Typical results:

- High-energy pop, chill lofi, and intense rock profiles all put a sensible
  top song first when the catalog contained a close match.
- An edge case (classical genre + aggressive mood + high energy) showed how
  genre dominance can produce surprising top picks; halving genre weight
  and increasing energy weight fixed that case.

---

## 8. Future Work

1. Rebalance or normalize weights and validate across many profiles.
2. Expand the catalog or add fallbacks so single-song genres don't win by
   default.
3. Add diversity/re-ranking to avoid near-duplicate top results.

---

## 9. Personal Reflection

The weight experiment made the project's main lesson obvious: simple
point values encode priorities. The system can feel smart even when its
behavior is driven by arbitrary weights. Next steps are to tune weights,
grow the dataset, and add mechanisms for discovery.

---

## 10. Agentic Extension: Limitations and Bias

The agentic layer inherits every limitation above (genre dominance, sparse
catalog, no collaborative signal) since it still calls the same unmodified
`recommend_songs()`. It adds its own failure modes on top:

- The parser can only choose from genres/moods that already exist in
  `data/songs.csv`; a request for something genuinely outside the catalog
  (e.g. "K-pop") gets silently mapped to the nearest known label rather
  than reported as unsupported.
- The critique step is itself an LLM judgment call, not a ground-truth
  check — it can rubber-stamp a mediocre match as "good enough," or flag a
  perfectly reasonable match as wrong.
- Both LLM calls reflect whatever biases are baked into the underlying
  model's associations between free-text mood language and genre/mood
  labels (e.g. assuming "sad" implies "acoustic").

---

## 11. Misuse Potential and Prevention

Realistic misuse here is limited given the small, non-sensitive catalog,
but worth naming:

- **Prompt injection via the free-text field.** Since the request text is
  interpolated into an LLM prompt, a user could try to make the model
  ignore instructions and return arbitrary text instead of JSON.
  Prevention: the parser only ever accepts a response that passes strict
  schema + vocabulary validation (`_validate_profile` in `src/agent.py`);
  anything else is discarded and replaced with a safe default, so
  injected instructions can't propagate past the parsing step.
- **API cost abuse.** An unbounded retry loop could be used to run up API
  costs. Prevention: the agent is hard-capped at one critique-triggered
  retry per request, regardless of what the critique says.

---

## 12. Testing Surprises

The most surprising failure mode wasn't a bad LLM response — it was that a
*technically valid* JSON response could still be wrong in ways schema
validation alone doesn't catch (e.g., a syntactically fine adjustment that
names a genre not in the catalog). That's why the guardrail validates
against the actual `data/songs.csv` vocabulary, not just JSON shape.
Malformed/invalid responses turned out to be easy to force and easy to
guard against once mocked tests could target them directly — the harder
case was designing the fallback behavior (default profile vs. discarding
the critique) so a single bad LLM call degrades gracefully instead of
crashing the whole recommendation.

---

## 13. AI-Collaboration Reflection

**Helpful suggestion:** When designing the guardrails, the assistant
suggested validating parsed genre/mood values against the *actual* set
found in `data/songs.csv` rather than just checking that the LLM's JSON
had the right keys and types. This caught a real gap — a schema-valid
response can still name a genre that doesn't exist in the catalog, which
would have silently produced a zero/near-zero score instead of failing
loudly.

**Flawed suggestion:** When we switched providers from Anthropic to Google
Gemini (to avoid a billing requirement), the assistant set `MODEL =
"gemini-2.0-flash"` without checking whether that model ID actually had
free-tier quota available. The first live smoke test failed with a `429
RESOURCE_EXHAUSTED` error reporting a **free-tier limit of 0** requests for
that specific model on this API key — not a rate limit being hit, but no
free quota for it at all. The fix required probing a few other model IDs
(`gemini-2.5-flash`, `gemini-1.5-flash`, `gemini-flash-latest`) to find one
that actually worked (`gemini-flash-latest`), rather than trusting the
first plausible-looking model name. The lesson: a model string that looks
correct and compiles fine can still fail purely on account/tier
eligibility, and that only surfaces by actually making a live call — code
review or mocked tests would never have caught it.
