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
coverage is skewed — lofi has 3 songs, the rest have 1 each. Each song has
6 attributes (genre, mood, energy, tempo_bpm, valence, danceability,
acousticness), but I only score on genre, mood, energy, and acousticness.
The rest are loaded but unused. No lyrics, no artist data, no listener info
— it's all hand-authored.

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
