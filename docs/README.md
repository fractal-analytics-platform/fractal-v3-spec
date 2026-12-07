# Overview

Fractal is a [framework](glossary.md#framework) to process bioimaging data at scale in the OME-Zarr format. A [user](glossary.md#user)
chains [tasks](glossary.md#task) into a [workflow](glossary.md#workflow), and Fractal runs the workflow on a [dataset](glossary.md#dataset), on a local
machine or on a cluster.

This specification describes Fractal v3 for the developers who implement it. In v3 a
dataset has one OME-Zarr version, 0.5 or [1.x](glossary.md#1x). A task writes new [nodes](glossary.md#node) and returns what
it created. The framework [lists](glossary.md#list) the new nodes in the dataset.

Read this page first, and then the [glossary](glossary.md). The page has two parts. "The core" holds
the words that each Fractal developer must know, and shows one [run](glossary.md#run). "The reference"
names each [component](glossary.md#component), each [concept](glossary.md#concept), each [document](glossary.md#document) and each page, for the developer
who implements a part.

## The core

### The core words

Each Fractal developer must know fifteen words. The [glossary](glossary.md) defines each one.

| word | what it is | page |
| --- | --- | --- |
| **Dataset** | The [nodes](glossary.md#node) on disk, as valid OME-Zarr, plus additional side car files ([auxiliary nodes](glossary.md#auxiliary-node), logs and others). The [user](glossary.md#user) owns it. | [node](node.md) |
| **Node** | One element of the [dataset](glossary.md#dataset) that has a type and a name, for example a plate, an image or a table. | [node](node.md) |
| **Ledger** | The file `fractal/ledger.jsonl` of a dataset. It holds a [ledger entry](glossary.md#ledger-entry) for each node that a [job](glossary.md#job) created, and a [job line](glossary.md#job-line) for each [applied job](glossary.md#applied-job). | [ledger](ledger.md) |
| **Hash** | The identity of a node. The [engine](glossary.md#engine) computes it from the [provenance](glossary.md#provenance) of the node, and not from the data. | [node](node.md) |
| **Provenance** | Where a node comes from. The [harness](glossary.md#harness) writes it on each new node. | [changeset](changeset.md) |
| **Task** | A command-line program that takes nodes and creates nodes. A task developer writes it. | [task](task.md) |
| **Changeset** | What a task returns for one new node. | [changeset](changeset.md) |
| **Job** | One run of a task on the nodes that the [job](glossary.md#job) names. | [task](task.md) |
| **Apply** | The [system task](glossary.md#system-task) that [lists](glossary.md#list) each new node in the node that holds it and creates its [node record](glossary.md#node-record). | [apply](apply.md) |
| **Scan** | One use of a [scan task](glossary.md#scan-task) in a [workflow](glossary.md#workflow). It probes only when a user sends a [scan request](glossary.md#scan-request), and it has a list of nodes. | [scan](scan.md) |
| **Converter** | A [scan](glossary.md#scan) and a [step](glossary.md#step) that create nodes from data outside the dataset. | [converter](converter.md) |
| **Workflow** | An ordered list of steps, with its scans. A user writes it. | [workflow](workflow.md) |
| **Step** | One task, its [selections](glossary.md#selection) and its [parameters](glossary.md#parameter). | [workflow](workflow.md) |
| **Plan** | The nodes to delete, the nodes to clear and the jobs to run, for every step, from the records as they are now. | [run](run.md) |
| **Run** | One execution of the workflow on a dataset. It creates only what is absent. | [run](run.md) |

### The dataset

A [dataset](glossary.md#dataset) is a folder on disk that holds OME-Zarr data. A dataset is a tree of [nodes](glossary.md#node). A
node is one element of the dataset that has a type and a name, for example a plate, a
well, an image, a label or a table. A node [lists](glossary.md#list) the nodes that it holds: the plate
lists its wells, and a well lists its images.

Each node that a [job](glossary.md#job) created states its [hash](glossary.md#hash) and its [provenance](glossary.md#provenance) on disk. The
provenance holds the [task](glossary.md#task), the values of the [parameters](glossary.md#parameter) and the hash of each node that
the job took. A node of a [scan](glossary.md#scan) states the scan in the place of these nodes. The [server](glossary.md#server)
stores one [node record](glossary.md#node-record) for each node in its [database](glossary.md#database). The [engine](glossary.md#engine) reads the node
records, and opens no file of the dataset.

The [ledger](glossary.md#ledger) is one file of the dataset. It holds each node that a job created and
each [applied job](glossary.md#applied-job).

### One run, from start to end

The pages use one running [dataset](glossary.md#dataset), `screen`. It has one plate with 96 wells, and each
well has 4 images. The [user](glossary.md#user) writes a [workflow](glossary.md#workflow) with one [scan](glossary.md#scan) and four [steps](glossary.md#step). The scan
`convert_init` looks at the raw data. Its [probe](glossary.md#probe) returns the plate, the 96 wells and 384
[units](glossary.md#unit), one for each image to convert.

| step | jobs | what the jobs create |
| --- | --- | --- |
| `convert` | 384 | one image for each unit of the scan |
| `segment` | 384 | one label for each image |
| `measure` | 384 | one table for each image and its label |
| `well_table` | 96 | one table for each well, from the tables of `measure` of its images |

A step names one [task](glossary.md#task), its [selections](glossary.md#selection) and its [parameters](glossary.md#parameter). A selection says which [nodes](glossary.md#node)
the task takes: `segment` takes each image that `convert` created. A step has one [job](glossary.md#job)
for each node of its primary selection.

#### The first run

Five [components](glossary.md#component) take part: the [server](glossary.md#server), the [engine](glossary.md#engine), the [runner](glossary.md#runner), the [harness](glossary.md#harness) and the
[system tasks](glossary.md#system-task). See "The components".

The [user](glossary.md#user) sends a [scan request](glossary.md#scan-request) to the server, and the [scan](glossary.md#scan) probes. Then the user sends
a [run request](glossary.md#run-request). The server creates a [run record](glossary.md#run-record) with the
state `active` and starts the [loop](glossary.md#loop) of the engine. The loop has five
actions in a [run](glossary.md#run). See [run](run.md).

1. **Plan.** The engine reads the [workflow](glossary.md#workflow), the [task definitions](glossary.md#task-definition) and the [records](glossary.md#record). The
   engine returns the [plan](glossary.md#plan): the [nodes](glossary.md#node) to delete and the [jobs](glossary.md#job) that are [ready](glossary.md#ready-job), for every
   [step](glossary.md#step). Each job has a [hash](glossary.md#hash). The engine creates a job when no [applied job](glossary.md#applied-job) has this
   hash.
2. **Delete.** The [delete](glossary.md#delete) removes the nodes of the plan from the disk. The server
   removes their [node records](glossary.md#node-record).
3. **Clear.** The [clear](glossary.md#clear) removes the data of the nodes of a [temporary step](glossary.md#temporary-step) that no
   later job needs. See "A temporary step".
4. **Jobs.** The runner starts one process of the harness for each job, where the
   [dataset](glossary.md#dataset) is. The harness runs the [task](glossary.md#task). The task writes each new node in the folder
   of the node and returns one [changeset](glossary.md#changeset) for each new node. The harness writes the
   [provenance](glossary.md#provenance) on each new node, and writes one [job result](glossary.md#job-result).
5. **Apply.** The [apply](glossary.md#apply) reads the job results. For each new node, the apply [lists](glossary.md#list) the
   node in the node that holds it and creates its node record. The server adds the new
   node records.

The next plan reads the new records. So after the apply of a job of `convert`, the
next plan holds the job of `segment` for the new image. The engine can start that job
while the other jobs of `convert` still run.

A run ends in one of three states: complete, incomplete or stopped. While a run record
is `active`, the server refuses a second run for the dataset.

#### A later run

A [run](glossary.md#run) creates only what is absent. When the [user](glossary.md#user) starts the same [workflow](glossary.md#workflow) again, each
[job](glossary.md#job) is an [applied job](glossary.md#applied-job), and the [engine](glossary.md#engine) creates no job.

- **A job fails.** `segment` fails on 2 images of one well. The run continues with the
  other jobs. The 2 jobs of `measure` for these images wait, and so does the job of
  `well_table` for the well. The run ends as incomplete. The next run creates the 2
  jobs of `segment` again, and then the jobs that waited.
- **The user changes a parameter.** A [node](glossary.md#node) is [current](glossary.md#current-node) when the workflow requires the
  job of the node. The user changes a [parameter](glossary.md#parameter) of `segment`. The [hash](glossary.md#hash) of a job holds
  the values of the parameters, so the 384 labels are no longer current. The run
  deletes the labels, and each node that a job created from a
  deleted node: the 384 tables of `measure` and the 96 tables of `well_table`. Then the
  run creates them again.

Before a run, the engine can return the [preview](glossary.md#preview): the state of each [step](glossary.md#step), and the nodes
that a run deletes or can delete. The preview changes nothing.

### The core rules

1. **A [task](glossary.md#task) only creates [nodes](glossary.md#node).** A task does not change a node and does not delete a
   node. Only the [framework](glossary.md#framework) deletes a node. See principle 7.
2. **The disk is authoritative.** The [server](glossary.md#server) can build the [node records](glossary.md#node-record) again from the
   disk, with a [sync](glossary.md#sync). See principle 5.
3. **A [run](glossary.md#run) creates only what is absent.** The [engine](glossary.md#engine) creates a [job](glossary.md#job) only when no
   [applied job](glossary.md#applied-job) has the [hash](glossary.md#hash) of the job. See "A later run".

A reader who implements no [component](glossary.md#component) can stop here.

## The reference

This part is for the developer who implements a part of Fractal.

### The database and the disk

The [database](glossary.md#database) and the disk hold different parts of Fractal. The disk is authoritative
for each part that is in the two places.

| where | what |
| --- | --- |
| only in the database | the [workflow](glossary.md#workflow), the [manifest](glossary.md#manifest) of each [task package](glossary.md#task-package), the name and the absolute folder of the [dataset](glossary.md#dataset), the [records](glossary.md#record) of a [run](glossary.md#run) and of a [probe](glossary.md#probe) |
| in the database and on disk | each [node](glossary.md#node), each [applied job](glossary.md#applied-job), the [list](glossary.md#list-of-a-scan) of each [scan](glossary.md#scan) |
| only on disk | the [data of each node](glossary.md#data-of-a-node), the OME-Zarr metadata, data that no [job](glossary.md#job) created |

On disk, a node is its [document](glossary.md#document), or its [ledger entry](glossary.md#ledger-entry) when the node has no document.
An applied job is a [job line](glossary.md#job-line) of the [ledger](glossary.md#ledger). A [sync](glossary.md#sync) returns the parts of the second row
from the disk. So a [server](glossary.md#server) that is new for the dataset has the same nodes and the same
applied jobs after a sync. The records of a run stay in the database of the first
server.

### A temporary step

A [user](glossary.md#user) can mark a [step](glossary.md#step) as temporary, when its [nodes](glossary.md#node) are only for later steps. For
example, the tables of `measure` are only for `well_table`. When `well_table` is
[closed](glossary.md#closed-step), the [clear](glossary.md#clear) removes the data of these 384 tables and leaves their [node records](glossary.md#node-record).
Each of these nodes is a [node with no data](glossary.md#node-with-no-data), and only the [ledger](glossary.md#ledger) holds it on disk.

A node exists and is [current](glossary.md#current-node) by its [record](glossary.md#record). So a node with no data is current, and the
[engine](glossary.md#engine) creates no [job](glossary.md#job) for it. A job that takes a node with no data needs the data. Then
the engine first creates the job of that node again, as a job like any other. See
[clear](clear.md).

### Outside a run

Three requests change a [dataset](glossary.md#dataset) outside a [run](glossary.md#run): a [scan request](glossary.md#scan-request), a [delete](glossary.md#delete) that a [user](glossary.md#user)
starts, and a [sync](glossary.md#sync). The sync reads the dataset on disk and returns the [node records](glossary.md#node-record)
again. Only one of the three, or one run, works on a dataset at one time. See
[server](server.md).

### The components

A [component](glossary.md#component) is a modular part of the Fractal [framework](glossary.md#framework). The Fractal developers write it.
Each component is independent of the others, and it exchanges only JSON [documents](glossary.md#document) with
them. A component can have more than one implementation, for example a [runner](glossary.md#runner) for the
local machine and a runner for Slurm.

| component | what it does | where it runs | page |
| --- | --- | --- | --- |
| **Server** | The service. Stores the [database](glossary.md#database), receives the requests and holds no logic of a [run](glossary.md#run). | the [server](glossary.md#server) | [server](server.md) |
| **Engine** | The logic of a run. The [plan](glossary.md#plan) names the [deletes](glossary.md#delete) and the [jobs](glossary.md#job) from the [workflow](glossary.md#workflow), the [task definitions](glossary.md#task-definition) and the [records](glossary.md#record). The [loop](glossary.md#loop) orders the run. | in the server, or in another [place](glossary.md#place) | [task](task.md), [run](run.md) |
| **Runner** | Starts each process where the [dataset](glossary.md#dataset) is, for a job or a [system task](glossary.md#system-task), and reports the state of each job. One runner for each place. | in the server, or in another place | [runner](runner.md) |
| **Predictor** | Says what a job creates, before the job runs: the names, the paths and the [hashes](glossary.md#hash). | in the [engine](glossary.md#engine), in the server, or in a user interface | [output](output.md) |
| **Harness** | Runs the [task](glossary.md#task) of one job as a command-line program, then writes what the framework states on each new [node](glossary.md#node). | one process for each job, where the dataset is | [task](task.md), [changeset](changeset.md) |
| **System task** | A job of the framework that runs where the dataset is. | one process, where the dataset is | [apply](apply.md), [delete](delete.md), [clear](clear.md), [sync](sync.md) |

The specification describes the server as the part that stores the database and
receives the requests. A local [application](glossary.md#application) can take this part, with its own database.
The [chapters](glossary.md#chapter) say "the server" for both.

#### The system tasks

The specification describes four [system tasks](glossary.md#system-task). Each one receives one JSON [document](glossary.md#document) and
returns one. The pages name the first one the
[apply](glossary.md#apply), for short.

| system task | what it does | when it runs |
| --- | --- | --- |
| **Apply changesets** | [Lists](glossary.md#list) each new [node](glossary.md#node) in the node that holds it, writes its [ledger lines](glossary.md#ledger-line) and creates its [node record](glossary.md#node-record). See [apply](apply.md). | after the [jobs](glossary.md#job) that it applies, one apply at a time for a [dataset](glossary.md#dataset) |
| **Delete** | Removes each node of a list from the node that holds it, and removes its folder. See [delete](delete.md). | when no job and no apply runs on the dataset |
| **Clear** | Removes the data of each node of a list, and leaves its node record. See [clear](clear.md). | when no job and no apply runs on the dataset |
| **Sync** | Reads the dataset on disk and returns the node records, the [applied jobs](glossary.md#applied-job) and the [scans](glossary.md#scan) again. See [sync](sync.md). | when no [run](glossary.md#run) is active for the dataset |

### The external components

A [task](glossary.md#task) developer writes an [external component](glossary.md#external-component), and not the Fractal developers. The
[framework](glossary.md#framework) runs it as it is. See the [contract](glossary.md#contract) of a task in [task](task.md).

| external component | what it does | page |
| --- | --- | --- |
| **Task** | A command-line program, in any language. Writes new [nodes](glossary.md#node) and returns one [changeset](glossary.md#changeset) for each. | [task](task.md), [changeset](changeset.md) |
| **Scan task** | A task that takes no node. Looks at the outside of the [dataset](glossary.md#dataset) and returns one changeset for each node that it sees. | [scan](scan.md) |
| **Task package** | A package of tasks and [scan tasks](glossary.md#scan-task), with a [manifest](glossary.md#manifest) that declares them. | [task package](task-package.md) |

### The other concepts

A [concept](glossary.md#concept) is an object that the [components](glossary.md#component) handle. Each concept has a schema. A concept
is an abstraction, and it is also an interface between components.

The table holds the concepts that are not in "The core words".

| concept | what it is | page |
| --- | --- | --- |
| **Database** | The [records](glossary.md#record) that the [server](glossary.md#server) stores: one for the [dataset](glossary.md#dataset), one for each node, and the records of a [run](glossary.md#run). The server also stores the job line of each applied job. | [node](node.md), [run records](run-records.md) |
| **Task definition** | What a [task package](glossary.md#task-package) declares about one [task](glossary.md#task), for one OME-Zarr version. | [task](task.md) |
| **Node with no data** | A node of a [temporary step](glossary.md#temporary-step) with a [node record](glossary.md#node-record) and no data. When a later job takes it, the job of the node runs again. | [clear](clear.md) |
| **Selection** | How a step finds the node of one [node argument](glossary.md#node-argument), from the node records. | [selection](selection.md) |

### The documents of a run

Thirty [documents](glossary.md#document) move between the [components](glossary.md#component) and the [task](glossary.md#task). Each one is JSON and has a
model.

| document | from | to | model |
| --- | --- | --- | --- |
| [manifest](glossary.md#manifest) | [task package](glossary.md#task-package) | [server](glossary.md#server) | `Manifest` |
| [task definition](glossary.md#task-definition) | server | [engine](glossary.md#engine) | `TaskDefinition` |
| [workflow](glossary.md#workflow) | a [user](glossary.md#user) | server | `Workflow` |
| [run request](glossary.md#run-request) | a user | server | `RunRequest` |
| [scan request](glossary.md#scan-request) | a user | server | `ScanRequest` |
| [scan result](glossary.md#scan-result) | server | a user | `ScanResult` |
| [selection counts](glossary.md#selection-counts) | engine | server | `SelectionCounts` |
| records | server | engine | `DatasetRecord`, `NodeRecord` |
| records of a [run](glossary.md#run) | engine | server | `RunRecord`, `JobRecord`, `ProbeRecord`, `StoredDelete` |
| plan | engine | server | `Plan` |
| [preview](glossary.md#preview) | engine | server | `Preview` |
| [job](glossary.md#job) | engine | [harness](glossary.md#harness) | `Job` |
| job of a [probe](glossary.md#probe) | server | harness | `ProbeJob` |
| [task input](glossary.md#task-input) | harness | task | `TaskInput` |
| [scan input](glossary.md#scan-input) | harness | [scan task](glossary.md#scan-task) | `ScanInput` |
| [task output](glossary.md#task-output) | task | harness | `TaskOutput0x`, `TaskOutput1x` |
| [job result](glossary.md#job-result) | harness | apply | `JobResult0x`, `JobResult1x` |
| [predict request](glossary.md#predict-request) | engine, server, user interface | predictor | `PredictRequest` |
| [prediction](glossary.md#prediction) | predictor | engine, server, user interface | `Prediction` |
| predict refusal | predictor | engine, server, user interface | `PredictRefusal` |
| [job update](glossary.md#job-update) | [runner](glossary.md#runner) | engine | `JobUpdate` |
| [apply input](glossary.md#apply-input) | engine | apply | `ApplyInput` |
| [apply result](glossary.md#apply-result) | apply | server | `ApplyResult` |
| delete input | engine | delete | `DeleteInput` |
| [delete result](glossary.md#delete-result) | delete | server | `DeleteResult` |
| clear input | engine | clear | `ClearInput` |
| [clear result](glossary.md#clear-result) | clear | server | `ClearResult` |
| [ledger line](glossary.md#ledger-line) | apply, delete, clear, sync | the same four | `LedgerLine` |
| sync input | server | sync | `SyncInput` |
| [sync result](glossary.md#sync-result) | sync | server | `SyncResult` |

### The principles

A principle is what the design stays true to. Each principle has its reason below. The
principles 1, 2 and 4 are quoted word for word from the Fractal developers.

1. **One-to-one relationship between workflow and dataset.** A [dataset](glossary.md#dataset) has one
   [workflow](glossary.md#workflow), and a workflow is for one dataset. So a request names a dataset, and the [server](glossary.md#server) finds the
   workflow from the dataset.
2. **Adopting "[provenance](glossary.md#provenance)" from the beginning helps us to avoid some antipatterns in how
   things can/cannot run.** Each [node](glossary.md#node) states what created it. So the [engine](glossary.md#engine) decides
   what to run and what to delete from the [node records](glossary.md#node-record) and the [applied jobs](glossary.md#applied-job) of the
   [ledger](glossary.md#ledger), and from no [record](glossary.md#record) of a [run](glossary.md#run).
3. **At the end of a run, no node has a provenance that the workflow does not require.**
   The workflow requires a node
   of a [scan](glossary.md#scan) while it holds the scan. See [run](run.md) and [scan](scan.md).
4. **Interfaces between Fractal [components](glossary.md#component) ([application](glossary.md#application), [runner](glossary.md#runner), [task](glossary.md#task) [harness](glossary.md#harness), task
   execution) are never in Python, and always based on data (typically JSON [documents](glossary.md#document)
   with a corresponding JSON Schema).** This does not make any assumption about the
   transport channel (files, SSH, HTTP, ..). So a component can have more than one
   implementation.
5. **The disk is authoritative for the nodes.** The node records can be built again from
   the disk, and the disk is never built from the records. The data must be valid
   OME-Zarr without Fractal.
6. **The server and the engine open no file of the dataset.** Only a process where the
   dataset is opens a file: the task, the harness or a [system task](glossary.md#system-task). The server and the
   engine can be at another [place](glossary.md#place).
7. **A task only creates nodes.** A task does not change a node and does not delete a
   node. Only the [framework](glossary.md#framework) deletes a node: in a run, or when a [user](glossary.md#user) starts a [delete](glossary.md#delete).
   This is a [contract](glossary.md#contract) for the task developer. See [task](task.md). A [scan task](glossary.md#scan-task) also
   returns a node that exists, and leaves its folder as it is. See [scan](scan.md).
8. **A node enters the database only through a job.** Data without provenance can be on
   disk, and the framework does not know it.
9. **Of the identifiers on disk, the framework compares only the [hash](glossary.md#hash) and the id of a
   scan.** The hash is the identity of a node. The hash of a node of a [job](glossary.md#job) comes from
   its provenance: the task with its package and its version, the values of the
   [parameters](glossary.md#parameter) and the hash of each node that the job took. The id of a [step](glossary.md#step) is in no
   hash and in no provenance. So a user can change the id of a step, and no node
   changes. The provenance of a [probe](glossary.md#probe) holds the id of its scan, and the framework
   compares it. A node also holds the id of the run and the id of the job that created
   the node. The two ids state which run and which job created the node, and the
   framework compares them with nothing. A record has no identifier on disk. With the
   same workflow and the same [task packages](glossary.md#task-package), a second server can then work on the
   dataset. The two servers must not work on the dataset at the same time.
10. **A node is a record and its data.** The record states what the node is and what
    created it. The data is the folder of the node on disk. A node exists and is [current](glossary.md#current-node)
    by its record. A job needs the data only of the nodes that it takes. So the
    framework can remove the [data of a node](glossary.md#data-of-a-node) and leave the record, see [clear](clear.md).

### The design goals outside the specification

The Fractal developers want two more parts. The specification defines no shape and no
rule for them.

- **The block.** A [block](glossary.md#block) is several [steps](glossary.md#step) that a [workflow](glossary.md#workflow) uses as one step, for example
  the three [tasks](glossary.md#task) that segment one image in parts. The [engine](glossary.md#engine) expands a block to normal
  [jobs](glossary.md#job), and no [hash](glossary.md#hash) holds the block. So the same steps, written as plain steps, create
  the same [nodes](glossary.md#node). A [user](glossary.md#user) writes such a chain as plain steps of the workflow.
- **A clear for each primary node.** The [plan](glossary.md#plan) clears a node of a [temporary step](glossary.md#temporary-step) when
  each step that can take the node is [closed](glossary.md#closed-step), see [clear](clear.md). So the data of a
  temporary node stays on disk until these steps are closed for every node. A [clear](glossary.md#clear)
  that follows the jobs of one primary node removes the data earlier.

### The pages

| group | page | content |
| --- | --- | --- |
| reference | [glossary](glossary.md) | The technical words. A word has one meaning. |
| | [stories](stories.md) | The stories of the Fractal developers that the specification serves. |
| the [dataset](glossary.md#dataset) on disk | [node](node.md) | The internal model, the [records](glossary.md#record) and the dataset [documents](glossary.md#document). |
| | [changeset](changeset.md) | What a [task](glossary.md#task) returns, the [provenance](glossary.md#provenance) and the [job result](glossary.md#job-result). |
| | [apply](apply.md) | How a new [node](glossary.md#node) becomes part of the dataset. |
| | [delete](delete.md) | How the [delete](glossary.md#delete) removes a node, and what stays of a [foreign node](glossary.md#foreign-node). |
| | [clear](clear.md) | The [temporary step](glossary.md#temporary-step), the [node with no data](glossary.md#node-with-no-data) and the [clear](glossary.md#clear). |
| | [ledger](ledger.md) | The [ledger](glossary.md#ledger), the [ledger line](glossary.md#ledger-line) and the [states of a ledger entry](glossary.md#state-of-a-ledger-entry). |
| | [sync](sync.md) | How the [node records](glossary.md#node-record) are built again from the disk. |
| the task | [task](task.md) | What a task declares, the [job](glossary.md#job), and what a task receives. |
| | [output](output.md) | The [outputs](glossary.md#output) of a task, the [template](glossary.md#template) and the [predictor](glossary.md#predictor). |
| | [scan](scan.md) | The [scan task](glossary.md#scan-task), the [scan](glossary.md#scan), the [probe](glossary.md#probe), the [list of a scan](glossary.md#list-of-a-scan) and the [scan request](glossary.md#scan-request). |
| | [converter](converter.md) | The [converter](glossary.md#converter), the [unit](glossary.md#unit) and the [import](glossary.md#import). |
| | [task package](task-package.md) | The [manifest](glossary.md#manifest), the [environment](glossary.md#environment) and the [task library](glossary.md#task-library). |
| the [workflow](glossary.md#workflow) and the [run](glossary.md#run) | [workflow](workflow.md) | The workflow and its [steps](glossary.md#step). |
| | [selection](selection.md) | How a step finds its nodes. |
| | [run](run.md) | The [plan](glossary.md#plan), the [loop](glossary.md#loop), the [closed step](glossary.md#closed-step), the [current node](glossary.md#current-node), the [preview](glossary.md#preview) and the end of a run. |
| | [run records](run-records.md) | What the [server](glossary.md#server) stores for a run and for a probe, what the [loop](glossary.md#loop) reads and writes, and a run that stops. |
| the services | [runner](runner.md) | The four operations of the runner, the [job update](glossary.md#job-update), the [cancel](glossary.md#cancel), and a job whose process no longer exists. |
| | [server](server.md) | What the server stores, the requests, the table of the [system tasks](glossary.md#system-task) and the [run request](glossary.md#run-request). |

Read this page and the glossary before a [chapter](glossary.md#chapter). A chapter names a [concept](glossary.md#concept) of another
chapter with a link. The pages output, scan, converter and [task package](glossary.md#task-package) are a part of the task
chapter, and the page [run records](glossary.md#run-record) is a part of the run chapter.

A chapter cites a story by its id, for example (W1). The stories say why a chapter
exists.

The specification has three parts: the pages, the models and the schemas. The models
are the source of every shape. The mock in `mock/` only shows that the shapes fit
together. Nothing in the mock binds an implementation, and a rule of a page holds also
when the mock does not show it. Each chapter names its [examples](glossary.md#examples): an
example document that a test checks against its model, or a script of the mock that
shows the chapter at work.
