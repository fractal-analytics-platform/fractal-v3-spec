This folder shows the components of Fractal and the calls between them, in a few lines
of Python. It is for a discussion of the architecture, and it is not the specification.
Each model is a small example, and the pages in `docs/` hold the real shapes.

Run it with `uv run python architecture-mock-up/application.py`.

| file | component | what it shows |
| --- | --- | --- |
| `application.py` | the server, or a local application | It holds the database and the runner, sends a scan request and starts a run. |
| `engine.py` | the engine | `make_plan` is a pure function of the records. `run` is the loop. |
| `runner.py` | the runner | It starts each job and each system task where the dataset is. |
| `_application_db.py` | the database of the application | The engine reads it and writes it only through `DatabaseInterface`. |

A run is a sequence of rounds, and a round has five actions. See `docs/run.md`.

1. **Plan.** The engine makes the plan from the records as they are now.
2. **Delete.** A system task removes the nodes that the workflow no longer requires.
3. **Clear.** A system task removes the data of the temporary nodes that no later job
   needs.
4. **Jobs.** The runner starts each job of the plan.
5. **Apply.** A system task adds the new nodes to the dataset, and the application
   stores their records.

The next plan reads the new records. The run ends when a plan is empty. In this example
a round waits for all its jobs. The specification also permits a new plan after an
apply, while other jobs still run.

Some remarks:
1. We are assuming that the runners must not depend on an ORM and they must not have native access to the database. In some cases it may be useful to push db-access into the runner logic, e.g. for updating db records from within some runner function as soon as possible - rather than waiting for when execution goes back to the caller. In these cases, we recommend using hook functions, e.g. `runner.do_something(..., write_update_hook=store.write_update)` (where `store` is a standalone object with methods that can access the database).
2. There may be other places where hooks are useful, e.g. to make a change to how a `run` function is running. In this case the example could be `engine.run(..., evaluate_stopping_condition=lambda: Path("/some/stopping/file").exists())`, or an equivalent database query (e.g. for `resource.is_submission_active`).
3. Overall, hooks are workarounds to avoid e.g. bringing the full database-access complexity into all runners. They must remain few and sparse. If every function call has a bunch of hooks, this means we need to review the interfaces.
4. Provided that we build atomic operations in a solid way, the interface between `run` and `make_plan` can evolve in the future (in a non-breaking way) and move towards more flexible explorations of all the equivalent ways to consume an execution graph (breadth-first, depth-first, FIFO, LIFO, ..).
