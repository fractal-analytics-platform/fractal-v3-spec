from common import Dataset, Step, Workflow
from db import DatabaseStore
from engine import run
from runner import Runner

# Configure application at startup
db_store = DatabaseStore(config={"host": "localhost", "port": 5432})
runner = Runner(config={"host": "cluster.university.ch"})

# Create objects (via API/UI/...)
dataset = Dataset(id=1)
workflow = Workflow(steps=[Step(ind=0), Step(ind=1)])

# Trigger execution
run(
    dataset=dataset,
    workflow=workflow,
    store=db_store,
    runner=runner,
)
