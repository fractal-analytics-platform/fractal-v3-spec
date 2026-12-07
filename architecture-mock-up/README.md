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
| `_protocols.py` | the runner and the database, as the loop uses them | One rendering for Python of the operations of `docs/runner.md` and of the reads and the writes of `docs/run-records.md`. The documents are the reference. |

The loop has five actions. In each pass, the loop reads the plan and the job records,
takes the first rule that holds, and does one action. See `docs/run.md`.

1. **Plan.** The engine makes the plan from the records as they are now.
2. **Delete.** A system task removes the nodes that the workflow no longer requires.
3. **Clear.** A system task removes the data of the temporary nodes that no later job
   needs.
4. **Jobs.** The runner starts each job of the plan that the run did not start before.
5. **Apply.** A system task adds the new nodes of the jobs that have ended to the
   dataset, and the application stores their records.

The rules are in this order: apply a job result that waits, ask for the state of the
jobs before a delete or a clear, delete, clear, start the new jobs, ask for the state of
the jobs, end the run. The plan of this example holds no delete and no clear, so three of the rules do not
run. After the apply of one job, the next
plan holds the job of the next step for the new node, and that job starts while other
jobs still run. Only the delete and the clear wait: both start when no job runs and no job
result waits, and until then the loop starts nothing from that plan. The run ends when no job runs, no
job result waits and the plan holds nothing to start.

The loop and the runner object hold no state of a run. The run record and the job
records are in the database, and the jobs are on the cluster. `application.py` shows a
server that goes down while one job still runs:

1. The first loop starts a job of the second step next to a job of the first step that
   still runs. Then the loop stops, and its run record stays active.
2. The server starts again and asks a new runner for the job that still runs. When the
   job has ended, the server ends the run as stopped.
3. The next run has a new id. As its first action, its loop applies the job result
   that the stopped run left.

Some remarks:
1. We are assuming that the runners must not depend on an ORM and they must not have native access to the database. In some cases it may be useful to push db-access into the runner logic, e.g. for updating db records from within some runner function as soon as possible - rather than waiting for when execution goes back to the caller. In these cases, we recommend using hook functions, e.g. `runner.do_something(..., write_update_hook=store.write_update)` (where `store` is a standalone object with methods that can access the database).
2. There may be other places where hooks are useful, e.g. to make a change to how a `run` function is running. In this case the example could be `engine.run(..., evaluate_stopping_condition=lambda: Path("/some/stopping/file").exists())`, or an equivalent database query (e.g. for `resource.is_submission_active`).
3. Overall, hooks are workarounds to avoid e.g. bringing the full database-access complexity into all runners. They must remain few and sparse. If every function call has a bunch of hooks, this means we need to review the interfaces.
4. Provided that we build atomic operations in a solid way, the interface between `run` and `make_plan` can evolve in the future (in a non-breaking way) and move towards more flexible explorations of all the equivalent ways to consume an execution graph (breadth-first, depth-first, FIFO, LIFO, ..).
