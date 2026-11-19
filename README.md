# Fractal v3 specification

The specification of Fractal v3, a framework to process bioimaging data in the OME-Zarr
format. A dataset has one OME-Zarr version, 0.5 or 1.x.

This repository is a blueprint. The specification is the documents, the pydantic models
and the JSON Schemas. The implementation is in other repositories. The folder `mock/`
holds a small mock, and nothing in it binds.

Start with [docs/overview.md](docs/overview.md). It names every component, every concept
and every document.

| folder | binds | content |
| --- | --- | --- |
| `docs/` | yes | the documents: the overview, the glossary, one for each chapter, the stories |
| `src/fractal_spec/models/` | yes | the shapes, one folder for each chapter |
| `schemas/` | yes | the JSON Schemas, generated from the models |
| `mock/` | no | a mock of the framework and of a task package, and one witness for each chapter |
| `tests/` | no | the checks of the schemas, the models and the mock |
| `.claude/skills/` | | `spec-style`, the language, and `admit`, how an item enters |

## Run

```
uv sync
uv run pytest                           # the checks
uv run python -m mock.witnesses.apply_05   # a witness: node, task, changeset or apply, _05 or _1x
uv run python -m fractal_spec.generate  # write schemas/ after a model changes
```

## Chapters

The order of the work. A chapter is ticked when its models and its document exist.

- [x] `node`: the internal model and the dataset documents
- [ ] `task`: what a task declares and what the framework runs, for the input of a task
- [ ] `changeset`: what a task returns, in 0.x and in 1.x, and the provenance
- [ ] `apply`: the rules of each version, the lists, the node records
- [ ] `workflow` and `selection`: steps, filters on the trait, the resolver
- [ ] commands and the index on disk
- [ ] `run`: request, record, reuse, invalidation, scope
- [ ] removal: tombstones, consumed inputs, prune
- [ ] the tools of the task author
- [ ] the runner
- [ ] OME-Zarr 0.4 and 0.6
- [ ] preview and the UI
