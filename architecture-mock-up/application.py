from _application_db import DatabaseStore
from _models import Dataset, Job, Step, Workflow
from engine import run
from runner import Runner

# Configure application at startup
db_store = DatabaseStore(config={"host": "localhost", "port": 5432})

# Create objects (via API/UI/...)
dataset = Dataset(id=1)
workflow = Workflow(steps=[Step(ind=0), Step(ind=1)])


# Define the runner of the place of the dataset
runner = Runner(config={"host": "cluster.university.ch", "username": "pippo"})

# A scan request: one job looks at the data outside the dataset, and the apply
# creates one record for each node that the job saw. A scan is not part of a run.
print()
scan_job = Job(run_id=0, id=0, hash="scan")
runner.start_jobs([scan_job])
db_store.write_updates(runner.state_of_jobs([scan_job.id]))
scan_result = runner.run_system_task("apply", dataset.id, [scan_job])
db_store.end_apply(dataset.id, scan_result, [scan_job.id])

# The server goes down after the second apply, while one job still runs on SLURM.
# In this example, the stopping condition stands for it, and is true at its seventh
# check. The loop stops and cancels no job.
checks = iter([False] * 6 + [True])

# Trigger execution: the server creates the run record, and starts the loop.
first_run = db_store.start_run(dataset.id)
run(
    run_id=first_run,
    dataset=dataset,
    workflow=workflow,
    store=db_store,
    runner=runner,
    stopping_condition_hook=lambda: next(checks),
)

# The server starts again. The database and the cluster are as they were, and the
# runner object is new. No loop holds the active run, and the engine does not
# continue a run.
print()
print("[application] The server went down and starts again.")
runner = Runner(config={"host": "cluster.university.ch", "username": "pippo"})

# 1. The server requests from the runner the state of each job of the active run that
#    has not ended, and writes each update. When each job has ended, the server ends
#    the run as stopped.
active_run = db_store.get_active_run(dataset.id)
while True:
    job_records = db_store.get_job_records(active_run)
    running = [record for record in job_records if record.state in ("submitted", "running")]
    if not running:
        break
    job_ids = [record.job_id for record in running]
    db_store.write_updates(runner.state_of_jobs(job_ids))
db_store.end_run(active_run, "stopped")

# 2. The next run. The user sends a new run request. As its first action, the loop
#    applies the job result that the stopped run left.
second_run = db_store.start_run(dataset.id)
run(run_id=second_run, dataset=dataset, workflow=workflow, store=db_store, runner=runner)
