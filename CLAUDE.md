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
- `docs/README.md` names every part and every document. Update it when a part or a
  document changes.
- The mock does not shape the specification. Do not write a helper, a class or a folder
  of the mock into a document as if it were a part of Fractal. A short Python snippet is
  welcome in a document when it shows a shape or a signature more clearly than JSON.

## The size of the text

The user must be able to read every change. Write dry and short text.

- A chapter has about 1,500 words and the overview has about 1,800 words. The two
  numbers are a guide and not a limit. Do not drop a rule to stay under a number, and do
  not make a sentence ambiguous.
- A chapter has no Rejected section and no Open section. Do not write a list of rejected
  alternatives or a list of open questions in a document.
- The overview has one section for the design goals outside the specification. An entry
  names a part that the developers want, in at most four sentences. It holds no shape
  and no open question. Add an entry only when the user decides it.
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
