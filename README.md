# Fractal v3 specification

The specification of Fractal v3, a framework to process bioimaging data in the OME-Zarr
format. A dataset has one OME-Zarr version, 0.5 or 1.x.

> [!WARNING]
> This repository is an internal working version of the specification. The text can
> change at any time. No Fractal release in production implements this specification.

This repository is a blueprint. The specification is the documents, the pydantic models
and the JSON Schemas. The implementation is in other repositories. The folder `mock/`
holds a small mock, and nothing in it binds.

Start with [docs/README.md](docs/README.md). It names every component, every concept
and every document.

| folder | binds | content |
| --- | --- | --- |
| `docs/` | yes | the documents: the overview, the glossary, one for each chapter, the stories |
| `src/fractal_spec/models/` | yes | the shapes, one folder for each chapter |
| `schemas/` | yes | the JSON Schemas, generated from the models |
| `mock/` | no | a mock of the framework and of a task package, and the example scripts of the chapters |
| `json_examples/` | no | small examples as JSON files, one folder for each example |
| `tests/` | no | the checks of the schemas, the models and the mock |
| `.claude/skills/` | | `spec-style`, the language, and `admit`, how an item enters |

## Run

```
uv sync
uv run pytest                           # the checks
uv run python -m mock.examples.apply_05   # an example script: node, task, changeset, apply, delete or scan, _05 or _1x, and rounds
uv run python -m fractal_spec.generate  # write schemas/ after a model changes
```

## Chapters

The order of the work. A chapter is ticked when its models and its document exist.

- [x] `node`: the internal model and the dataset documents
- [x] `task`: what a task declares and what the framework runs, for the input of a task,
  with the scan, the converter and the task package
- [x] `changeset`: what a task returns, in 0.x and in 1.x, and the provenance
- [x] `apply`: the rules of each version, the lists, the node records
- [x] `workflow`: the workflow and its steps
- [x] `selection`: how a step selects its nodes, and the selection counts
- [x] `run`: the plan, the loop, the closed step, the current node, the preview
  and the end of a run, and the records of a run
- [x] `delete`: the removal of nodes, and what stays of a foreign node
- [x] `clear`: the temporary step, the node with no data and the clear
- [x] `ledger`: the ledger, the ledger line and the states of a ledger entry
- [x] `runner`: the four operations of the runner, the job update and the cancel
- [x] `server`: what the server stores, the requests and the run request
- [x] `sync`: the node records, built again from the disk
