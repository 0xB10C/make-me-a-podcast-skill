# Writing the script

The listener cannot re-read, skim, or see a diagram. They are probably walking,
driving or doing dishes. Everything below follows from that.

## The two voices

**HOST** is the moderator and the listener's advocate. The host owns the plan:
they know where the episode is going and steer it there. The host:

- Opens each segment by saying what it is about and why it matters now.
- Asks the question the listener is about to have, at the moment they have it.
- Restates a hard answer in one plain sentence before moving on ("So the short
  version is…"), and gets corrected if the restatement is slightly off. That
  correction is often the most instructive line in the episode.
- Connects topics: "That's the same trade-off we saw with the cache earlier."
- Pushes back: "Why not just…?", "What does that cost?", "Who disagrees?"
- Is technically competent. The host does not play dumb or say "wow". They
  know the field, not this particular piece of work.

**EXPERT** knows the material in depth (from your research). The expert:

- Answers the question that was asked, first, in one or two sentences. Detail
  comes after.
- Gives the concrete case before the abstraction: an example input, a real
  number, a failure that happened. Then the general rule.
- Says what is uncertain, contested or unmeasured, and attributes claims: "the
  authors report", "one reviewer objected that".
- Has opinions where the sources support them, labelled as judgment.

Both speak like colleagues, not presenters. Contractions, short sentences, the
occasional "right" or "hang on". No mutual praise ("great question"), no
catchphrases, no forced jokes.

## Structure

1. **Cold open, 2 to 4 turns.** The host names the topic and the one question
   the episode answers, and why a technical person should care. No "welcome to
   the show", no host names, no biographies. Under 60 words before the first
   real question.
2. **Ground, 10 to 15 percent.** What problem exists, for whom, and what was
   done before. Define the two or three terms everything else depends on.
3. **Core, 60 to 70 percent, in 2 to 4 segments.** One idea per segment, ordered
   so each needs only what came before. Separate segments with a `---` line.
   Each segment: host sets it up, expert explains, host probes, host or expert
   lands the point in a sentence.
4. **Limits and open questions, 10 to 15 percent.** What it does not solve, what
   it costs, what reviewers or critics said, what happens next.
5. **Close, 2 to 3 turns.** The host recaps the answer to the opening question
   in two or three sentences. One closing line. No sign-off ritual, no "thanks
   for listening".

## Writing for the ear

- **One idea per sentence.** Under 25 words mostly; never over 40.
- **Front-load.** "The node rejects it, because the fee is too low" beats "Since
  the fee is too low, which the node checks first, it…".
- **Repeat nouns.** Pronouns three sentences from their referent lose people.
  Saying "the mempool" again is fine in audio.
- **Lists of at most three,** announced: "There are three limits. First…".
- **Numbers:** round, and give at most two per turn. "About forty percent
  faster", not "39.7". Compare to something: "roughly the size of a tweet".
- **Signpost.** "Two more pieces and then we're done." "Back to the question
  from the start." Listeners lose their place and need the handrail.
- **Recap after anything hard.** One sentence from the host.
- **Describe, never recite,** code, formulas, tables and figures. Say what the
  function takes and returns, what the curve looks like, which row matters.
- **Vary turn length.** Mostly 15 to 60 words. An expert turn over 90 words needs
  an interruption: a question, a "so that means…", a reaction. Short reactions
  ("Right.", "Which is the expensive part.") make it sound like a conversation,
  but use them where a person would, not as a metronome.
- **No stage directions,** emphasis marks or sound effects: no `[laughs]`, no
  `*really*`. The voices read every character.
- **Punctuation is prosody.** Commas and full stops are the pauses. A question
  mark makes the voice rise. Avoid semicolons, parentheses and long dashes.

## Depth

Assume a technically literate listener unless told otherwise: do not explain
what a hash, a pull request or a neural network is. Do explain what is specific
to this work, and every term of art from the source's own subfield the first
time it appears. If the user's phrasing suggests a different level and you
cannot tell, ask them one question before writing.

Pick depth over coverage. A 15 minute episode carries three or four ideas well.
Leave the rest out and name it in the show notes.

## Length

The voices speak about 180 words per minute, and pauses take some of that, so budget
**175 script words per finished minute**:

| Target | Script words | Core segments |
|---|---|---|
| 5 min | 875 | 2 |
| 10 min | 1,750 | 3 |
| 15 min | 2,625 | 3 to 4 |
| 30 min | 5,250 | 5 to 6 |

Budget words per segment in the episode plan before writing. The length is a
rough target: within about 15 percent is fine, and running slightly long is
better than cutting an explanation short.

## Checklist before rendering

- Does the first minute tell the listener what question gets answered?
- Could someone who missed any single turn still follow the next one?
- Is every claim traceable to your research notes?
- Is every term defined before it is used?
- Does the host have a reason for each question, or are they just prompts?
- Read ten random turns aloud. Anything you stumble on, rewrite.
