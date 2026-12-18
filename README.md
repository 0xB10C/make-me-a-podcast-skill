# make-me-a-podcast-skill

An agent skill that turns technical material into a two-voice podcast episode.
Give it a blog post, a research paper, a pull request, a specification or just
a concept, and it researches the topic, writes a conversation between a host
and an expert, and renders an MP3.

Everything runs locally on CPU. No cloud speech service, no API keys, no GPU.

## What you get

- A host who steers the episode and asks the questions a listener would have,
  and an expert who answers them, in two distinct voices.
- A script written for listening: short sentences, examples before
  abstractions, recaps after hard parts, a short intro and outro.
- Technical text that is spoken correctly. Variable names, numbers, versions
  and symbols are rewritten into words before synthesis, so `max_fee_per_gas`
  becomes "max fee per gas" instead of noise.
- A rough target length in minutes (default 15).
- An MP3, plus show notes with the sources and segment times.

## Using it

The skill follows the [Agent Skills](https://agentskills.io) layout: a
`SKILL.md` with instructions, plus scripts and reference files. Put this folder
where your agent looks for skills. For Claude Code:

```bash
git clone https://github.com/0xB10C/make-me-a-podcast-skill ~/.claude/skills/make-me-a-podcast-skill
```

Then ask for an episode:

> Make me a 10 minute podcast about this pull request: \<link\>

> Turn this paper into a podcast: paper.pdf

Any other agent that can read files, run shell commands and search the web can
follow `SKILL.md` the same way.

## Requirements

- Linux or macOS with `bash`. Developed and tested on Linux; on Windows use WSL.
- Either [`uv`](https://docs.astral.sh/uv/) or Python 3.10 to 3.14 with `venv`.
- About 2.5 GB of disk for the packages and models.

On first use the skill checks what is installed and sets up the rest in an
isolated environment under `~/.cache/make-me-a-podcast-skill`. Nothing is installed
system-wide, and `ffmpeg` is not needed. Models are downloaded once from
Hugging Face; after that it works offline.

## How it works

1. **Setup check**: finds or creates the speech environment.
2. **Research**: reads the full source, follows its links and searches further.
3. **Episode plan**: one question to answer, a handful of segments, a word
   budget per segment.
4. **Script**: the dialogue, as a plain text file.
5. **Speech pass**: notation is rewritten into spoken words, and a checker
   flags anything the voices would garble.
6. **Render**: each turn is synthesized with
   [Pocket TTS](https://github.com/kyutai-labs/pocket-tts), transcribed back
   with Whisper and compared with the script. Turns that do not match are
   retried and reported.
7. **Deliver**: the MP3 and show notes.

Rendering takes roughly 40 percent of the episode's length on a modern laptop
CPU.

## Using the renderer on its own

The scripts work without an agent, if you write the script file yourself:

```bash
bash scripts/setup.sh install
PY=~/.cache/make-me-a-podcast-skill/venv/bin/python

# lint the script and estimate its length
$PY scripts/render.py references/example-script.txt --check

# render it
$PY scripts/render.py references/example-script.txt -o episode.mp3

# compare voices
$PY scripts/render.py --audition jean,paul,vera -o auditions/
```

The script format:

```
# title: Why a speech model fits on a laptop CPU
# say: VAE = V A E
HOST: A turn. It may continue
over several lines.
EXPERT: The answer.
---
HOST: Three dashes start a new segment.
```

`# say:` lines replace a term with its spoken form, so the script keeps the
real spelling. The default voices are `alba` (host) and `eponine` (expert);
change them with `--host-voice` and `--expert-voice`.

## Layout

| Path | Purpose |
|---|---|
| `SKILL.md` | The workflow the agent follows |
| `references/script-writing.md` | The two roles, episode structure, writing for the ear |
| `references/pronunciation.md` | Rules for making technical text speakable |
| `references/example-script.txt` | A complete three-minute script |
| `scripts/setup.sh` | Checks and installs dependencies |
| `scripts/render.py` | Script checker and renderer |
| `scripts/pdf_to_text.py` | Extracts text from PDF sources |
| `requirements.txt` | Pinned Python packages |

## Limits

- English only.
- The voices have no speed setting. They speak at about 180 words per minute.
- Built-in voices only. Imitating a voice from your own recording needs a
  separate, access-gated model and is not set up.
- The transcription check catches dropped and garbled phrases, not subtle
  mispronunciations of rare names.

## License

MIT, see [LICENSE](LICENSE). The speech models have their own licenses; see the
[Pocket TTS repository](https://github.com/kyutai-labs/pocket-tts), including
its prohibited uses.
