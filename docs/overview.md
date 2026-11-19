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

## The concepts

A concept is an object that the components handle. Each concept has a schema. A concept
is an abstraction, and it is also an interface between components.

| concept | what it is | document |
| --- | --- | --- |
| **Dataset** | The nodes on disk, as valid OME-Zarr, plus additional side car files (auxilary node, logs, others, etc..). The user owns it. | [node](node.md) |
| **Database** | The records that the server keeps: one for the dataset and one for each node. | [node](node.md) |

## The documents

| document | content |
| --- | --- |
| [glossary](glossary.md) | The technical words. A word has one meaning. |
| [node](node.md) | The internal model, the records and the dataset documents. |
