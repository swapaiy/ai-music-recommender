# 🎧 Model Card: Music Recommender Simulation

## 1. Model Name

**VibeModel**

---

## 2. Intended Use

VibeModel is a classroom demo of a content-based song recommender.
Users provide genre, mood, energy, and acoustic preference; the model
ranks a small catalog by those values. No collaborative learning
or live adaptation.

---

## 3. How the Model Works

Songs are scored by matches: +2 for genre, +1 for mood, up to +1.5 for
energy closeness, and +0.5 for acoustic preference. The system ranks
by total score and returns simple explanations.

---

## 4. Data

The catalog has 18 songs across 15 genres and 14 moods. Genre coverage
is uneven: lofi has 3 songs, most others have one. Each item includes
several attributes, but scoring uses only genre, mood, energy, and
acousticness.

---

## 5. Strengths

When a close match exists, the model surfaces a relevant song quickly.
Energy-based ranking works well for calm and high-energy profiles,
and explanations are easy to interpret.

---

## 6. Limitations and Bias

Genre is overweighted, so a genre match can outweigh better mood or
energy fits. The catalog is sparse and there is no exploration or
collaborative signal.

---

## 7. Evaluation

Test profiles showed sensible top recommendations for high-energy pop,
chill lofi, and intense rock. One edge case revealed genre dominance and
led to a weight adjustment fix.

---

## 8. Future Work

1. Rebalance or normalize weights.
2. Expand the catalog or add fallbacks.
3. Add diversity/re-ranking.

---

## 9. Personal Reflection

The main lesson: simple weights encode priorities, so tuning them is
critical. Next steps are better weights, more data, and discovery
mechanisms.

---

## 10. Agentic Extension: Limitations and Bias

The agentic layer keeps the same recommender limitations and adds more
risk:
- The parser only maps to known genres/moods from `data/songs.csv`.
- The critique step is an LLM judgment, not ground truth.
- LLM biases can affect how free-text mood language is interpreted.

---

## 11. Misuse Potential and Prevention

- Prompt injection: mitigated by strict schema and vocabulary validation
  in `src/agent.py`.
- API cost abuse: capped at one critique-triggered retry per request.

---

## 12. Testing Surprises

A valid JSON response can still be wrong if it names a genre not in the
catalog. Guardrails validate against the actual catalog vocabulary,
not just JSON shape, so bad LLM output degrades gracefully.

---

## 13. AI-Collaboration Reflection

**Helpful suggestion:** Validate parsed genre/mood values against the
actual set in `data/songs.csv` rather than only checking JSON keys and
types.

**Flawed suggestion:** The assistant initially chose a model ID without
confirming free-tier availability. The working fix was to test actual
available model strings rather than rely on a plausible name.
