---
name: make-me-a-podcast-skill
description: Turn a technical source into a two-voice podcast episode as an MP3 - a blog post, research paper or PDF, pull request, specification, RFC, or a bare concept. Researches the topic, writes a host-and-expert conversation made for listening, and renders it locally on CPU with open text-to-speech (no cloud, no API keys). Use when the user asks for a podcast, audio episode, audio explainer, or "something to listen to" about technical material, optionally with a length in minutes.
---

# Make me a podcast

Produce an MP3 in which a host and an expert talk through a technical topic.
The single measure of success is that a technical listener, who cannot see or
re-read anything, follows the whole conversation without effort and enjoys it.

The work has seven steps. Do them in order; each has a file it leaves behind in
a working folder (`podcast-<slug>/` in the current directory unless the user
names a place).

| Step | Leaves behind |
|---|---|
| 0. Setup | a working speech environment |
| 1. Intake | topic, length, audience |
| 2. Research | `notes.md` |
| 3. Episode plan | `plan.md` |
| 4. Script | `script.txt` |
| 5. Speech pass | `script.txt` with zero checker warnings |
| 6. Render | `<slug>.mp3` |
| 7. Deliver | `shownotes.md` and a short report |

`SKILL` below means the folder this file is in.

## 0. Setup

Find out what is installed before anything else:

```bash
bash SKILL/scripts/setup.sh check
```

- `STATUS: READY` prints a `PYTHON:` path. Use that interpreter for every
  script in this skill. Call it `PY` below.
- `STATUS: NOT INSTALLED`: run `bash SKILL/scripts/setup.sh install`. It
  creates an isolated environment in `~/.cache/make-me-a-podcast-skill`, installs pinned
  packages and downloads the speech models (about 2.5 GB in total, a few
  minutes, once). Nothing is installed system-wide, so no need to ask first;
  tell the user it is happening. Start the research step while it runs if you
  can run things in the background.
- `STATUS: PREREQUISITE MISSING`: neither `uv` nor a usable Python exists. The
  output lists the options. These are system-level installs: ask the user which
  they want before running one.

No `ffmpeg` or other system audio tool is needed. After the one-time model
download everything runs offline.

## 1. Intake

You need three things. Take them from the request; do not interview the user.

- **Source**: a link, file, pull request, or just a topic name.
- **Length**: in minutes, default 15. It is a rough target.
- **Audience**: assume a technically knowledgeable listener. Ask one short
  question only if the request gives real reason to doubt it (for example "for
  my non-technical team") or the right depth is unclear in a way that would
  change the episode.

## 2. Research

The source the user gave you is the starting point, not the whole job. An
expert who has only read the abstract makes a dull, shallow episode, and a
confident error spoken in a pleasant voice is worse than one on a page. So:
look things up, do not rely on memory, and follow links.

Read the source completely first, then widen:

- **Blog post or article**: the post, what it links to, the code or paper
  behind it, and at least one outside reaction or critique.
- **Paper (PDF)**: the full text including evaluation and limitations, not just
  abstract and intro (`PY SKILL/scripts/pdf_to_text.py paper.pdf paper.txt` if
  you cannot read PDFs directly). Then the two or three prior works it builds
  on, the code if published, and follow-up or critical discussion.
- **Pull request**: description, the diff itself, linked issues, the review
  discussion (objections and how they were resolved), and enough of the
  surrounding code or design docs to explain why the change is needed.
- **Specification or RFC**: the normative text, the motivation and rejected
  alternatives, the discussion thread, and existing implementations.
- **Concept**: primary sources and good references over summaries; at least
  three independent sources; a concrete real-world use.

Use whatever search and fetch tools you have. If you have none, say so and work
from what the user supplies, and state that limit in the delivery.

Write `notes.md` as you go:

- Facts, each with its source. Numbers exactly as the source states them.
- The motivation: what was broken or missing, and for whom.
- The two or three ideas the work actually turns on.
- Trade-offs, limits, disagreements, open questions.
- A concrete example for each main idea. If the source lacks one, find or
  construct one and mark it as yours.
- **Terms and names** that will be spoken, with how each is pronounced when not
  obvious.

Stop when you could answer a sharp colleague's follow-up questions on every
planned segment. For a 15 minute episode that usually means the source plus
four to eight further documents.

## 3. Episode plan

Write `plan.md` before any dialogue. The host "has a concrete plan in mind";
this is it.

- **The question** the episode answers, in one sentence.
- **The takeaway**: what the listener can say afterwards, in two sentences.
- **Segments** in order, each with: its one idea, the example that carries it,
  the question that leads into the next segment, and a word budget. Budget 175
  words per finished minute overall.
- **What is left out**, deliberately.

Show the user the question and the segment list in a few lines, then continue
without waiting for approval. If they object, adjust.

## 4. Script

Read `references/script-writing.md` now; it defines the two roles, the episode
structure, and how to write for the ear. Then write `script.txt`:

```
# title: Package relay in the mempool
# say: nLockTime = n lock time
HOST: First turn. A turn may continue
over several lines.
EXPERT: The answer.
---
HOST: A line of three dashes starts a new segment (a longer pause).
```

Keep the intro and outro short: name the topic and the question, then start.
`references/example-script.txt` is a complete three-minute script in this format.
Every factual claim in the script must be in `notes.md`.

## 5. Speech pass

Read `references/pronunciation.md`. The speech engine garbles notation:
variable names, digits, versions, symbols, URLs. Rewrite everything into spoken
words, using `# say:` lines for recurring terms. Then check:

```bash
PY SKILL/scripts/render.py script.txt --check --target-minutes 15
```

Fix every warning and re-run until there are none. The check also prints the
estimated length; adjust the script now if it is more than about 15 percent off
the target, because cutting text is cheaper than re-rendering.

## 6. Render

```bash
PY SKILL/scripts/render.py script.txt -o <slug>.mp3 --target-minutes 15
```

Rendering takes roughly 40 percent of the episode's length on a modern CPU.
Each turn is synthesized, transcribed back, and compared with the script;
turns that do not match are retried automatically.

- If turns are still flagged at the end, the output shows the script text next
  to what was heard. Fix the text as `references/pronunciation.md` describes
  and run the same command again. Finished turns are cached, so only changed
  ones are re-synthesized.
- If the final length is far off target, edit the script and re-render.
- Do not deliver with flagged turns you have not looked at.

Voices: the host is `alba`, the expert is `eponine`. Override with
`--host-voice` / `--expert-voice`, or `# host voice:` / `# expert voice:` lines
in the script. Other built-in English voices: `anna`, `azelma`, `bill_boerst`,
`caro_davy`, `charles`, `cosette`, `eve`, `fantine`, `george`, `jane`, `jean`,
`javert`, `marius`, `mary`, `michael`, `paul`, `peter_yearsley`, `stuart_bell`,
`vera`. To let the user compare voices, render a clip of each:
`PY SKILL/scripts/render.py --audition george,charles,paul -o auditions/`.

Imitating a voice from the user's own WAV recording is not set up: it needs a
separate, access-gated model and a Hugging Face login. Stay with the built-in
voices unless the user asks for it and arranges that access.

## 7. Deliver

Write `shownotes.md`: title, one-paragraph summary, the segments with the start
times the renderer printed, and the sources you used as links.

Then tell the user, briefly: the MP3 path, its length, the question the episode
answers, and anything they should know: a pronunciation you could not confirm,
a claim the sources disagree on, something notable you left out.

## If something goes wrong

- **Install fails on a package version**: the pins in `requirements.txt` were
  tested together. Do not loosen `tokenizers<1`; the speech library crashes
  with newer versions.
- **Model download fails**: it comes from Hugging Face on first use. Retry;
  nothing else needs the network.
- **A voice sounds wrong to the user**: audition alternatives (above) and
  re-render. Only the turns of the changed voice are re-synthesized.
- **Very slow render**: use `--no-verify` to skip the transcription check
  only if the user accepts unchecked audio.
