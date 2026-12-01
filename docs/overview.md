# Overview

Fractal is a framework to process bioimaging data at scale in the OME-Zarr format. A user
chains tasks into a workflow, and Fractal runs the workflow on a dataset, on a local
machine or on a cluster.

This specification describes Fractal v3. In v3 a dataset has one OME-Zarr version, 0.5 or
1.x, and a task returns what it made instead of changing the dataset itself.

This document names each component, each concept and each document. Read it first.

## The components

A component is a modular part of the Fractal framework. The team of Fractal writes it.
Each component is independent of the others, and it exchanges only JSON documents with
them. A component can have more than one implementation, for example a runner for the
local machine and a runner for Slurm.

| component | what it does | where it runs | document |
| --- | --- | --- | --- |
| **Server** | The service. Keeps the database, receives the requests and holds no logic of a run. | the server | [server](server.md) |
| **Engine** | The logic of a run. The plan gives the deletes and the jobs from the workflow, the task definitions and the records. The loop orders the run. | in the server, or in another place | [task](task.md), [run](run.md) |
| **Runner** | Starts each process where the dataset is, for a job or a system task, and reports the state of each job. One runner for each place. | in the server, or in another place | [runner](runner.md) |
| **Harness** | Runs the task of one job as a CLI, then writes what Fractal states on each new node. | one process for each job, where the dataset is | [task](task.md), [changeset](changeset.md) |
| **System task** | A job of Fractal itself that runs where the dataset is. | one process, where the dataset is | [apply](apply.md), [delete](delete.md), [bury](bury.md), [sync](sync.md), [node](node.md) |

The server and the engine open no file of the dataset. The specification describes the
server as the part that keeps the database and receives the requests. A local
application can take this part, with its own database. The chapters say "the server"
for both.

### The system tasks

The specification describes five system tasks. The documents name the first one the
apply, for short.

| system task | what it does | when it runs |
| --- | --- | --- |
| **Apply changesets** | Lists each new node in the node that holds it, and makes its node record. See [apply](apply.md). | after the jobs that it applies, one apply at a time for a dataset |
| **Delete** | Removes each node of a list from the node that holds it, and removes its folder. Removes nothing when it finds a kept mark. See [delete](delete.md). | when no job and no apply runs on the dataset |
| **Bury** | Removes the data of each node of a list, and keeps its node record in the graveyard. See [bury](bury.md). | at the end of a complete run |
| **Sync** | Reads the dataset on disk and gives the node records again. See [sync](sync.md). | when no run is active for the dataset |
| **Keep** | Writes or removes the kept mark of a node on disk. See [node](node.md). | when no run is active for the dataset |

## The external components

A task developer writes an external component, and not the team of Fractal. Fractal runs
it as it is. See the contract of a task in [task](task.md).

| external component | what it does | document |
| --- | --- | --- |
| **Task** | A command-line program (CLI), in any language. Writes new nodes and returns one changeset for each. | [task](task.md), [changeset](changeset.md) |
| **Task package** | A package of tasks, with a manifest that declares them. | [task package](task-package.md) |

## The concepts

A concept is an object that the components handle. Each concept has a schema. A concept
is an abstraction, and it is also an interface between components.

| concept | what it is | document |
| --- | --- | --- |
| **Dataset** | The nodes on disk, as valid OME-Zarr, plus additional side car files (auxiliary nodes, logs and others). The user owns it. | [node](node.md) |
| **Database** | The records that the server keeps: one for the dataset, one for each node, and the records of a run. | [node](node.md), [run records](run-records.md) |
| **Task definition** | What a task package declares about one task, for one OME-Zarr version. | [task](task.md) |
| **Converter** | A task that makes nodes from data outside the dataset. It can run again when the data grows. | [converter](converter.md) |
| **Job** | One run of a task on the nodes that the job names. | [task](task.md) |
| **Changeset** | What a task returns for one new node. | [changeset](changeset.md) |
| **Provenance** | Where a node comes from. The harness writes it on each new node. | [changeset](changeset.md) |
| **Kept node** | A node that a person marks. A run does not delete it, and freezes the jobs that it comes from. | [node](node.md), [run](run.md) |
| **Buried node** | A node of a temporary step with a node record and no data. A later job that takes it makes it again. | [bury](bury.md) |
| **Workflow** | An ordered list of steps. A user writes it. | [workflow](workflow.md) |
| **Step** | One task, its selections and its parameters. | [workflow](workflow.md) |
| **Selection** | How a step finds the node of one node argument, from the node records. | [selection](selection.md) |
| **Plan** | The nodes to delete and the jobs to run, for one step, from the records as they are now. | [run](run.md) |
| **Run** | One submission of the workflow for a dataset. It makes only what is absent. | [run](run.md) |

## The documents of a run

Eighteen documents move between the components and the task. Each one is JSON and has a
model.

| document | from | to | model |
| --- | --- | --- | --- |
| manifest | task package | server | `Manifest` |
| task definition | server | engine | `TaskDefinition` |
| run request | a person | server | `RunRequest` |
| selection counts | engine | server | `SelectionCounts` |
| records | server | engine, apply, delete | `DatasetRecord`, `NodeRecord` |
| records of a run | engine | server | `RunRecord`, `JobRecord`, `StoredDelete` |
| plan | engine | server | `Plan` |
| preview | engine | server | `Preview` |
| job | engine | harness | `Job` |
| task input | harness | task | `TaskInput` |
| task output | task | harness | `TaskOutput0x`, `TaskOutput1x` |
| job result | harness | apply | `JobResult0x`, `JobResult1x` |
| job update | runner | engine | `JobUpdate` |
| apply result | apply | server | `ApplyResult` |
| delete result | delete | server | `DeleteResult` |
| bury result | bury | server | `BuryResult` |
| graveyard | bury, apply, delete | sync | `Graveyard` |
| sync result | sync | server | `SyncResult` |

A run goes through the steps in the order of the workflow. For each step, five things
happen, see [run](run.md):

```
plan     engine          workflow, task definitions, records  ->  plan
delete   system task     the nodes of the plan                ->  delete result
refill   harness, task   each refill of the plan, then apply  ->  apply result
jobs     harness, task   each job of the plan                 ->  job results, on disk
apply    system task     the job results                      ->  apply result
```

The server removes node records after the delete, and adds node records after the apply.
The next plan reads the new records.

## The principles

A principle is what the design wants to stay true to. A principle can change. The
principles 1, 2 and 4 are quoted word for word.

1. **One-to-one relationship between workflow and dataset.**
2. **Adopting "provenance" from the beginning helps us to avoid some antipatterns in how
   things can/cannot run.**
3. **At the end of a run, no node has a provenance that the workflow does not ask for.**
   A kept node and the nodes of a frozen job are exempt. See [run](run.md).
4. **Interfaces between Fractal components (application, runner, task harness, task
   execution) are never in Python, and always based on data (typically JSON documents
   with a corresponding JSON Schema).** This does not make any assumption about the
   transport channel (files, SSH, HTTP, ..).
5. **The disk is authoritative for the nodes.** The node records can be built again from
   the disk, and the disk is never built from the records. The data must be valid
   OME-Zarr without Fractal.
6. **The server and the engine open no file of the dataset.** Only a process where the
   dataset is opens a file: the task, the harness or a system task.
7. **A task only creates nodes.** A task does not change a node and does not delete a
   node. Fractal can delete a node, and only in a run. This is a contract for the task
   developer. See [task](task.md).
8. **A node enters the database only through a job.** Data without provenance can be on
   disk, and Fractal does not know it.
9. **Of the identifiers on disk, Fractal compares only the four of a provenance.** A
   provenance holds four identifiers: the id of a step, the task with its package and
   its version, the name of a node argument, and a node reference. A node also holds the
   id of the run and the id of the job that made the node. The two ids state which run
   and which job made the node, and Fractal compares them with nothing. A record has no
   identifier on disk. So a second server that has the same workflow and the same task
   packages can work on the dataset, but not at the same time as the first.

## The documents

| document | content |
| --- | --- |
| [glossary](glossary.md) | The technical words. A word has one meaning. |
| [node](node.md) | The internal model, the records and the dataset documents. |
| [task](task.md) | What a task declares, the job, and what a task receives. |
| [converter](converter.md) | The converter, and the converter that runs again. |
| [task package](task-package.md) | The manifest, the environment and the task library. |
| [changeset](changeset.md) | What a task returns, the provenance and the job result. |
| [apply](apply.md) | How a new node becomes part of the dataset. |
| [delete](delete.md) | How Fractal removes a node, and the kept mark on disk. |
| [workflow](workflow.md) | The workflow and its steps. |
| [selection](selection.md) | How a step finds its nodes. |
| [run](run.md) | The plan, the valid node, the order of a run, the preview and its end. |
| [run records](run-records.md) | What the server keeps for a run, and a run that stops. |
| [bury](bury.md) | The temporary step, the buried node, the graveyard and the refill. |
| [runner](runner.md) | How a job starts, the job update, the cancel, and a job whose process is gone. |
| [server](server.md) | What the server keeps, the requests and the run request. |
| [sync](sync.md) | How the node records are built again from the disk. |
| [stories](stories.md) | The stories of the team that the specification serves. |

Read the glossary, then the chapters in this order: node, task, converter, task
package, changeset, apply, delete, workflow, selection, run, run records, bury,
runner, server, sync. Each one uses the ones before. The stories say why a chapter exists.

The specification is three things: the documents, the models and the schemas. The models
are the source of every shape. The mock in `mock/` only shows that the shapes fit
together. Nothing in the mock binds an implementation, and a rule of a document holds also
when the mock does not show it. Each chapter names its witness: a script of the mock that
shows the chapter at work, or an example that a test checks against its model.
