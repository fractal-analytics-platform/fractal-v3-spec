from pathlib import Path

from _application_db import DatabaseStore
from _models import Dataset, Job, Step, Workflow
from engine import run
from runner import Runner

# Configure application at startup
db_store = DatabaseStore(config={"host": "localhost", "port": 5432})

# Create objects (via API/UI/...)
dataset = Dataset(id=1)
workflow = Workflow(steps=[Step(ind=0), Step(ind=1)])


def stop_based_on_file():
    return Path("/tmp/my-job/stop-everything").exists()


# Define one runner per `run` call
runner = Runner(config={"host": "cluster.university.ch", "username": "pippo"})

# A scan request: one job looks at the data outside the dataset, and the apply
# creates one record for each node that the job saw. A scan is not part of a run.
print()
scan_job = Job(run_id=0, id=0, hash="scan")
runner.submit_job(scan_job)
runner.wait_for_ended_jobs([scan_job.id], write_hook=db_store.write_update)
db_store.write_result(dataset.id, runner.run_system_task("apply", [scan_job]))

# The server goes down after the first apply, while one job still runs on SLURM.
# In this example, the stopping condition is true at its second check.
checks = iter([False, True])

# Trigger execution: the server creates the run record, and starts the loop.
first_run = db_store.start_run(dataset.id)
run(
    run_id=first_run,
    dataset=dataset,
    workflow=workflow,
    store=db_store,
    runner=runner,
    stopping_condition_hook=lambda: next(checks),
    # Other stopping-condition examples:
    # stopping_condition_hook=stop_based_on_file,
    # stopping_condition_hook=db_store.check_stopping_condition_in_database,
)

# The server starts again. The database and the cluster are as they were, and the
# runner object is new. No loop holds the active run, and the engine does not
# continue a run.
print()
print("[application] The server went down and starts again.")
runner = Runner(config={"host": "cluster.university.ch", "username": "pippo"})

# 1. The server asks the runner for each job of the active run that has not ended.
#    When each job has ended, the server ends the run as stopped.
active_run = db_store.get_active_run(dataset.id)
while True:
    job_records = db_store.get_job_records(active_run)
    running = [record for record in job_records if record.state in ("submitted", "running")]
    if not running:
        break
    job_ids = [record.job_id for record in running]
    runner.wait_for_ended_jobs(job_ids, write_hook=db_store.write_update)
db_store.end_run(active_run, "stopped")

# 2. The next run. The user sends a new run request. Before its first plan, the loop
#    applies the job result that the stopped run left.
second_run = db_store.start_run(dataset.id)
run(run_id=second_run, dataset=dataset, workflow=workflow, store=db_store, runner=runner)
