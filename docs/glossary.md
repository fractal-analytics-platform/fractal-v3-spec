# Glossary

The technical words of the specification. A word has one meaning. A word enters this
page before a text uses it.

Fifteen words are the core: [dataset](#dataset), [node](#node), [ledger](#ledger), [hash](#hash),
[provenance](#provenance), [task](#task), [changeset](#changeset), [job](#job), [apply](#apply),
[scan](#scan), [converter](#converter), [workflow](#workflow), [step](#step), [plan](#plan),
[run](#run). See "The core" of the [overview](README.md).

- <a id="node"></a>**Node**: one element of a dataset that has a type and a name, for example an image or a
  plate.
- <a id="collection"></a>**Collection**: a node that holds other nodes. In 1.x no other type of node holds a
  node. In 0.5 a plate, a well and an image also hold nodes.
- <a id="dataset"></a>**Dataset**: the collection at the root. The dataset exists before any job and has no
  parent.
- <a id="parent"></a>**Parent**: the node that holds a node.
- <a id="document"></a>**Document**: a JSON file. The document of a node is the file that holds the metadata
  of the node. A file of `docs/` is a page, and not a document.
- <a id="list"></a>**List**: a node lists another node when the document of the first names the second.
- <a id="entry"></a>**Entry**: one listed node in the document of a collection or of a 0.5 dataset.
- <a id="inlined-node"></a>**Inlined node**: a 1.x node that has no document of its own. The document of another
  node holds the inlined node.
- <a id="node-reference"></a>**Node reference**: the folder of a document, relative to the dataset, and, for an
  inlined node, the id of the node in that document.
- <a id="resolved-node-reference"></a>**Resolved node reference**: a node reference with the folder of the dataset and the
  two joined. The harness writes one in the task input for each node argument.
- <a id="path"></a>**Path**: where a document is, in an entry: a type, a format and a location.
- <a id="trait"></a>**Trait**: a typed statement of what a node is for, for example `plate` or `well`. A
  1.x node has a list of traits. A 0.5 node has none.
- <a id="fractal-trait"></a>**Fractal trait**: the trait that the framework writes and reads. The Fractal trait
  holds a role and free values.
- <a id="extension"></a>**Extension**: a set of custom types that a URI names. A 1.x document names each
  extension that it uses.
- <a id="role"></a>**Role**: what a node is for the framework, for example `plate` or `label`.
- <a id="component"></a>**Component**: a modular part of the framework that the Fractal developers write,
  for example the engine or the harness. A component exchanges only JSON documents with
  the other components.
- <a id="external-component"></a>**External component**: a part that a task developer writes and the framework runs: a
  task, a scan task or a task package.
- <a id="chapter"></a>**Chapter**: one unit of the specification: its models, its page and its examples.
  The chapters are node, task, changeset, apply, delete, clear, ledger, sync, workflow,
  selection, run, runner and server.
- <a id="concept"></a>**Concept**: an object that the components handle. A concept has a schema.
- <a id="server"></a>**Server**: the service of Fractal. The server stores the database, receives the
  requests of a user and holds no logic of a run.
- <a id="user"></a>**User**: the human who works with Fractal through the server or an application. The
  user registers a dataset, writes its workflow and starts a run.
- <a id="application"></a>**Application**: a program that takes the part of the server on one machine, with its
  own database. The chapters say "the server" for both.
- <a id="runner"></a>**Runner**: the component that starts each process where the dataset is, and reports
  the state of each job. A runner is for one place.
- <a id="place"></a>**Place**: where a process can open the folder of a dataset, for example one machine
  or a cluster.
- <a id="job-update"></a>**Job update**: what the runner returns for a job when the loop or the server requests
  its state: the id of the job, the state, the time of the start, the time of the end
  and the error text.
- <a id="error-text"></a>**Error text**: the short text of the error of a failed job.
- <a id="cancel"></a>**Cancel**: the stop of each job of a run that has not ended.
- <a id="engine"></a>**Engine**: the part of Fractal that holds the logic of a run. The engine creates the
  jobs. It is separate from the server. The engine has two parts, the plan and the loop.
- <a id="framework"></a>**Framework**: every part of Fractal that is not a task: the server, the engine, the runner, the
  predictor, the harness and the system tasks.
- <a id="database"></a>**Database**: where the server stores the records, the job lines of the applied jobs, the
  workflows and the manifests.
- <a id="record"></a>**Record**: what the server stores in the database. A record is a node record, a
  dataset record, or one of the four records of a run: a run record, a job record, a
  probe record or a stored delete.
- <a id="node-record"></a>**Node record**: the record of one node.
- <a id="data-of-a-node"></a>**Data of a node**: the folder of the node on disk, with its document and its arrays.
- <a id="dataset-record"></a>**Dataset record**: the record of one dataset: its name, its absolute folder and its
  OME-Zarr version.
- <a id="task"></a>**Task**: a command-line program that takes nodes and creates nodes.
- <a id="command"></a>**Command**: the line that starts the program of a task, for example `segment`. The
  task definition holds it.
- <a id="task-package"></a>**Task package**: a package that holds tasks and their task definitions.
- <a id="manifest"></a>**Manifest**: the document of a task package: its name, its version, its task
  definitions and its scan tasks.
- <a id="environment"></a>**Environment**: what the command of a task needs to start at a place, for example a
  Python environment or a container.
- <a id="task-library"></a>**Task library**: the Python library of Fractal for a task developer. Nothing in the
  task library binds.
- <a id="task-definition"></a>**Task definition**: what a task package declares about one task, for one OME-Zarr
  version.
- <a id="node-argument"></a>**Node argument**: one named input of a task that takes a node. A node argument is
  primary or secondary.
- <a id="primary-node-argument"></a>**Primary node argument**: the one node argument that is the unit of work of a task. A
  step runs one job for each of its nodes. It is never optional.
- <a id="secondary-node-argument"></a>**Secondary node argument**: a node argument that is not the primary node argument. It
  can be optional, and it can take many nodes.
- <a id="writable"></a>**Writable**: the mark of a node argument whose node can get a new node inside.
- <a id="default-node"></a>**Default node**: the node of a secondary node argument when the step binds none. The
  task definition states it as one relation in the tree, from the primary node.
- <a id="output"></a>**Output**: one named entry of `outputs` in a task definition: a kind of node that
  the task can create. A node holds the name of its output.
- <a id="exact-output"></a>**Exact output**: an output that is exactly one node. The task definition states the
  name and the path of the node before the job runs.
- <a id="maybe-output"></a>**Maybe output**: an output that is no node, one node or many nodes. The task gives
  each name and each path when it runs.
- <a id="template"></a>**Template**: a text with names in braces, for example `{image.name}_{label_name}`.
  A name is a parameter or the name of the node of a node argument.
- <a id="predictor"></a>**Predictor**: the component that says what a job creates, before the job runs.
- <a id="predict-request"></a>**Predict request**: what the predictor reads for one job: the task definition, the
  values of the parameters and the nodes of the job.
- <a id="prediction"></a>**Prediction**: what the predictor returns: the filled parameters, the hash of the
  job, and the node of each exact output.
- <a id="foreign-node"></a>**Foreign node**: a node whose data the task did not write, for example a label that
  a person made. An output declares a foreign node with the mark `foreign`.
- <a id="auxiliary-node"></a>**Auxiliary node**: a node that is a small JSON value and has no folder. It has the
  type `auxiliary`. No document lists it, and its parent can be any node.
- <a id="harness"></a>**Harness**: the process that runs the task of one job, with the command of the task.
- <a id="task-input"></a>**Task input**: the JSON document that the harness writes for the task of one job.
- <a id="task-output"></a>**Task output**: the JSON document that a task writes for the harness. It holds the
  changesets and the warnings of the task. It has one changeset for each exact output
  of the task.
- <a id="parameter"></a>**Parameter**: one named input of a task that is not a node.
- <a id="contract"></a>**Contract**: what a task must do so that the dataset stays correct.
- <a id="job"></a>**Job**: one execution of a task on the nodes that the job names.
- <a id="uuid"></a>**UUID**: an identifier of 128 bits that is unique with no registry, as RFC 9562
  defines it. The id of a run and the id of a job are UUIDs.
- <a id="candidate"></a>**Candidate**: a node that a step works on: the primary selection selects the node.
  A step has a job for each candidate, or a reason for no job.
- <a id="blocked-candidate"></a>**Blocked candidate**: a candidate with no job, because a required node argument got
  no node.
- <a id="refused-candidate"></a>**Refused candidate**: a candidate with no job, because the engine refuses the job.
- <a id="converter"></a>**Converter**: a scan and a step that create nodes from data outside the dataset. The
  scan says what to convert, and the step converts one unit in each job.
- <a id="unit"></a>**Unit**: an auxiliary node of a scan, with the role `unit`. Its value says what one
  job of the step of a converter converts.
- <a id="import"></a>**Import**: a scan that brings OME-Zarr data that another program wrote into the
  dataset. Each node of an import is a foreign node.
- <a id="scan-task"></a>**Scan task**: a task that looks at the outside of the dataset and takes no node. A
  manifest holds the scan tasks in `scan_tasks`.
- <a id="scan"></a>**Scan**: one use of a scan task in a workflow, with an id and the values of the
  parameters. A workflow holds the scans in `scans`, beside the steps.
- <a id="probe"></a>**Probe**: one execution of a scan task for a scan. A scan probes only when a user
  requests it.
- <a id="list-of-a-scan"></a>**List of a scan**: the nodes that the probes of a scan returned and that no delete
  removed. An entry of `from` that names the scan gives these nodes.
- <a id="scan-request"></a>**Scan request**: what a user sends to the server to start a probe: the dataset and
  the ids of the scans.
- <a id="scan-result"></a>**Scan result**: what one probe changed in the list of its scan: the nodes that are
  new, changed and not seen, and the number of nodes that are the same.
- <a id="scan-input"></a>**Scan input**: the JSON document that the harness writes for the scan task of one
  probe: the folder of the dataset and the values of the parameters.
- <a id="changeset"></a>**Changeset**: what a task returns for one new node: what the node is, where the task
  wrote it, and which node the new node goes inside.
- <a id="provenance"></a>**Provenance**: where a node comes from: the task that created it, with the values of
  the parameters and the hash of each node of the job. Beside each hash, it holds the
  node reference of the node, for a person. The provenance of a probe holds
  the id of the scan in the place of the nodes.
- <a id="hash"></a>**Hash**: the identity of a node, 64 hex characters. The engine computes the hash from
  the provenance, the output and the path key of the node, and not from the data. The
  hash of a node of a scan comes from the type, the role, the name, the path and the
  value of the node.
- <a id="path-key"></a>**Path key**: the path of a node as a part of its hash, when the output of the node
  declares no path. The field is `key`.
- <a id="ledger"></a>**Ledger**: the file `fractal/ledger.jsonl` of a dataset. It holds a ledger entry for
  each node that a job of the dataset created.
- <a id="ledger-line"></a>**Ledger line**: one line of the ledger, a JSON document. It is a job line, a node
  line or a state line.
- <a id="job-line"></a>**Job line**: the ledger line of one job that was applied: the hash of the job, the
  job mark, the provenance and the hashes of the nodes that the job created.
- <a id="node-line"></a>**Node line**: the ledger line that starts a ledger entry. It holds what the node
  record holds, except the provenance and the job mark.
- <a id="state-line"></a>**State line**: the ledger line that gives a ledger entry a new state.
- <a id="ledger-entry"></a>**Ledger entry**: the lines of one node hash in the ledger: a node line, and the
  state lines after it.
- <a id="state-of-a-ledger-entry"></a>**State of a ledger entry**: `data`, `no_data` or `gone`. With `data` the node has
  its node record and its data. With `no_data` the framework removed the data. With
  `gone` the node is deleted.
- <a id="job-mark"></a>**Job mark**: the id of the run and the id of the job that created a node. The harness
  writes it on each new node, apart from the provenance.
- <a id="fractal-block"></a>**Fractal block**: the key `fractal` in the document of a 0.5 node. The Fractal block
  holds the Fractal trait, the hash, the output, the path key, the provenance, the job
  mark and the mark `foreign`.
- <a id="job-result"></a>**Job result**: the document that the harness gives to the apply for one job: the
  job mark, the provenance, the changesets and the warnings of the task.
- <a id="waiting-job-result"></a>**Waiting job result**: the job result of a job that ended, until an apply
  reads it.
- <a id="workflow"></a>**Workflow**: an ordered list of steps, with the scans, the filters and the sources
  that the steps name.
- <a id="step"></a>**Step**: one entry of a workflow: a task, its selections and its parameters. A user
  writes the step.
- <a id="filter"></a>**Filter**: a named condition on nodes. A workflow declares the filter one time, and a
  `where` names the filter.
- <a id="source"></a>**Source**: a named list of entries of `from`. A workflow declares the source one
  time, and a `from` names the source.
- <a id="block"></a>**Block**: several steps that a workflow uses as one step. A block is a design goal,
  and the specification defines no shape for it.
- <a id="selection"></a>**Selection**: how a step finds the node of one node argument.
- <a id="attribute"></a>**Attribute**: a field of the node record that a predicate reads: the type, the name,
  the role, the path or a free value.
- <a id="predicate"></a>**Predicate**: one test of a node: on an attribute of its node record, or on the
  nodes that a job created from the node.
- <a id="condition"></a>**Condition**: what a `where` holds: one predicate, or conditions that `all`, `any`
  and `not` join.
- <a id="final-answer"></a>**Final answer**: the answer of a selection for a node, yes or no, that no later
  apply can change. An answer that an apply can change is not final.
- <a id="selection-counts"></a>**Selection counts**: what the engine returns for one step before a run: how many
  nodes each selection of the step selects.
- <a id="anchor"></a>**Anchor**: the node where the walk of a `related` selection starts.
- <a id="relation"></a>**Relation**: one part of the walk of a `related` selection. A relation maps a set of
  nodes to a set of nodes.
- <a id="run"></a>**Run**: one execution of the workflow on a dataset.
- <a id="run-request"></a>**Run request**: what a user sends to the server to start a run: the dataset.
- <a id="plan"></a>**Plan**: what the engine returns from the records as they are now:
  the nodes to delete, the nodes to clear and the jobs to run, for every step, the blocked
  and the refused candidates, and the state of each step.
- <a id="loop"></a>**Loop**: the part of the engine that orders a run. The loop requests a plan at
  the start of a run and when the records change, and starts the delete, the clear, the
  jobs and the apply.
- <a id="applied-job"></a>**Applied job**: a job whose job result the apply accepted. An applied job has a job
  line in the ledger.
- <a id="ready-job"></a>**Ready job**: a job that can run now: each of its nodes exists and has its data, and each
  answer of its selections is final.
- <a id="waiting-candidate"></a>**Waiting candidate**: a candidate with no job, because an answer of a selection of
  its job is not final, or because a node of its job has no data.
- <a id="closed-step"></a>**Closed step**: a step that gets no new job in the run. Each step that its
  selections name is closed, and each of its candidates has an applied job or a final
  reason for no job.
- <a id="state-of-a-step"></a>**State of a step**: the numbers of one step in a plan or in a preview: the ready
  jobs, the applied jobs, the waiting, blocked and refused candidates, and if the step
  is closed.
- <a id="current-node"></a>**Current node**: a node of a job that the workflow requires now, or a node of a scan
  that the workflow holds. A run deletes a node that is not current.
- <a id="failed-job"></a>**Failed job**: a job that ended with an error, that the harness refused, or whose
  process no longer exists. A failed job has no job result.
- <a id="preview"></a>**Preview**: what the engine returns for a workflow and a dataset before a run: the
  state of each step, the blocked and the refused candidates, and the nodes that a run
  deletes. The preview changes nothing.
- <a id="end-state"></a>**End state**: how a run ends: complete, incomplete or stopped.
- <a id="run-record"></a>**Run record**: what the server knows about one run: its id, its dataset, its run
  request, a copy of the workflow, its state, its times and the counts of each step.
- <a id="job-record"></a>**Job record**: what the server knows about one job of a run: its ids, its hash, its
  state, its times, and if an apply read its job result. Until that apply, it also holds
  the entry of the apply input for its job.
- <a id="probe-record"></a>**Probe record**: what the server knows about one probe: its ids, a copy of the scan,
  its state, its times and its scan result.
- <a id="stored-delete"></a>**Stored delete**: the nodes of a delete or of a clear, which the loop or the server
  writes in the database before the delete or the clear starts.
- <a id="system-task"></a>**System task**: a job of the framework that runs where the dataset is. The apply, the
  delete, the clear and the sync are system tasks. Each one receives one JSON document,
  its input, and returns one, its result.
- <a id="apply"></a>**Apply**: short for apply changesets, the system task that applies the changesets of a
  set of jobs. It lists the new nodes, writes their ledger lines and creates their node
  records, from the job results.
- <a id="apply-input"></a>**Apply input**: what the apply receives: the dataset record and, for each job, the
  job, the node of each exact output and the names of the foreign outputs.
- <a id="apply-result"></a>**Apply result**: what one apply returns to the server: the node records and the job
  lines of the applied jobs, the refusals and the scan results.
- <a id="refusal"></a>**Refusal**: one changeset that the apply did not accept, with one reason of a closed
  list.
- <a id="delete"></a>**Delete**: the system task that removes nodes. It removes each node from the list of
  the node that holds it, and removes its folder.
- <a id="delete-result"></a>**Delete result**: what one delete returns to the server: the nodes that no longer
  exist, and the hash of each job that is no longer applied.
- <a id="temporary-step"></a>**Temporary step**: a step with nodes that are only for later steps. The clear removes
  their data when each step that can take them is closed.
- <a id="clear"></a>**Clear**: the system task that removes the data of a node and leaves its node
  record.
- <a id="node-with-no-data"></a>**Node with no data**: a node whose data the clear removed. Its ledger entry and its
  node record have the state `no_data`. The node exists and is current by its record,
  as every node.
- <a id="clear-result"></a>**Clear result**: what one clear returns to the server: the nodes that have no data.
- <a id="sync"></a>**Sync**: the system task that reads the dataset on disk and returns the node records
  again.
- <a id="sync-result"></a>**Sync result**: what one sync returns to the server: the node records, the job lines
  of the applied jobs, the list and the last probe of each scan, the missing nodes and
  the folders of unlisted data.
- <a id="missing-node"></a>**Missing node**: a node that a list names and that has no document on disk.
- <a id="unlisted-data"></a>**Unlisted data**: a document on disk that no list names, with its folder.
- <a id="examples"></a>**Examples**: what shows a chapter at work: an example document that a test checks
  against its model, or a script in `mock/examples/` for one OME-Zarr version.
- <a id="0x"></a>**0.x**: an OME-Zarr version before 1.0. The specification covers 0.5, and the text
  says 0.5. The names of the models say `0x`.
- <a id="1x"></a>**1.x**: OME-Zarr with collections, as the revision of RFC-8 defines them. The models
  name the version `1.0`.
