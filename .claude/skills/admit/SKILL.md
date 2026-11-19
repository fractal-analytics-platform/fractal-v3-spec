---
name: admit
description: Bring one item into this specification - a new chapter, a design decision, or a story of the team - from the earlier repositories (fv3s, fractal-v3-prototyping, fractal-v3-multiversion-mocks) or from the user. Use when the user asks to admit, migrate or add a chapter, a decision or a story. One item per use.
---

# Admit one item

Nothing enters this repository in bulk. Each item enters alone, after the user agrees how
it reads under the new requirement.

The new requirement: a dataset has one OME-Zarr version, 0.5 or 1.x. A task creates nodes
and returns changesets. The framework applies the changesets. The disk is authoritative.

An item is a chapter, a decision or a story of the team. The chapter documents are
the specification. A story is the requirement of the team from outside, and
`docs/stories.md` only traces it. Not every chapter needs a story: a chapter can
exist because another chapter needs it.

## Where the items come from

- Decisions of the mocks: `../fractal-v3-multiversion-mocks/README.md`,
  `SCOPE_SHIFT_EDIT.md`, `STATIC_DAG_AND_EXPORT.md`.
- Decisions of the first prototype: `../fractal-v3-prototyping/design/spec/` and
  `notes/history/`.
- Stories of the team: `../fv3s/stories/workflow.md`, `task.md`, `ui.md`. Copy the text
  of the story word for word. Do not write a new story.

These repositories are sources to read, not text to copy. Do not cite their ids.

## Steps

1. Take one item. Read the item in its source.
2. Read the item again against the new requirement. Tell the user what you propose, what
   changes from the source, and which chapter the item touches. Say which principles
   of `docs/overview.md` the item touches. If the item collides with a principle, say so
   and ask the user: do we keep the principle, or do we change it? The user can change
   the proposal or reject the item.
3. Wait for the user to agree.
4. Write the item:
   - a decision goes in `docs/<chapter>.md`. Write the rule and its reason in the
     Mechanism section, where the rule applies. Write what was rejected in the Rejected
     section.
   - a story goes in `docs/stories.md`, with its id, its text, the chapters that serve
     it, and the departures from its words. Do not describe the mechanism there.
5. Add each new technical word to `docs/glossary.md`.
6. Change the models in `src/fractal_spec/models/<chapter>/` if the item needs it.
   Run `uv run python -m fractal_spec.generate`.
7. Show the item, for every OME-Zarr version. Use an example document that a test checks
   against its model. Extend the mock only when the item cannot be trusted without a
   run, and follow the rules for the mock in `CLAUDE.md`.
8. Run `uv run pytest` and `uv run ruff check`. Review the changed text with
   `/spec-style`.
9. Update `docs/overview.md` if a part, a document or the status of a principle changed.
   Update the checklists in `README.md`. Commit only when the user approves.

## A new chapter

A chapter is two things that bind, and one that does not:

- the models, in `src/fractal_spec/models/<chapter>/`, registered in `generate.py`,
- one document, `docs/<chapter>.md`, with the sections Purpose, Mechanism, Rejected,
  Open and Witness,
- a witness: example documents, or a small script in `mock/witnesses/`. The witness shows
  the chapter. It does not bind, and it does not need to show every rule.

The folder of the models has one module for each place where a shape exists. Create only
the modules that the chapter needs:

- `common.py`: every version and the server share the shape,
- `v0x.py`: the shape is on a 0.x disk only,
- `v1x.py`: the shape is on a 1.x disk only,
- `db.py`: the server keeps the shape and no disk holds it.

Do not write one shape with optional fields to cover two versions. Write one shape for
each version.

The Mechanism section states each rule with its reason. Do not order the rules by the
date of the decision. The Rejected section is a flat list of the alternatives that the
user and Claude discussed, one or two lines each. Follow the size rules of `CLAUDE.md`:
at most about 1,500 words for a chapter and six Open items.

The mock does not shape the document. Do not describe a helper, a class or a folder of
the mock as if it were a part of Fractal. A short Python snippet is welcome when it shows
a shape or a signature clearly.

The document starts with a table of these modules. The document does not repeat the
fields of a model. Use `docs/node.md` as the example.

Add the chapter to the tables of `docs/overview.md`.
