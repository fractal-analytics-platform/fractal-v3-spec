# Overview

Fractal is a framework to process bioimaging data at scale in the OME-Zarr format. A user
chains tasks into a workflow, and Fractal runs the workflow on a dataset, on a local
machine or on a cluster.

This specification describes Fractal v3. In v3 a dataset has one OME-Zarr version, 0.5 or
1.x, and a task returns what it made instead of changing the dataset itself.

This document names each component, each concept and each document. Read it first.

## Reading guide

A name in brackets, for example [runner], is a component or a concept of the first
prototype that this specification does not describe yet. The name is a placeholder, and it
decides nothing. Each one enters alone, after a new look at it, and it can then change,
get another name or not enter at all.

## The components

A component is a modular part of the Fractal framework. The team of Fractal writes it.
Each component is independent of the others, and it exchanges only JSON documents with
them. A component can have more than one implementation, for example a runner for the
local machine and a runner for Slurm.

| component | what it does | where it runs | document |
| --- | --- | --- | --- |
| **Server** | The service. Keeps the database and holds no logic of a run. | the server | [node](node.md) |
| **Engine** | The logic of a run. Makes the jobs from the task definitions and the records. | in the server, or in another place | [task](task.md) |
| **Harness** | Runs the task of one job as a CLI, then writes what Fractal states on each new node. | one process for each job, where the dataset is | [task](task.md), [changeset](changeset.md) |
| **System task** | A job of Fractal itself that runs where the dataset is. | one process, where the dataset is | [apply](apply.md) |

The server and the engine open no file of the dataset. The specification describes the
server and the engine only this far.

### The system tasks

The specification describes one system task so far: apply changesets. The documents name
it the apply, for short.

| system task | what it does | when it runs |
| --- | --- | --- |
| **Apply changesets** | Lists each new node of a step in the node that holds it, and makes its node record. See [apply](apply.md). | once for each step, after its jobs |

## The external components

A task developer writes an external component, and not the team of Fractal. Fractal runs
it as it is. See the contract of a task in [task](task.md).

| external component | what it does | document |
| --- | --- | --- |
| **Task** | A command-line program (CLI), in any language. Writes new nodes and returns one changeset for each. | [task](task.md), [changeset](changeset.md) |

## The concepts

A concept is an object that the components handle. Each concept has a schema. A concept
is an abstraction, and it is also an interface between components.

| concept | what it is | document |
| --- | --- | --- |
| **Dataset** | The nodes on disk, as valid OME-Zarr, plus additional side car files (auxilary node, logs, others, etc..). The user owns it. | [node](node.md) |
| **Database** | The records that the server keeps: one for the dataset and one for each node. | [node](node.md) |
| **Task definition** | What a task package declares about one task, for one OME-Zarr version. | [task](task.md) |
| **Job** | One run of a task on the nodes that the job names. | [task](task.md) |
| **Changeset** | What a task returns for one new node. | [changeset](changeset.md) |
| **Provenance** | Where a node comes from. The harness writes it on each new node. | [changeset](changeset.md) |

## The documents

| document | content |
| --- | --- |
| [glossary](glossary.md) | The technical words. A word has one meaning. |
| [node](node.md) | The internal model, the records and the dataset documents. |
| [task](task.md) | What a task declares, the job, and what a task receives. |
| [changeset](changeset.md) | What a task returns, the provenance and the job result. |
| [apply](apply.md) | How a new node becomes part of the dataset. |
| [stories](stories.md) | The stories of the team that the specification serves. |
