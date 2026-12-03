# Overview

Fractal is a framework to process bioimaging data at scale in the OME-Zarr format. A user
chains tasks into a workflow, and Fractal runs the workflow on a dataset, on a local
machine or on a cluster.

This specification describes Fractal v3 for the developers who implement it. In v3 a
dataset has one OME-Zarr version, 0.5 or 1.x. A task writes new nodes and returns what
it created. The framework lists the new nodes in the dataset.

Read this page first, and then the [glossary](glossary.md). This page shows one run, and
names each component, each concept, each document and each page.

## The dataset

A dataset is a folder on disk that holds OME-Zarr data. A dataset is a tree of nodes. A
node is one element of the dataset that has a type and a name, for example a plate, a
well, an image, a label or a table. A node lists the nodes that it holds: the plate
lists its wells, and a well lists its images.

Each node that a job created states its hash and its provenance on disk. The
provenance holds the task, the values of the parameters and the hash of each node that
the job took. A node of a scan states the scan in the place of these nodes. The server
stores one node record for each node in its database. The engine reads the node
records, and opens no file of the dataset.

## One run, from start to end

The pages use one running dataset, `screen`. It has one plate with 96 wells, and each
well has 4 images. The user writes a workflow with one scan and four steps. The scan
`convert_init` looks at the raw data. Its probe returns the plate, the 96 wells and 384
units, one for each image to convert.

| step | jobs | what the jobs create |
| --- | --- | --- |
| `convert` | 384 | one image for each unit of the scan |
| `segment` | 384 | one label for each image |
| `measure` | 384 | one table for each image and its label |
| `well_table` | 96 | one table for each well, from the tables of `measure` of its images |

A step names one task, its selections and its parameters. A selection says which nodes
the task takes: `segment` takes each image that `convert` created. A step has one job
for each node of its primary selection.

### The first run

Five components take part: the server, the engine, the runner, the harness and the
system tasks. See "The components".

The user sends a scan request to the server, and the scan probes. Then the user sends
a run request. The server creates a run record with the
state `active` and starts the loop of the engine. The run is a sequence of rounds, and
a round has five actions. See [run](run.md).

1. **Plan.** The engine reads the workflow, the task definitions and the records. The
   engine returns the plan: the nodes to delete and the jobs that are ready, for every
   step. Each job has a hash. The engine creates a job when no applied job has this
   hash.
2. **Delete.** The delete removes the nodes of the plan from the disk. The server
   removes their node records.
3. **Clear.** The clear removes the data of the nodes of a temporary step that no
   later job needs. See "A temporary step".
4. **Jobs.** The runner starts one process of the harness for each job, where the
   dataset is. The harness runs the task. The task writes each new node in the folder
   of the node and returns one changeset for each new node. The harness writes the
   provenance on each new node, and writes one job result.
5. **Apply.** The apply reads the job results. For each new node, the apply lists the
   node in the node that holds it and creates its node record. The server adds the new
   node records.

The next plan reads the new records. So after the apply of a job of `convert`, the
next plan holds the job of `segment` for the new image. The engine does not wait for
the other jobs of `convert`.

A run ends in one of three states: complete, incomplete or stopped. While a run record
is `active`, the server refuses a second run for the dataset.

### A later run

A run creates only what is absent. When the user starts the same workflow again, each
job is an applied job, and the engine creates no job.

- **A job fails.** `segment` fails on 2 images of one well. The run continues with the
  other jobs. The 2 jobs of `measure` for these images wait, and so does the job of
  `well_table` for the well. The run ends as incomplete. The next run creates the 2
  jobs of `segment` again, and then the jobs that waited.
- **The user changes a parameter.** A node is current when the workflow requires the
  job of the node. The user changes a parameter of `segment`. The hash of a job holds
  the values of the parameters, so the 384 labels are no longer current. The run
  deletes the labels, and each node that a job created from a
  deleted node: the 384 tables of `measure` and the 96 tables of `well_table`. Then the
  run creates them again.

Before a run, the engine can return the preview: the state of each step, and the nodes
that a run deletes or can delete. The preview changes nothing.

### A temporary step

A user can mark a step as temporary, when its nodes are only for later steps. For
example, the tables of `measure` are only for `well_table`. When `well_table` is
closed, the clear removes the data of these 384 tables and leaves their node records.
Each of these nodes is a node with no data, and only the ledger holds it on disk.

A node exists and is current by its record. So a node with no data is current, and the
engine creates no job for it. A job that takes a node with no data needs the data. Then
the engine first creates the job of that node again, as a job like any other. See
[clear](clear.md).

### Outside a run

Three requests change a dataset outside a run: a scan request, a delete that a user
starts, and a sync. The sync reads the dataset on disk and returns the node records
again. Only one of the three, or one run, works on a dataset at one time. See
[server](server.md).

## The components

A component is a modular part of the Fractal framework. The Fractal developers write it.
Each component is independent of the others, and it exchanges only JSON documents with
them. A component can have more than one implementation, for example a runner for the
local machine and a runner for Slurm.

| component | what it does | where it runs | page |
| --- | --- | --- | --- |
| **Server** | The service. Stores the database, receives the requests and holds no logic of a run. | the server | [server](server.md) |
| **Engine** | The logic of a run. The plan names the deletes and the jobs from the workflow, the task definitions and the records. The loop orders the run. | in the server, or in another place | [task](task.md), [run](run.md) |
| **Runner** | Starts each process where the dataset is, for a job or a system task, and reports the state of each job. One runner for each place. | in the server, or in another place | [runner](runner.md) |
| **Predictor** | Says what a job creates, before the job runs: the names, the paths and the hashes. | in the engine, in the server, or in a user interface | [output](output.md) |
| **Harness** | Runs the task of one job as a command-line program, then writes what the framework states on each new node. | one process for each job, where the dataset is | [task](task.md), [changeset](changeset.md) |
| **System task** | A job of the framework that runs where the dataset is. | one process, where the dataset is | [apply](apply.md), [delete](delete.md), [clear](clear.md), [sync](sync.md) |

The specification describes the server as the part that stores the database and
receives the requests. A local application can take this part, with its own database.
The chapters say "the server" for both.

### The system tasks

The specification describes four system tasks. Each one receives one JSON document and
returns one. The pages name the first one the
apply, for short.

| system task | what it does | when it runs |
| --- | --- | --- |
| **Apply changesets** | Lists each new node in the node that holds it, writes its ledger lines and creates its node record. See [apply](apply.md). | after the jobs that it applies, one apply at a time for a dataset |
| **Delete** | Removes each node of a list from the node that holds it, and removes its folder. See [delete](delete.md). | when no job and no apply runs on the dataset |
| **Clear** | Removes the data of each node of a list, and leaves its node record. See [clear](clear.md). | when no job and no apply runs on the dataset |
| **Sync** | Reads the dataset on disk and returns the node records, the applied jobs and the scans again. See [sync](sync.md). | when no run is active for the dataset |

## The external components

A task developer writes an external component, and not the Fractal developers. The
framework runs it as it is. See the contract of a task in [task](task.md).

| external component | what it does | page |
| --- | --- | --- |
| **Task** | A command-line program, in any language. Writes new nodes and returns one changeset for each. | [task](task.md), [changeset](changeset.md) |
| **Scan task** | A task that takes no node. Looks at the outside of the dataset and returns one changeset for each node that it sees. | [scan](scan.md) |
| **Task package** | A package of tasks and scan tasks, with a manifest that declares them. | [task package](task-package.md) |

## The concepts

A concept is an object that the components handle. Each concept has a schema. A concept
is an abstraction, and it is also an interface between components.

| concept | what it is | page |
| --- | --- | --- |
| **Dataset** | The nodes on disk, as valid OME-Zarr, plus additional side car files (auxiliary nodes, logs and others). The user owns it. | [node](node.md) |
| **Database** | The records that the server stores: one for the dataset, one for each node, and the records of a run. | [node](node.md), [run records](run-records.md) |
| **Task definition** | What a task package declares about one task, for one OME-Zarr version. | [task](task.md) |
| **Scan** | One use of a scan task in a workflow. It probes only when a user sends a scan request, and it has a list of nodes. | [scan](scan.md) |
| **Converter** | A scan and a step that create nodes from data outside the dataset. | [converter](converter.md) |
| **Job** | One run of a task on the nodes that the job names. | [task](task.md) |
| **Changeset** | What a task returns for one new node. | [changeset](changeset.md) |
| **Provenance** | Where a node comes from. The harness writes it on each new node. | [changeset](changeset.md) |
| **Node with no data** | A node of a temporary step with a node record and no data. When a later job takes it, the job of the node runs again. | [clear](clear.md) |
| **Workflow** | An ordered list of steps, with its scans. A user writes it. | [workflow](workflow.md) |
| **Step** | One task, its selections and its parameters. | [workflow](workflow.md) |
| **Selection** | How a step finds the node of one node argument, from the node records. | [selection](selection.md) |
| **Plan** | The nodes to delete and the jobs to run, for one round and every step, from the records as they are now. | [run](run.md) |
| **Run** | One execution of the workflow on a dataset. It creates only what is absent. | [run](run.md) |

## The documents of a run

Twenty-seven documents move between the components and the task. Each one is JSON and has a
model.

| document | from | to | model |
| --- | --- | --- | --- |
| manifest | task package | server | `Manifest` |
| task definition | server | engine | `TaskDefinition` |
| workflow | a user | server | `Workflow` |
| run request | a user | server | `RunRequest` |
| scan request | a user | server | `ScanRequest` |
| scan result | server | a user | `ScanResult` |
| selection counts | engine | server | `SelectionCounts` |
| records | server | engine | `DatasetRecord`, `NodeRecord` |
| records of a run | engine | server | `RunRecord`, `JobRecord`, `ProbeRecord`, `StoredDelete` |
| plan | engine | server | `Plan` |
| preview | engine | server | `Preview` |
| job | engine | harness | `Job` |
| job of a probe | server | harness | `ProbeJob` |
| task input | harness | task | `TaskInput` |
| scan input | harness | scan task | `ScanInput` |
| task output | task | harness | `TaskOutput0x`, `TaskOutput1x` |
| job result | harness | apply | `JobResult0x`, `JobResult1x` |
| job update | runner | engine | `JobUpdate` |
| apply input | engine | apply | `ApplyInput` |
| apply result | apply | server | `ApplyResult` |
| delete input | engine | delete | `DeleteInput` |
| delete result | delete | server | `DeleteResult` |
| clear input | engine | clear | `ClearInput` |
| clear result | clear | server | `ClearResult` |
| ledger line | apply, delete, clear, sync | the same four | `LedgerLine` |
| sync input | server | sync | `SyncInput` |
| sync result | sync | server | `SyncResult` |

## The principles

A principle is what the design stays true to. Each principle has its reason below. The
principles 1, 2 and 4 are quoted word for word from the Fractal developers.

1. **One-to-one relationship between workflow and dataset.** A dataset has one
   workflow, and a workflow is for one dataset. So a request names a dataset, and the server finds the
   workflow from the dataset.
2. **Adopting "provenance" from the beginning helps us to avoid some antipatterns in how
   things can/cannot run.** Each node states what created it. So the engine decides
   what to run and what to delete from the node records and the applied jobs of the
   ledger, and from no record of a run.
3. **At the end of a run, no node has a provenance that the workflow does not require.**
   The workflow requires a node
   of a scan while it holds the scan. See [run](run.md) and [scan](scan.md).
4. **Interfaces between Fractal components (application, runner, task harness, task
   execution) are never in Python, and always based on data (typically JSON documents
   with a corresponding JSON Schema).** This does not make any assumption about the
   transport channel (files, SSH, HTTP, ..). So a component can have more than one
   implementation.
5. **The disk is authoritative for the nodes.** The node records can be built again from
   the disk, and the disk is never built from the records. The data must be valid
   OME-Zarr without Fractal.
6. **The server and the engine open no file of the dataset.** Only a process where the
   dataset is opens a file: the task, the harness or a system task. The server and the
   engine can be at another place.
7. **A task only creates nodes.** A task does not change a node and does not delete a
   node. Only the framework deletes a node: in a run, or when a user starts a delete.
   This is a contract for the task developer. See [task](task.md). A scan task also
   returns a node that exists, and leaves its folder as it is. See [scan](scan.md).
8. **A node enters the database only through a job.** Data without provenance can be on
   disk, and the framework does not know it.
9. **Of the identifiers on disk, the framework compares only the hash and the id of a
   scan.** The hash is the identity of a node. The hash of a node of a job comes from
   its provenance: the task with its package and its version, the values of the
   parameters and the hash of each node that the job took. The id of a step is in no
   hash and in no provenance. So a user can change the id of a step, and no node
   changes. The provenance of a probe holds the id of its scan, and the framework
   compares it. A node also holds the id of the run and the id of the job that created
   the node. The two ids state which run and which job created the node, and the
   framework compares them with nothing. A record has no identifier on disk. With the
   same workflow and the same task packages, a second server can then work on the
   dataset. The two servers must not work on the dataset at the same time.
10. **A node is a record and its data.** The record states what the node is and what
    created it. The data is the folder of the node on disk. A node exists and is current
    by its record. A job needs the data only of the nodes that it takes. So the
    framework can remove the data of a node and leave the record, see [clear](clear.md).

## The design goals outside the specification

The Fractal developers want two more parts. The specification defines no shape and no
rule for them.

- **The block.** A block is several steps that a workflow uses as one step, for example
  the three tasks that segment one image in parts. The engine expands a block to normal
  jobs, and no hash holds the block. So the same steps, written as plain steps, create
  the same nodes. A user writes such a chain as plain steps of the workflow.
- **A clear for each primary node.** The plan clears a node of a temporary step when
  each step that can take the node is closed, see [clear](clear.md). So the data of a
  temporary node stays on disk until these steps are closed for every node. A clear
  that follows the jobs of one primary node removes the data earlier.

## The pages

| group | page | content |
| --- | --- | --- |
| reference | [glossary](glossary.md) | The technical words. A word has one meaning. |
| | [stories](stories.md) | The stories of the Fractal developers that the specification serves. |
| the dataset on disk | [node](node.md) | The internal model, the records and the dataset documents. |
| | [changeset](changeset.md) | What a task returns, the provenance and the job result. |
| | [apply](apply.md) | How a new node becomes part of the dataset. |
| | [delete](delete.md) | How the delete removes a node, and what stays of a foreign node. |
| | [clear](clear.md) | The temporary step, the node with no data and the clear. |
| | [ledger](ledger.md) | The ledger, the ledger line and the states of a ledger entry. |
| | [sync](sync.md) | How the node records are built again from the disk. |
| the task | [task](task.md) | What a task declares, the job, and what a task receives. |
| | [output](output.md) | The outputs of a task, the template and the predictor. |
| | [scan](scan.md) | The scan task, the scan, the probe, the list of a scan and the scan request. |
| | [converter](converter.md) | The converter, the unit and the import. |
| | [task package](task-package.md) | The manifest, the environment and the task library. |
| the workflow and the run | [workflow](workflow.md) | The workflow and its steps. |
| | [selection](selection.md) | How a step finds its nodes. |
| | [run](run.md) | The plan, the round, the closed step, the current node, the preview and the end of a run. |
| | [run records](run-records.md) | What the server stores for a run and for a probe, and a run that stops. |
| the services | [runner](runner.md) | How a job starts, the job update, the cancel, and a job whose process no longer exists. |
| | [server](server.md) | What the server stores, the requests and the run request. |

Read this page and the glossary before a chapter. A chapter names a concept of another
chapter with a link. The pages output, scan, converter and task package are a part of the task
chapter, and the page run records is a part of the run chapter.

A chapter cites a story by its id, for example (W1). The stories say why a chapter
exists.

The specification has three parts: the pages, the models and the schemas. The models
are the source of every shape. The mock in `mock/` only shows that the shapes fit
together. Nothing in the mock binds an implementation, and a rule of a page holds also
when the mock does not show it. Each chapter names its examples: an
example document that a test checks against its model, or a script of the mock that
shows the chapter at work.
