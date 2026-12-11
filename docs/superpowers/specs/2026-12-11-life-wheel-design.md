# Life Wheel — design (short)

## Intent
The user wants to score 7 life areas every day (1–10) and monitor them over time,
based on the "wheel of life" picture: Environment, Health, Emotions, Mind,
Relationships, Career, Money. The idea from their second picture: "a low score is
contagious" — the weakest area drags the others down, so it should stand out.

## Goals
- Daily check-in in under a minute: 7 scores 1–10, optional short note per area.
- Wheel view like their picture: 7 slices, each filled in proportion to its score.
- "Rope" bar view: 7 bars side by side, the lowest one highlighted as the focus.
- 7-day average per area and a 30-day trend.
- Data stored locally in the app's SQLite DB, per user, like Body & Fuel.

## Non-goals
- No automatic scoring from other data (the app has no data for Career, Money,
  Relationships; a computed score would mislead).
- No reminders/notifications.

## Approaches
1. New page inside Quantum Mind (chosen) — same login, DB, sidebar, styling as
   Body & Fuel; reuses its patterns (static CSS/JS, JSON API, validation).
2. Extend Habits page — mixes yes/no habits with 1–10 scores; cluttered.
3. Separate standalone page/app — loses login and the existing dashboard.

## Decisions (user)
- 7 areas from the picture, scored 1–10 each day.

## Calls made by Claude
- One row per (user, date, area) with UPSERT, so re-scoring a day overwrites it.
- Missing days are gaps, not zeros.
- Health slice shows a hint from Body & Fuel (today's kcal vs target, workouts).
- Page name "Life Wheel", route `/life-wheel`, Indonesian UI text like Body & Fuel.
