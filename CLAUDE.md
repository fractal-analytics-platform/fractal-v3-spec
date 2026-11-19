# Working rules

## The repository

- This repository is a blueprint. The specification is the documents in `docs/`, the
  models in `src/fractal_spec/` and the schemas. The implementation is in other
  repositories.
- Keep the repository small. A newcomer must understand it in one sitting. Do not add a
  process document, a linter configuration or a file that only tracks status.
- The pydantic models are the source of every shape. After a model changes, run
  `uv run python -m fractal_spec.generate`. Never edit `schemas/` by hand.
- Write every text with the `spec-style` skill. Use only the technical words of
  `docs/glossary.md`.
- Bring in a chapter, a decision or a story with the `admit` skill, one item at a time.
  Never copy in bulk from an earlier repository.
- `docs/overview.md` names every part and every document. Update it when a part or a
  document changes.
- The mock does not shape the specification. Do not write a helper, a class or a folder
  of the mock into a document as if it were a part of Fractal. A short Python snippet is
  welcome in a document when it shows a shape or a signature more clearly than JSON.

## The size of the text

The user must be able to read every change. Keep the text small.

- A chapter has at most about 1,500 words. The overview has at most about 1,800 words.
- A chapter has at most six Open items. An Open item blocks a next step, or the user
  raised it. Do not write an Open item for a detail of 1.x: the 1.x shapes are
  provisional.
- The Rejected section holds only an alternative that the user and Claude discussed. It
  is a flat list, and a chapter can have none.
- A change adds text only for what the user decided. A short answer of the user does not
  become a new section.
- Show the user the diff or the changed text of a change, not only a summary.

## The mock

`mock/` is a mock. It shows that the shapes fit together. It is not the implementation,
and it must not grow into one.

- Add code to the mock only when a statement of a document cannot be trusted without a
  run. Otherwise write an example document and check it against its model.
- Do few things. One clear path for each chapter and each OME-Zarr version is enough.
  Do not handle every error and do not cover every case.
- Stay close to the letter of the documents. Use the words and the order of the document
  that the code shows, so that a reader can put the two side by side.
- Use little abstraction. Write one file for each OME-Zarr version, `_05` and `_1x`, and
  no file that serves two versions with a branch. Write one body that a reader follows
  from top to bottom, with numbered steps, and write each document inline. Do not write
  a helper module or a small function that the reader must jump to. Repeat the lines.
  Split a body only when one body cannot be read any more.
- A task is a function with its node arguments and its parameters in the signature, and
  it runs through the CLI wrapper, `mock/tasks/cli.py`. Do not write a task that reads
  the task input itself.
- Write code that explains itself. The code does not need to be elegant.
- `mock/framework/` and `mock/tasks/` do not import each other. `src/fractal_spec/`
  imports nothing from `mock/`.

## Before you finish

- Run `uv run pytest` and `uv run ruff check`.
- Commit only when the user approves.
