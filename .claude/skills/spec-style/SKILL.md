---
name: spec-style
description: The controlled language of this specification, after ASD-STE100. Follow it when you write or edit a file in docs/, a model docstring, README.md, CLAUDE.md or a skill. Invoke it with a file path, /spec-style <file>, to review that file and report what breaks the rules.
---

# The language of the specification

The implementation reads this repository as its reference. One word has one meaning and
one sentence has one topic. The rules follow ASD-STE100, Simplified Technical English.
The dictionary of ASD-STE100 is not used: `docs/glossary.md` is the technical vocabulary.

The text of a story in `docs/stories.md` belongs to the team. Do not rewrite it. The
lines under a story follow the rules.

## Words

1. Use the word of the glossary and no synonym. A node is a `node`, not an item or an
   object.
2. Add a new technical word to `docs/glossary.md` first, with one definition. Then use it.
3. Use the short general word: `use` not utilize, `before` not prior to, `but` not
   however, `if` not whether, `must` not has to, `for example` not e.g.
4. Do not use an idiom or a metaphor. A glossary word that is a metaphor is permitted.

## Sentences

5. Write `must` for a requirement and `can` for an ability. Write "does not" for a
   prohibition. Do not use `should`, `may`, `shall`, `might`, `would` or `could`.
6. A sentence has at most 25 words. A sentence that tells the reader what to do has at
   most 20.
7. A sentence has one topic. Do not join two clauses with a semicolon.
8. Write in the active voice and name who does the thing: "the apply lists the node",
   not "the node is listed".
9. Write a description in the present tense and an instruction in the imperative.
10. Do not use an -ing form as a verb: "the task writes", not "the task is writing".
11. Write the article: "the dataset", "a job".
12. A string of nouns has at most three words.
13. Repeat the noun. Use "it" or "this" only when the noun is in the same sentence.

## Paragraphs

14. A paragraph has at most six sentences. The first sentence states the topic.
15. More than three parallel items make a vertical list.
16. A model docstring has at most two sentences. It says what the thing is. The
    chapter document says how the thing works.

## Content

A document explains a part of Fractal to the person who implements the part. A document
is not a record of the decisions.

17. Write a negative sentence only for a prohibition. Test: an implementation can do the
    thing, and a test of that implementation can fail on the sentence. "The engine fills
    no default value of a parameter" passes. "Fractal needs no command to try a job
    again" fails: delete it, or write what the reader does.
18. When a positive sentence says the same as a prohibition, write the positive
    sentence: "The server accepts a new workflow while a run is active."
19. A sentence about what OME-Zarr lacks, or about what Fractal does not check, is a
    fact. Rule 17 does not apply to it.
20. Write `so` only when the sentence before is the full cause. Test: "B, because A" is
    true with no other sentence.
21. Give the reason in words next to the rule. A principle number does not replace the
    reason.
22. When a rule makes a run delete nodes or run jobs again, give the rule its own
    paragraph. The first sentence names what the user loses.
23. Do not write the state of this design: "today", "not yet", "the team did not
    confirm". The state of OME-Zarr is a fact.
24. Name the mock only in the Examples section. Use the names of the running dataset of
    the overview. Another name is permitted when an example script runs that task.

## Links

25. Link the first use of a glossary word in each section to its entry:
    `[plan](glossary.md#plan)`. Link the word only in the meaning of the glossary. Do not
    link in a heading, in code or in the text of a story.
26. Give each new entry of the glossary an anchor: `- <a id="plan"></a>**Plan**: ...`.
    The id is the word in lower case, with hyphens.

## Review a file

When the skill gets a file path, review that file and edit nothing.

1. Read `docs/glossary.md`, then the file. For a Python module, review the docstrings.
2. Report one finding per line: the line number, the quoted words, the rule number and
   the rewrite.
3. Report each technical word that the glossary does not define.
4. End with the number of findings.
