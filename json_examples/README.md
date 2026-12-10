# JSON examples

Each folder holds one small example, as JSON files. The `README.md` of a folder states
what each file is. The examples do not bind: the documents in `docs/` and the models do.

A test checks each file against its model.

```
uv run pytest tests/test_json_examples.py
```

| folder | what the example shows |
| --- | --- |
| [`planning_base`](planning_base/README.md) | the first plan of a run: what the engine reads, and the plan that it returns |
| [`planning_update`](planning_update/README.md) | the plan after a new parameter: the nodes that the plan deletes, and the jobs that create them again |
| [`scan_units`](scan_units/README.md) | the task output of a scan task: a plate, a well and two units |
| [`ledger_timeline`](ledger_timeline/README.md) | the job records and the ledger at three moments of a run, with a failed job |
