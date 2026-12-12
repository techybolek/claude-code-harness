---
name: course-search
description: Search the MEGA.dev course materials (lesson and video transcripts) for what the course says about a topic. Use when asked what the course/lessons/source materials say, recommend or show about anything.
---

# Course search

Materials live in `/home/tromanow/PROJECTS/MEGA/course-materials/`. Episodes are `sXXeYY` (S01–S04, E01–E05).

| Path | What | How to grep |
|---|---|---|
| `audio-transcripts/*.txt` | Lesson talks. One timestamped line per sentence: `[start-end] text` | `grep -niE` then `sed -n` a few lines around each hit |
| `video-transcripts/*.md` | John's build videos. Paragraphs are very long lines | `grep -oiE ".{250}(term).{250}"` |
| `audio-transcripts/*.json` | Duplicate of the `.txt`, one giant line | Skip |
| `audio/*.mp3` | Source audio | Skip |

## Procedure

1. Grep `*.txt` and `*.md` with several synonyms in one alternation (e.g. `haiku|small model|smaller model|cheap model`).
2. Read the context around promising hits; a single line often cuts a sentence in half.
3. Answer with findings ranked by relevance, each with `file:line` (or the episode for `.md`) and a short quote.
4. Separate what the course says from your inference. Say so if the course does not state the point directly.
5. Include counterpoints the course gives.

For broad questions spanning many topics, spawn parallel Explore subagents with `model: haiku`, one per season, told to return quotes with `file:line` only, no conclusions. Judge and synthesize yourself. For a single topic, grep inline: it is faster.
