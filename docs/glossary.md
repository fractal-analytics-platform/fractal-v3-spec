# Glossary

The technical words of the specification. A word has one meaning. A word enters this
file before a text uses it.

- **Node**: one thing in a dataset that has a type and a name, for example an image or a
  plate.
- **Collection**: a node that holds other nodes. In 1.x no other type of node holds a
  node. In 0.5 a plate, a well and an image also hold nodes.
- **Dataset**: the collection at the root. The dataset exists before any job and has no
  parent.
- **Parent**: the node that holds a node.
- **Document**: the file that keeps the metadata of a node.
- **List**: a node lists another node when the document of the first names the second.
- **Entry**: one listed node in the document of a collection or of a 0.x dataset.
- **Inlined node**: a 1.x node that has no document of its own. The document of another
  node holds the inlined node.
- **Node reference**: the folder of a document, relative to the dataset, and, for an
  inlined node, the id of the node in that document.
- **Resolved node reference**: a node reference with the folder of the dataset and the
  two joined. The harness writes one in the task input for each node argument.
- **Path**: where a document is, in an entry: a type, a format and a location.
- **Trait**: a typed statement of what a node is for, for example `plate` or `well`. A
  1.x node has a list of traits. A 0.x node has none.
- **Fractal trait**: the trait that Fractal owns. The Fractal trait holds a role and free
  values.
- **Extension**: a set of custom types that a URI names. A 1.x document names each
  extension that it uses.
- **Role**: what a node is to Fractal, for example `plate` or `label`.
- **Component**: a modular part of the Fractal framework that the team of Fractal writes,
  for example the engine or the harness. A component exchanges only JSON documents with
  the other components.
- **External component**: a part that a task developer writes and Fractal runs: a task or
  a task package.
- **Chapter**: one unit of the specification: its models, its document and its witness.
  The chapters are node, task, changeset, apply, delete, workflow, selection, run,
  bury, runner, server and sync.
- **Concept**: an object that the components handle. A concept has a schema.
- **Server**: the service of Fractal. The server keeps the database, receives the
  requests of a person and holds no logic of a run.
- **Application**: a program that takes the part of the server on one machine, with its
  own database. The chapters say "the server" for both.
- **Runner**: the component that starts each process where the dataset is, and reports
  the state of each job. A runner is for one place.
- **Place**: where a process can open the folder of a dataset, for example one machine
  or a cluster.
- **Job update**: what the runner gives when the state of a job changes: the id of the
  job, the new state, the time and the error text.
- **Error text**: the short text of the error of a failed job.
- **Cancel**: the stop of each job of a run that is not over.
- **Engine**: the part of Fractal that holds the logic of a run. The engine makes the
  jobs. It is separate from the server. The engine has two parts, the plan and the loop.
- **Framework**: every part of Fractal that is not a task: the server, the engine, the runner, the
  harness and the system tasks.
- **Database**: where the server keeps the records.
- **Record**: what the server keeps in the database. A record is a node record, a
  dataset record, or one of the three records of a run.
- **Node record**: the record of one node.
- **Dataset record**: the record of one dataset: its name, its absolute folder and its
  OME-Zarr version.
- **Task**: a command-line program (CLI) that takes nodes and creates nodes.
- **Command**: the line that starts the program of a task, for example `segment`. The
  task definition holds it.
- **Task package**: a package that holds tasks and their task definitions.
- **Manifest**: the document of a task package: its name, its version and its task
  definitions.
- **Environment**: what the command of a task needs to start at a place, for example a
  Python environment or a container.
- **Task library**: the Python library of Fractal for a task developer. Nothing in the
  task library binds.
- **Task definition**: what a task package declares about one task, for one OME-Zarr
  version.
- **Node argument**: one named input of a task that takes a node. A node argument is
  primary or secondary.
- **Primary node argument**: the one node argument that is the unit of work of a task. A
  step runs one job for each of its nodes. It is never optional.
- **Secondary node argument**: a node argument that is not the primary node argument. It
  can be optional, and it can take many nodes.
- **Harness**: the process that runs the task of one job, with the command of the task.
- **Task input**: the JSON document that the harness writes for the task of one job.
- **Task output**: the JSON document that a task writes for the harness. It holds the
  changesets and the warnings of the task. It has at least one changeset, apart from a
  converter that runs again.
- **Parameter**: one named input of a task that is not a node.
- **Contract**: what a task must do so that Fractal can keep the dataset correct.
- **Job**: one run of a task on the nodes that the job gives it.
- **UUID**: an identifier of 128 bits that is unique with no registry, as RFC 9562
  defines it. The id of a run and the id of a job are UUIDs.
- **Blocked job**: a job that the engine does not make, because a required node argument
  got no node.
- **Converter**: a task that makes nodes from data outside the dataset. A run request
  can make a converter run again while its nodes exist.
- **Changeset**: what a task returns for one new node: what the node is, where the task
  wrote it, and which node the new node goes inside.
- **Provenance**: where a node comes from: the step and the task that made it, with the
  values of the parameters and the inputs of the job.
- **Job mark**: the id of the run and the id of the job that made a node. The harness
  writes it on each new node, apart from the provenance.
- **Fractal block**: the key `fractal` in the document of a 0.x node. The Fractal block
  holds the Fractal trait, the provenance, the job mark and the kept mark.
- **Job result**: the document that the harness gives for one job: the job mark, the
  provenance, the changesets and the warnings of the task.
- **Workflow**: an ordered list of steps.
- **Step**: one entry of a workflow: a task, its selections and its parameters. A user
  writes the step.
- **Arm**: a condition on the primary node of a job, with values of the parameters or
  `skip`. A step can have an ordered list of arms.
- **Skipped job**: a job that the engine does not make, because a `skip` arm holds for
  its primary node, or because a `skip` arm of an earlier step left it with no input.
- **Selection**: how a step finds the node of one node argument.
- **Attribute**: a field of the node record that a predicate reads: the type, the name,
  the role or a free value.
- **Predicate**: one condition of a selection on a node: on an attribute of its node
  record, or on the nodes that a job made from the node.
- **Selection counts**: what the engine gives for one step before a run: how many
  nodes each selection of the step gives.
- **Anchor**: the node where the walk of a `related` selection starts.
- **Run**: one submission of the workflow for a dataset.
- **Run request**: what a person gives to the server to start a run: the dataset, and
  the converter steps that run again.
- **Plan**: what the engine gives for one step, from the records as they are now: the
  nodes to delete and the jobs to run. The engine runs a plan, and a user writes a
  step.
- **Loop**: the part of the engine that orders a run. The loop asks for each plan and
  starts the delete, the jobs and the apply.
- **Valid node**: a node with a provenance that a job of the workflow gives now. A run
  deletes a node that is not valid.
- **Failed job**: a job that ended with an error, that the harness refused, or whose
  process is gone. A failed job has no job result.
- **Frozen job**: a job that the engine does not make again and whose nodes the engine
  does not delete, because a kept node comes from its nodes.
- **Preview**: what the engine gives for a workflow and a dataset before a run: the
  frozen jobs and the nodes that a run deletes. The preview changes nothing.
- **End state**: how a run ends: complete, incomplete or stopped.
- **Run record**: what the server knows about one run: its id, its dataset, its state,
  its times and the counts of each step.
- **Job record**: what the server knows about one job of a run: its ids, its state, its
  times, and if an apply read its job result.
- **Stored delete**: the list of a delete or of a bury, which the loop or the server
  writes in the database before the delete or the bury starts.
- **Kept node**: a node that a person marks, with a reason in free text.
- **Kept mark**: what a person writes on a node to keep it. The kept mark holds the reason.
- **System task**: a job of Fractal itself that runs where the dataset is. The apply, the
  delete, the bury, the sync and the keep are system tasks.
- **Keep**: the system task that writes or removes the kept mark of a node on disk.
- **Apply**: short for apply changesets, the system task that applies the changesets of a
  set of jobs. It lists the new nodes and makes their node records, from the job results.
- **Apply result**: what one apply gives to the server: the new node records and the
  refusals.
- **Refusal**: one changeset that the apply did not accept, with the reason.
- **Delete**: the system task that removes nodes. It removes each node from the list of
  the node that holds it, and removes its folder.
- **Delete result**: what one delete gives to the server: the nodes that are gone, and
  the kept nodes that it found on disk.
- **Temporary step**: a step with nodes that are only for later steps. A complete run
  buries its nodes.
- **Bury**: the system task that removes the data of a node and keeps its node record
  in the graveyard.
- **Buried node**: a node with a node record and no data on disk. For the engine, a
  buried node exists.
- **Graveyard**: the file `fractal/graveyard.json` of a dataset. It holds the node
  record of each buried node.
- **Bury result**: what one bury gives to the server: the nodes that are buried, and
  the kept nodes that it found on disk.
- **Refill**: a job that makes a buried node again, because a job of a plan takes the
  node.
- **Sync**: the system task that reads the dataset on disk and gives the node records
  again.
- **Sync result**: what one sync gives to the server: the node records, the missing
  nodes and the folders of unlisted data.
- **Missing node**: a node that a list names and that has no document on disk.
- **Unlisted data**: a document on disk that no list names, with its folder.
- **Witness**: what shows a chapter at work: a script in `mock/witnesses/`, for one
  OME-Zarr version, or an example that a test checks against its model.
- **0.x**: an OME-Zarr version before 1.0. Today the specification covers 0.5.
- **1.x**: OME-Zarr with collections, as the revision of RFC-8 defines them. The models
  name the version `1.0`.
