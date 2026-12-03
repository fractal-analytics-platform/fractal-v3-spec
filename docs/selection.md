# Selection

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/selection/common.py) | every version and the server | `Selection`, `FromSelection`, `RelatedSelection`, `StepEntry`, `ScanEntry`, `DatasetEntry`, `SourceEntry`, `AllOf`, `AnyOf`, `Not`, `FilterRef`, `Exists`, `Equals`, `HasDerived`, `SiblingOf`, `DescendantOf`, `AncestorOf`, `DerivedFrom` | [`workflow`](../schemas/workflow.schema.json) |
| | | `SelectionCounts`, `NodeCounts` | [`selection-counts`](../schemas/selection-counts.schema.json) |

The shapes are the same for every OME-Zarr version. A [selection](glossary.md#selection) is a part of a [step](glossary.md#step), so
the schema of the [workflow](glossary.md#workflow) holds it. The step, `Step`, is a shape of the
[workflow](workflow.md) [chapter](glossary.md#chapter).

## Purpose

A [task](glossary.md#task) takes [nodes](glossary.md#node) as input. A [step](glossary.md#step) says where its nodes come from, and the [engine](glossary.md#engine)
finds the nodes. This [chapter](glossary.md#chapter) defines the [selection](glossary.md#selection): how a step finds the node of one
[node argument](glossary.md#node-argument).

The implementer of the engine implements this chapter. A [user](glossary.md#user), or a program that writes
a [workflow](glossary.md#workflow) for a user, writes the selections of a step.

## Mechanism

### One selection for each node argument

A [step](glossary.md#step) has one [selection](glossary.md#selection) for its [primary node argument](glossary.md#primary-node-argument), and one for each [secondary node
argument](glossary.md#secondary-node-argument), by name.

- The primary selection is required, because the primary node argument is never
  optional. The [engine](glossary.md#engine) creates one [job](glossary.md#job) for each [node](glossary.md#node) that the primary selection selects.
- An optional secondary node argument can have no selection. Then the [node argument](glossary.md#node-argument)
  gets no node.

The engine resolves a selection from the [node records](glossary.md#node-record). The engine opens no file of the
[dataset](glossary.md#dataset), because the engine can be at another [place](glossary.md#place) than the dataset (principle 6).

### The two forms

A [selection](glossary.md#selection) has one of two forms. The key `from` or the key `related` names the form.

- **`from`**: the [nodes](glossary.md#node) that a list of entries gives, with a [condition](glossary.md#condition) on them, `where`.
- **`related`**: the nodes that a walk reaches from a node of the [job](glossary.md#job). Only a secondary
  selection has this form.

### The entries of `from`

The field `from` is a list of entries. The [selection](glossary.md#selection) takes the [nodes](glossary.md#node) of all the
entries. An entry has one of six forms:

| entry | gives |
| --- | --- |
| `{"step": "convert"}` | every node that the [step](glossary.md#step) created |
| `{"step": "segment", "output": "label"}` | the nodes of one [output](output.md) of the [task](glossary.md#task) of the step |
| `{"scan": "convert_init"}` | every node of the [list](glossary.md#list-of-a-scan) of the [scan](scan.md) |
| `{"scan": "convert_init", "output": "unit"}` | the nodes of one [output](glossary.md#output) of the [scan task](glossary.md#scan-task) of the [scan](glossary.md#scan) |
| `{"dataset": true}` | the [dataset](glossary.md#dataset) itself, which is one node |
| `{"source": "labels"}` | the nodes of every entry of a [source](glossary.md#source) of the [workflow](workflow.md) |

A [node record](glossary.md#node-record) holds the name of its output. The model refuses one entry twice in a
selection. The [server](glossary.md#server) has the [task definitions](glossary.md#task-definition) and the scan tasks. The server refuses
a [run request](glossary.md#run-request) when an entry names an output that the task of the step, or the scan
task of the scan, does not declare.

The step `convert` of the [workflow](workflow.md) [chapter](glossary.md#chapter) takes the [units](glossary.md#unit) of the scan
`convert_init`, so it has one [job](glossary.md#job) for each unit. A step that works on each well has
this primary selection:

```json
{
  "from": [{"scan": "convert_init"}],
  "where": {"type": "equals", "attribute": "role", "value": "well"}
}
```

The same list `from` is in three places: in a selection, in a [relation](glossary.md#relation) of a `related`
selection and in the [predicate](glossary.md#predicate) `has_derived`. Only a selection takes the entry of the
dataset.

### The condition

The [list](glossary.md#list-of-a-scan) of the [scan](glossary.md#scan) `convert_init` holds the plate, the wells and the [units](glossary.md#unit). The
`where` of a [selection](glossary.md#selection) is a [condition](glossary.md#condition) that says which of these [nodes](glossary.md#node) the selection
selects. The example above selects only the wells.

A condition is a tree. A part of the tree has one of five forms:

| form | holds when |
| --- | --- |
| `{"all": [...]}` | every condition of the list holds |
| `{"any": [...]}` | at least one condition of the list holds |
| `{"not": {...}}` | the condition inside does not hold |
| `{"filter": "low_signal"}` | the condition of a [filter](glossary.md#filter) of the [workflow](workflow.md) holds |
| a [predicate](glossary.md#predicate) | see below |

A `where` can also be a list of conditions. Then every condition of the list must
hold, as for `all`. A selection with no `where` selects every node that its entries
give.

### The predicates

A [predicate](glossary.md#predicate) has one of three forms. The field `type` names the form.

| form | holds when |
| --- | --- |
| `exists` | the [attribute](glossary.md#attribute) is present |
| `equals` | the attribute has the value, or one of the values of a list |
| `has_derived` | a [job](glossary.md#job) created, from the [node](glossary.md#node), a node that `from` gives and for which `where` holds |

The predicates `exists` and `equals` read one attribute of the [node record](glossary.md#node-record):

- `type`, `name`, `role` and `path`. The predicate reads them on the node itself.
- `values.<key>`, a free value of the [Fractal trait](glossary.md#fractal-trait). The predicate reads it on the node,
  or on the nearest ancestor that has the key. So a predicate on an image can read a
  value of its well.

When the `value` of `equals` is a list, the predicate holds when the attribute has one of the values of the list.
So `equals` cannot compare a free value that is itself a list. The two predicates read
nothing along the [provenance](glossary.md#provenance): a label does not get a value of the image that it was
created from.

The predicate `has_derived` reads the nodes that a job created from the node. A job
created a node from another node when the provenance has the other node as an input,
primary or secondary. A [task](glossary.md#task) states a verdict about a node only with a new node, for
example a table with the free value `qc` (TD2). A later [step](glossary.md#step) takes or leaves the node
by that verdict. The `where` of `has_derived` is a [condition](glossary.md#condition) with `exists` and `equals`
only.

This [selection](glossary.md#selection) selects the images of the rows B and C, and one more image by its path.
It leaves the images that the step `check` did not pass:

```json
{
  "from": [{"step": "convert"}],
  "where": {
    "all": [
      {"type": "equals", "attribute": "role", "value": "image"},
      {"any": [
        {"type": "equals", "attribute": "values.row", "value": ["B", "C"]},
        {"type": "equals", "attribute": "path", "value": "plate/D4/0.zarr"}
      ]},
      {"not": {
        "type": "has_derived",
        "from": [{"step": "check", "output": "verdict"}],
        "where": {"type": "equals", "attribute": "values.qc", "value": "failed"}
      }}
    ]
  }
}
```

A [node argument](glossary.md#node-argument) of a [task definition](glossary.md#task-definition) also has a `where`, with `exists` and `equals`
only. See [task](task.md).

### The related selection

A primary [selection](glossary.md#selection) selects many [nodes](glossary.md#node), one for each [job](glossary.md#job). A secondary selection often
must select the one node that belongs to the primary node of the job. A `from`
selection cannot select this node, because a `from` selection does not read the primary
node of the job. A `related` selection can, because a `related` selection is a walk
from a node of the job.

A `related` selection has a list of [relations](glossary.md#relation), `related`, and can have an [anchor](glossary.md#anchor).

- The anchor is where the walk starts. With no anchor, the walk starts at the primary
  node of the job. An anchor can also be the name of another [secondary node argument](glossary.md#secondary-node-argument) of
  the [step](glossary.md#step). Then the [engine](glossary.md#engine) resolves that argument first, and the walk starts at its
  node.
- Each relation maps a set of nodes to a set of nodes.

| relation | returns |
| --- | --- |
| `sibling_of` | the other nodes with the same [parent](glossary.md#parent) |
| `descendant_of` | every node under the node, at every level |
| `ancestor_of` | every node above the node, at every level |
| `derived_from` | the nodes whose [provenance](glossary.md#provenance) has the node as an input, primary or secondary |

Each relation has `from` and can have `where`. The two fields limit the set that the
relation returns: a node stays when an entry of `from` gives it and the [condition](glossary.md#condition) holds.
The next relation starts from the nodes that stay. The selection selects the nodes that
stay after the last relation. Every relation names its steps, so a step of the [workflow](glossary.md#workflow)
depends only on steps that its selections name.

This selection selects the label that the step `segment` created from the image of the
job. The selection is the same in 0.5 and in [1.x](glossary.md#1x), because `derived_from` does not read
the tree:

```json
{
  "related": [
    {"type": "derived_from", "from": [{"step": "segment", "output": "label"}]}
  ]
}
```

A relation in the middle of a walk says which node the walk goes through. This selection
selects the table that the step `measure` created from the image with acquisition 0 in
the well of the job:

```json
{
  "related": [
    {
      "type": "sibling_of",
      "from": [{"step": "convert", "output": "image"}],
      "where": {"type": "equals", "attribute": "values.acquisition", "value": 0}
    },
    {"type": "derived_from", "from": [{"step": "measure"}]}
  ]
}
```

The step model refuses an anchor that is not a secondary of the step, and a cycle between
anchors.

### What a selection must select

- A [selection](glossary.md#selection) must select only [nodes](glossary.md#node) that the [node argument](glossary.md#node-argument) accepts. The [engine](glossary.md#engine) refuses
  the [job](glossary.md#job) when a selection selects another node, for example a plate for an argument that
  accepts an image. The engine does not drop the node.
- A primary selection can select no node. Then the [step](glossary.md#step) has no job, and this is not an
  error.
- A secondary selection for one node must select exactly one node for a job. When it
  selects two or more nodes, the engine refuses the job.
- A secondary selection for many nodes selects every node that it finds.
- A secondary selection can select no node. Then an optional node argument gets none, or
  an empty list. For a required node argument, the engine does not create the job. The
  [candidate](glossary.md#candidate) is a [blocked candidate](glossary.md#blocked-candidate).
- With an [anchor](glossary.md#anchor) that got no node, the selection selects no node. An anchor with many
  nodes starts the walk at every one of them.

The engine refuses one job and not the [run](glossary.md#run). The engine creates the other jobs of the
step. A blocked candidate and a [refused candidate](glossary.md#refused-candidate) are not errors of the run, and do not
make the run incomplete, see [run](run.md). A step can have thousands of jobs, and one node that is absent must
not stop the other jobs.

### The three answers

A [selection](glossary.md#selection) gives one of three answers for a [node](glossary.md#node): yes, no, or not final. A [final
answer](glossary.md#final-answer) is a yes or a no that no later [apply](glossary.md#apply) can change. A [job](glossary.md#job) that is not applied can
still create nodes and set free values. So an answer is not final in three cases, while
such a job is not applied:

- An entry gives the nodes of a [maybe output](glossary.md#maybe-output). The [task](glossary.md#task) gives the number of the nodes,
  and each name and each path, when it runs.
- An entry gives the nodes of a [step](glossary.md#step) whose task has `"other_outputs": true`. No [output](glossary.md#output)
  declares these nodes.
- A [predicate](glossary.md#predicate) reads a free value. A task sets the free values of a new node when it
  runs.

An [exact output](glossary.md#exact-output) is one node, and the [task definition](glossary.md#task-definition) states its type, its [role](glossary.md#role), its
name and its path. The [predictor](output.md) gives them before the job runs. So a
[condition](glossary.md#condition) that reads only these four [attributes](glossary.md#attribute) can have a final answer for the node of
an exact output before its job runs.

An entry of a [scan](glossary.md#scan) gives the nodes of the [list](glossary.md#list) of the scan. A [run](glossary.md#run) starts no [probe](glossary.md#probe), so
the list does not change in a run. The answer for a node of a scan waits only when a
predicate of the condition waits.

The [engine](glossary.md#engine) creates a job only when every answer of its selections is final. See
[run](run.md).

### The order of the steps

A [selection](glossary.md#selection) names only earlier [steps](glossary.md#step) of the [workflow](glossary.md#workflow): in the entries of a `from`
selection, of a [relation](glossary.md#relation) and of a `has_derived`. A [filter](glossary.md#filter) and a [source](glossary.md#source) that a selection
names follow the same rule. The workflow model refuses three ids:

- an id that no step has,
- the id of the step itself,
- the id of a later step.

A step depends on another step when one of its selections names that step.

A [scan](glossary.md#scan) has no place in the order. The workflow model refuses the id of a scan that the
workflow does not hold.

### The selection counts

A [user](glossary.md#user) who writes a [step](glossary.md#step) must see what its [selections](glossary.md#selection) select, before a [run](glossary.md#run) (U1). The
[engine](glossary.md#engine) returns the [selection counts](glossary.md#selection-counts) of a step, from the [workflow](glossary.md#workflow) and the [node records](glossary.md#node-record) as
they are now. The selection counts change nothing.

- For the primary selection, the selection counts hold the number of [candidates](glossary.md#candidate).
- For each secondary selection, the selection counts hold three numbers: the
  candidates that get no [node](glossary.md#node), one node, and two or more nodes.
- A `related` selection has these three numbers after each [relation](glossary.md#relation) of its walk.
- The field `final` is true when every answer of the selections of the step is final.
  When it is false, a later [apply](glossary.md#apply) can change a count.

```json
{
  "step": "measure",
  "primary": 3,
  "final": false,
  "secondary": {"label": [{"none": 2, "one": 1, "many": 0}]}
}
```

With the numbers after each relation, the user sees which relation of a walk returns too
many nodes, or none. A [node argument](glossary.md#node-argument) that takes one node needs one node for every
primary node. The selection counts are zero for a step that selects from a step with no
node. The [preview](glossary.md#preview) holds the state of each step, see [run](run.md).

## Examples

A test checks the [examples](glossary.md#examples) of this [chapter](glossary.md#chapter) against the `Step` model, the
`FromSelection` model, the `RelatedSelection` model and the `SelectionCounts` model.
Other tests check the tree of a [condition](glossary.md#condition), the entries of `from` and the order of the
[steps](glossary.md#step).

```
uv run pytest tests/test_documents.py tests/test_models.py
```
