# Node

Each shape lives in one of four places. The place says where the shape exists.

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/node/common.py) | every version and the server | `NodeRef`, `ResolvedNodeRef`, `FractalTrait`, `Hash`, `Path` | |
| [`v0x.py`](../src/fractal_spec/models/node/v0x.py) | a 0.x disk only | `DatasetDocument0x`, `Dataset0x`, `Entry0x`, `Role0x` | [`dataset-0x`](../schemas/dataset-0x.schema.json) |
| [`v1x.py`](../src/fractal_spec/models/node/v1x.py) | a 1.x disk only | `CollectionDocument1x`, `Collection1x`, `Entry1x`, `NodeDocument1x`, `Node1x`, `Trait1x`, `FractalTrait1x`, `Extension1x`, `ExtensionSchema1x` | [`collection-1x`](../schemas/collection-1x.schema.json), [`node-1x`](../schemas/node-1x.schema.json), [`fractal-trait-1x`](../schemas/fractal-trait-1x.schema.json) |
| [`db.py`](../src/fractal_spec/models/node/db.py) | the server only | `NodeRecord`, `DatasetRecord` | [`node-record`](../schemas/node-record.schema.json), [`dataset-record`](../schemas/dataset-record.schema.json) |

The [provenance](glossary.md#provenance) and the [job mark](glossary.md#job-mark) in a [node record](glossary.md#node-record), `Provenance` and `JobMark`, are shapes
of the [changeset](changeset.md) [chapter](glossary.md#chapter).

## Purpose

Fractal runs [tasks](glossary.md#task) that write OME-Zarr 0.5 or [1.x](glossary.md#1x). The two versions store a [dataset](glossary.md#dataset) in
different ways. The [framework](glossary.md#framework) describes both with one internal model, so that the [server](glossary.md#server)
has one shape for every version.

This [chapter](glossary.md#chapter) defines that model: the [node](glossary.md#node), the [node reference](glossary.md#node-reference), the [Fractal trait](glossary.md#fractal-trait), the
[hash](glossary.md#hash) and the [records](glossary.md#record). This chapter also defines the [document](glossary.md#document) of the dataset in each version.

The implementer of the server uses the records. The implementer of a [system task](glossary.md#system-task), of
the [harness](glossary.md#harness) or of a task uses the documents on disk.

The 1.x shapes follow the revision of RFC-8, and the words of this page follow its
words where the two agree.

## Mechanism

The [chapter](glossary.md#chapter) has four parts: the [node](glossary.md#node), the [hash](glossary.md#hash), the [records](glossary.md#record) in the [database](glossary.md#database), and the
[dataset](glossary.md#dataset) on disk. Only the dataset on disk depends on the OME-Zarr version.

### The node

A [dataset](glossary.md#dataset) is a tree of [nodes](glossary.md#node).

- A node has a type and a name. The types depend on the OME-Zarr version. See the two
  sections on the dataset on disk.
- A [collection](glossary.md#collection) holds other nodes. In [1.x](glossary.md#1x) only a collection holds other nodes. In 0.5 a
  plate, a well and an image also hold other nodes.
- The dataset is a collection, in every version. The dataset [lists](glossary.md#list) the nodes at its
  root, as a plate lists its wells. The dataset is the only root: the dataset has no
  [parent](glossary.md#parent), and every other node has exactly one parent.
- A [node reference](glossary.md#node-reference) names a node: the folder of its [document](glossary.md#document) and, for an [inlined node](glossary.md#inlined-node), its
  id in that document. The folder is relative to the dataset, and the dataset is `.`. So
  the [node records](glossary.md#node-record) stay true when the [user](glossary.md#user) moves the dataset.
- An [auxiliary node](glossary.md#auxiliary-node) is a small JSON value, and has no folder. It has the type
  `auxiliary` in every version. No document lists it, so its parent can be any node, for
  example an image. Its node reference is the folder of its parent and the id
  `<output>/<key>`. See [changeset](changeset.md).
- A [resolved node reference](glossary.md#resolved-node-reference) is a node reference with the folder of the dataset and the
  two joined. Only the [task input](glossary.md#task-input) holds it. See [task](task.md).
- A [trait](glossary.md#trait) states what a node is for. The [Fractal trait](glossary.md#fractal-trait) is the one trait that the
  [framework](glossary.md#framework) writes and reads. The Fractal trait holds the [role](glossary.md#role) of the node and free
  values, for example the row of a well.

### The hash

The [hash](glossary.md#hash) is the identity of a [node](glossary.md#node). The [engine](glossary.md#engine) computes the hash from what created the
node, and not from the data of the node.

A hash is the SHA-256 of the canonical form of a JSON [document](glossary.md#document), as 64 hex characters in
lower case. The canonical form is the form of RFC 8785: the keys are sorted, the text
has no white space, and a number has one form. For example, `1` and `1.0` give the same
text.

The [dataset](glossary.md#dataset), a [job](glossary.md#job) and a node have a hash:

- **The dataset.** The dataset has no job. The hash of the dataset is the hash of
  `{"dataset":true,"scheme":1}`. Every dataset has this hash. The hashes of a dataset
  stay the same when a [user](glossary.md#user) moves or renames the dataset.
- **A job.** The hash of a job is the hash of its [provenance](glossary.md#provenance), without the fields
  `path` and `id` of each node. The provenance holds the [task](glossary.md#task), the values of the
  [parameters](glossary.md#parameter) and the hash of each node of the job. See [changeset](changeset.md). The hash of
  a [probe](glossary.md#probe) is the hash of the provenance of the probe.
- **A node.** The hash of a node is the hash of a document with three fields: `job`,
  `output` and `key`. `job` is the hash of the job that created the node. `output`
  is the name of the [output](glossary.md#output) in the [task definition](glossary.md#task-definition). `key` is the [path key](glossary.md#path-key) of the node.

- **A node of a scan.** The hash of a node that a probe returned is the hash of a
  document with the type, the [role](glossary.md#role), the name, the path and the value of the node. The
  value is `null` for a node that is not an [auxiliary node](glossary.md#auxiliary-node). The [scan task](glossary.md#scan-task) and its
  parameters are not in this hash. See [scan](scan.md).

The hashes are a chain. The hash of a job holds the hash of each node of the job. The
hash of a node of a job holds the hash of the job.

```mermaid
flowchart TD
    U["a unit, a node of a scan<br/>type, role, name, path, value"]
    JC["the job of convert<br/>task, parameters, hash of each node of the job"]
    I["an image<br/>hash of the job, output, path key"]
    JS["the job of segment<br/>task, parameters, hash of each node of the job"]
    L["a label<br/>hash of the job, output, path key"]
    U --> JC --> I --> JS --> L
```

A user changes a parameter of `convert`. Then the hash of each job of `convert`
changes. The hash of each image, of each job of `segment` and of each label changes
too.

The path key is the path of the node, relative to the dataset, when the output
declares no path. For every other output, the path key is `null`. The path key of an
auxiliary node is the folder of its parent with its id, for example
`plate/A1/0.zarr/region/t0`.

`scheme` is the version of these rules. This specification defines the version `1`.

The provenance holds no id of a [step](glossary.md#step). No [record](glossary.md#record) and no document stores the step of a
node. The engine computes the step of a node from the [workflow](glossary.md#workflow).

This is the provenance of the job of `segment` for one image. The primary node is the
image, and `container` is the well of the image.

```json
{
  "scheme": 1,
  "task": {"package": "example-tasks", "name": "segment", "version": "1.0.0"},
  "parameters": {"label_name": "nuclei", "threshold": 0.5},
  "primary": {
    "name": "image",
    "node": "3369021edd6d2b9ae6e2df0c36874d0557aadcc8c378688cc8077f86901d5c76",
    "path": "plate/A1/0.zarr"
  },
  "secondary": {
    "container": {
      "node": "9917a9ae7b85a38edda16ce60781c2b5c1fcc3730bd68d632a4f5598cfe2e563",
      "path": "plate/A1"
    }
  }
}
```

The two fields `path` are not in the hash. The hash of the job is
`540e9f0a3ea937173eae79751fe8e564bdfb057c6bbfb4e90d2ec35a1a58309d`. The task declares
one output, `label`, with a path. The document of this node is:

```
{"job":"540e9f0a3ea937173eae79751fe8e564bdfb057c6bbfb4e90d2ec35a1a58309d","key":null,"output":"label"}
```

The hash of the node is
`ee4848049690995f461ed21488ba7b74c4917d69bd024bc4679d2737431a1912`.

This is the document of a well of a [scan](glossary.md#scan):

```
{"node":{"name":"A1","path":"plate/A1","role":"well","type":"collection","value":null},"scheme":1}
```

The hash of the well is
`c35d71304455357df27fbe12e8d8dcb34e24b22b528ed38929bc4c413ac3bf05`.

### The records in the database

The [server](glossary.md#server) stores the [records](glossary.md#record) in its [database](glossary.md#database). The records have the same shape for every
OME-Zarr version. The [apply](apply.md) creates the [node record](glossary.md#node-record) of each new [node](glossary.md#node), and
the [sync](sync.md) returns the node records again from the disk.

- A node record is what the server knows about one node: the [node reference](glossary.md#node-reference), the type,
  the name, the [parent](glossary.md#parent), the [Fractal trait](glossary.md#fractal-trait), the [hash](glossary.md#hash), the [output](glossary.md#output), the [path key](glossary.md#path-key), the
  [provenance](glossary.md#provenance) and the [job mark](glossary.md#job-mark). The provenance and the job mark are empty only for the
  [dataset](glossary.md#dataset). The output is also empty for a node that no output declares. The node
  record of an [auxiliary node](glossary.md#auxiliary-node) holds its value. A node record also holds the mark `foreign` and the state of the
  node: `data`, or `no_data` after a [clear](clear.md).
- A [dataset record](glossary.md#dataset-record) is what the server knows about one dataset: the name, the absolute
  folder and the OME-Zarr version. The name is unique in a database. Only the dataset
  record holds an absolute folder.

A record holds no OME-Zarr metadata. The metadata stays on disk, in the [documents](glossary.md#document).

The disk is authoritative for the nodes. The node records can be built again from the
disk, and the disk is never built from the records. The [user](glossary.md#user) owns the disk, and the data
must be valid OME-Zarr without Fractal.

A node enters the database only through a [job](glossary.md#job). Data that no job created can be on disk,
and such data has no node record.

### The dataset on disk, OME-Zarr 0.5

OME-Zarr 0.5 has no [collection](glossary.md#collection). Each kind of group has its own [list](glossary.md#list): a plate lists its
wells, a well lists its images, and an image lists its labels. 0.5 defines no table.
The [apply](glossary.md#apply) lists the tables of a [node](glossary.md#node) in a group `tables`, as 0.5 lists the labels of an
image. The internal model reads each of these groups as one node that holds other nodes.

```
on disk                        records
fractal_dataset.json           collection  .                  the dataset
plate.zarr/                    plate       plate.zarr         role: plate
  A/1/                         well        plate.zarr/A/1     role: well
    0/                         image       plate.zarr/A/1/0   role: image
```

- **The dataset.** 0.5 has no [document](glossary.md#document) for a [dataset](glossary.md#dataset), so Fractal has its own:
  `fractal_dataset.json`. The [sync](sync.md) writes the document for a new dataset.
  The document follows the shape of a [1.x](glossary.md#1x) collection where 0.5 can, under the key
  `fractal`, and lists the nodes at the root. The document is not OME-Zarr, and a 0.5
  reader ignores it. Below the root, 0.5 retains its native lists.
- **The role.** A 0.5 node with a folder has one of five [roles](glossary.md#role): `plate`, `well`, `image`,
  `label`, `table`. Such a node has no other role, because 0.5 lists each role in its own
  way and the apply must know every role. The role of an auxiliary node is free, as in
  1.x.
- **The type.** The type of a 0.5 node with a folder is its role. 0.5 has no general collection, and a
  0.5 [task](glossary.md#task) requires a plate, a well or an image by name. Only the dataset has the type
  `collection`.
- **The image.** One folder is one node. The image holds its labels and its tables, as the
  0.5 group of an image does. So a [node reference](glossary.md#node-reference) names one node, and one node has one
  [Fractal block](glossary.md#fractal-block).
- **The traits.** 0.5 has no [traits](glossary.md#trait). The plate group and the well group retain their
  native 0.5 metadata. The [Fractal trait](glossary.md#fractal-trait) of a 0.5 node is in the Fractal block of the
  node. See [changeset](changeset.md).
- **The id.** A 0.5 node has no id, so an [entry](glossary.md#entry) has none. 0.5 inlines nothing, so only
  the node reference of an [auxiliary node](glossary.md#auxiliary-node) has an id.
- **The other 0.x versions.** The [0.x](glossary.md#0x) shapes are for 0.5. A later 0.x version can take
  them when it lists its nodes as 0.5 does. The specification does not cover 0.4.

### The dataset on disk, OME-Zarr 1.x

OME-Zarr [1.x](glossary.md#1x) has [collections](glossary.md#collection). Here a collection is a folder with a `collection.json` that
[lists](glossary.md#list) its [nodes](glossary.md#node). Every node has an id, and the name of a node is optional. The types are
`collection` and `multiscale`, a URI names a custom type, and a node can have any type.

```
on disk                        records
collection.json                collection  .                  the dataset
plate/collection.json          collection  plate              role: plate
  A1/collection.json           collection  plate/A1           role: well
    0.zarr/                    multiscale  plate/A1/0.zarr    role: image
```

- **The dataset.** The [dataset](glossary.md#dataset) is a native `collection.json`. The [framework](glossary.md#framework) adds no
  file.
- **The entry.** Every [entry](glossary.md#entry) has the id of the node that it names and a [path](glossary.md#path) to its
  [document](glossary.md#document): `{"type": "json", "format": "relative", "href": "plate/collection.json"}`.
- **The image.** An image is a `multiscale` and holds no node. A label of the image is
  one more node in a collection.
- **The document of a node that is not a collection.** It is the attributes of the Zarr
  group of the node, under the key `ome`. The shape allows other fields, because this
  specification does not describe the metadata of the type, for example the pyramid of a
  multiscale.
- **The traits.** A node has a list of [traits](glossary.md#trait), and each trait has a type. A plate is a
  collection with a `plate` trait, and a well is a collection with a `well` trait. Both
  traits are provisional.
- **The label.** No list links a label to its image. The [provenance](glossary.md#provenance) of the label names
  the [hash](glossary.md#hash) of the image, and a `derived_from` [selection](glossary.md#selection) finds the label. See
  [selection](selection.md).
- **The Fractal trait.** The [role](glossary.md#role) is free, and it is in the [Fractal trait](glossary.md#fractal-trait), which is one
  trait of the node. The type of the trait is a custom type, so the document names the
  Fractal [extension](glossary.md#extension). Only a document that holds a trait of Fractal names it.
  `FRACTAL_EXTENSION_1X` holds the id, the version and the three schemas of the extension.
- **The id.** A [node reference](glossary.md#node-reference) can name an [inlined node](glossary.md#inlined-node), with the path of the document
  and the id of the node. The framework writes no inlined node.

This is the document of the image, the attributes of `plate/A1/0.zarr/zarr.json`:

```json
{
  "ome": {
    "version": "1.0",
    "type": "multiscale",
    "id": "0",
    "name": "0",
    "extensionManifest": [
      {
        "id": "https://fractal.example.org/v3/",
        "version": "1.0",
        "name": "Fractal",
        "schemas": [
          {"type": "jsonschema", "url": "https://fractal.example.org/v3/fractal-trait-1x.schema.json"},
          {"type": "jsonschema", "url": "https://fractal.example.org/v3/provenance-trait-1x.schema.json"},
          {"type": "jsonschema", "url": "https://fractal.example.org/v3/job-mark-trait-1x.schema.json"}
        ]
      }
    ],
    "traits": [
      {"type": "https://fractal.example.org/v3/trait", "role": "image", "values": {}}
    ]
  }
}
```

## Examples

[`mock/examples/node_05.py`](../mock/examples/node_05.py) and
[`mock/examples/node_1x.py`](../mock/examples/node_1x.py), one script for each
OME-Zarr version. The scripts write every [document](glossary.md#document) directly, because the mock has no
[converter](glossary.md#converter). Each [node](glossary.md#node) has the [provenance](glossary.md#provenance) and the [job mark](glossary.md#job-mark) that a [probe](glossary.md#probe) of a [scan](glossary.md#scan)
`import` leaves. Each script computes the [hash](glossary.md#hash) of the [dataset](glossary.md#dataset) and of each node. A test
computes the hashes of the example of this page again.

```
uv run python -m mock.examples.node_05
uv run python -m mock.examples.node_1x
```
