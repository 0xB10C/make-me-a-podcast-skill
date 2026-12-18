# Making technical text speakable

The speech engine reads plain English well and reads notation badly. These rules
come from transcribing its output on test sentences. What went wrong when text
was left as written:

| Written | What came out |
|---|---|
| `max_fee_per_gas` | "max fever gas" |
| `v0.21` | "v zero zero" |
| `AES-128`, `BIP 125` | wrong numbers ("two oh eight", "two oh five") |
| `$3.2 billion` | dropped entirely |
| `10ms` | stuttered and repeated |
| `x = y + 2 when i < n` | symbols silently skipped |
| a URL | noise |

The same content written in words was read correctly every time. So: **the
script contains words only.** `render.py --check` flags what is left.

## Two ways to fix a term

1. **Write it spoken, in the turn.** Best for one-off things: numbers, versions,
   formulas.
2. **Add a `# say:` line in the script header.** Best for a term used many
   times. The script keeps the real spelling (so it stays a readable, greppable
   transcript) and the renderer substitutes the spoken form:

   ```
   # say: nLockTime = n lock time
   # say: max_fee_per_gas = max fee per gas
   # say: kvB = kilo virtual bytes
   # say: PostgreSQL = postgres
   ```

   Matching is case-sensitive and whole-word. Longer terms win over shorter.

## Rules

**Identifiers.** Split into words: `validate_package` → "validate package",
`nLockTime` → "n lock time", `OP_CHECKSIG` → "op check sig", `--max-conns` →
"the max conns flag". Introduce an identifier once ("a function called accept
package"), then refer to it by role ("that function"). More than two or three
distinct identifiers in a minute is too many for a listener; ask whether each
one is needed.

**Acronyms.** Common ones read correctly as written, both spelled-out and
word-like: CPU, API, HTTP, JSON, SQL, GUI, CLI, YAML, RSA, PR. For an unusual
one that must be spelled, write the letters apart: "R B F", "A E S". For one
said as a word that the engine might spell, respell it: "bip" for BIP, "shah"
for SHA if needed. Expand any acronym the listener may not know the first time:
"replace by fee, R B F for short".

**Numbers.** Always in words, the way a person would say them:

- `25` → "twenty-five"; `1,500,000` → "one and a half million"
- `3.5%` → "three and a half percent"; `0.21` → "zero point two one"
- `2048` → "two thousand forty-eight" (or "twenty forty-eight" for a year)
- `SHA-256` → "SHA two fifty-six"; `x86_64` → "x eighty-six sixty-four"
- `10ms` → "ten milliseconds"; `4GB` → "four gigabytes"; `101 kvB` → "a hundred
  and one kilo virtual bytes"
- `$3.2 billion` → "three point two billion dollars"
- `v0.21` → "version zero point twenty-one"; `PR #28970` → "pull request
  twenty-eight nine seventy", or just "the pull request"

Round where precision does not matter to the point.

**Symbols and formulas.** Say the relationship: `x = y + 2` → "x equals y plus
two"; `i < n` → "i is less than n"; `O(n log n)` → "big O of n log n"; `a -> b`
→ "a maps to b" or "a, then b". For anything longer than one clause, describe
what the formula means instead of reading it.

**Code, tables, figures.** Never read. Describe the shape and the one thing
that matters: "it loops over the ancestors and bails out at the first one that
fails", "the table's last row is the surprising one".

**URLs, paths, hashes, commit ids.** Never read. "It's linked in the show
notes." A file path becomes "the validation file" or, if the name matters,
"validation dot c p p".

**Names of people and projects.** If you are unsure how a name is said, look it
up during research (project READMEs often say). Respell phonetically with
`# say:` when the natural reading would be wrong: `# say: Kyutai = cue tie`.
When you cannot find out, say so to the user at delivery instead of guessing
silently.

**Punctuation.** Use commas and full stops for pacing. No parentheses,
brackets, slashes, semicolons, quotes around terms, or markdown.

## When the transcription check flags a turn

After rendering, each turn is transcribed back and compared with the script.
A flagged turn prints both versions. Typical causes and fixes:

- **A phrase is missing or repeated in "heard".** The engine tripped. Usually a
  long sentence or an odd token: split the sentence, respell the token.
- **One word differs and it is a rare name.** Often the transcriber's error,
  not the voice's. If the heard version sounds like the right word said aloud
  ("etcd" heard as "et cetera d" is wrong, "Kubernetes" heard as "kubernetes"
  is fine), respell only if it looks genuinely wrong.
- **The turn is very short** (one or two words). Scores are noisy there; a
  plausible "heard" is fine.

Change the text and render again. Only changed turns are re-synthesized.
