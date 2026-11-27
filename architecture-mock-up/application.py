from pathlib import Path

from _application_db import DatabaseStore
from _models import Dataset, Step, Workflow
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

# Trigger execution
run(
    dataset=dataset,
    workflow=workflow,
    store=db_store,
    runner=runner,
    stopping_condition_hook=stop_based_on_file,
    # Alternative stopping-condition example:
    # stopping_condition_hook=db_store.check_stopping_condition_in_database,
)
