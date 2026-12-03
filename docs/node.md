# Node

Each shape lives in one of four places. The place says where the shape exists.

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/node/common.py) | every version and the server | `NodeRef`, `ResolvedNodeRef`, `FractalTrait`, `Hash`, `Path` | |
| [`v0x.py`](../src/fractal_spec/models/node/v0x.py) | a 0.x disk only | `DatasetDocument0x`, `Dataset0x`, `Entry0x`, `Role0x` | [`dataset-0x`](../schemas/dataset-0x.schema.json) |
| [`v1x.py`](../src/fractal_spec/models/node/v1x.py) | a 1.x disk only | `CollectionDocument1x`, `Collection1x`, `Entry1x`, `NodeDocument1x`, `Node1x`, `Trait1x`, `FractalTrait1x`, `Extension1x`, `ExtensionSchema1x` | [`collection-1x`](../schemas/collection-1x.schema.json), [`node-1x`](../schemas/node-1x.schema.json), [`fractal-trait-1x`](../schemas/fractal-trait-1x.schema.json) |
| [`db.py`](../src/fractal_spec/models/node/db.py) | the server only | `NodeRecord`, `DatasetRecord` | [`node-record`](../schemas/node-record.schema.json), [`dataset-record`](../schemas/dataset-record.schema.json) |

The provenance and the job mark in a node record, `Provenance` and `JobMark`, are shapes
of the [changeset](changeset.md) chapter.

## Purpose

Fractal runs tasks that write OME-Zarr 0.5 or 1.x. The two versions store a dataset in
different ways. The framework describes both with one internal model, so that the server
has one shape for every version.

This chapter defines that model: the node, the node reference, the Fractal trait, the
hash and the records. This chapter also defines the document of the dataset in each version.

The implementer of the server uses the records. The implementer of a system task, of
the harness or of a task uses the documents on disk.

The 1.x shapes follow the revision of RFC-8, and the words of this page follow its
words where the two agree.

## Mechanism

The chapter has four parts: the node, the hash, the records in the database, and the
dataset on disk. Only the dataset on disk depends on the OME-Zarr version.

### The node

A dataset is a tree of nodes.

- A node has a type and a name. The types depend on the OME-Zarr version. See the two
  sections on the dataset on disk.
- A collection holds other nodes. In 1.x only a collection holds other nodes. In 0.5 a
  plate, a well and an image also hold other nodes.
- The dataset is a collection, in every version. The dataset lists the nodes at its
  root, as a plate lists its wells. The dataset is the only root: the dataset has no
  parent, and every other node has exactly one parent.
- A node reference names a node: the folder of its document and, for an inlined node, its
  id in that document. The folder is relative to the dataset, and the dataset is `.`. So
  the node records stay true when the user moves the dataset.
- An auxiliary node is a small JSON value, and has no folder. Its node reference is the
  folder of its parent and the id `<output>/<key>`. See [changeset](changeset.md).
- A resolved node reference is a node reference with the folder of the dataset and the
  two joined. Only the task input holds it. See [task](task.md).
- A trait states what a node is for. The Fractal trait is the one trait that the
  framework writes and reads. The Fractal trait holds the role of the node and free
  values, for example the row of a well.

### The hash

The hash is the identity of a node. The engine computes the hash from what created the
node, and not from the data of the node.

A hash is the SHA-256 of the canonical form of a JSON document, as 64 hex characters in
lower case. The canonical form is the form of RFC 8785: the keys are sorted, the text
has no white space, and a number has one form. For example, `1` and `1.0` give the same
text.

The dataset, a job and a node have a hash:

- **The dataset.** The dataset has no job. The hash of the dataset is the hash of
  `{"dataset":true,"scheme":1}`. Every dataset has this hash. The hashes of a dataset
  stay the same when a user moves or renames the dataset.
- **A job.** The hash of a job is the hash of its provenance. The provenance holds the
  task, the values of the parameters and the hash of each node of the job. See
  [changeset](changeset.md). The hash of a probe is the hash of the provenance of the
  probe.
- **A node.** The hash of a node is the hash of a document with three fields: `job`,
  `output` and `key`. `job` is the hash of the job that created the node. `output`
  is the name of the output in the task definition. `key` is the path key of the node.

- **A node of a scan.** The hash of a node that a probe returned is the hash of a
  document with the type, the role, the name, the path and the value of the node. The
  value is `null` for a node that is not an auxiliary node. The scan task and its
  parameters are not in this hash. See [scan](scan.md).

The path key is the path of the node, relative to the dataset, when the output
declares no path. For every other output, the path key is `null`.

`scheme` is the version of these rules. This specification defines the version `1`.

The provenance holds no id of a step. No record and no document stores the step of a
node. The engine computes the step of a node from the workflow.

This is the provenance of the job of `segment` for one image. The primary node is the
image, and `container` is the well of the image.

```json
{
  "scheme": 1,
  "task": {"package": "example-tasks", "name": "segment", "version": "1.0.0"},
  "parameters": {"label_name": "nuclei", "threshold": 0.5},
  "primary": {
    "name": "image",
    "node": "3369021edd6d2b9ae6e2df0c36874d0557aadcc8c378688cc8077f86901d5c76"
  },
  "secondary": {
    "container": "9917a9ae7b85a38edda16ce60781c2b5c1fcc3730bd68d632a4f5598cfe2e563"
  }
}
```

The hash of the job is
`4a8a615e920c0c49a59eaa9c3f1e30ce800ea9b974d831c1954a42d91fc26448`. The task declares
one output, `label`, with a path. The document of this node is:

```
{"job":"4a8a615e920c0c49a59eaa9c3f1e30ce800ea9b974d831c1954a42d91fc26448","key":null,"output":"label"}
```

The hash of the node is
`c100d623c54de1b3fbe8e9e365c00e58371c869be0841aa2dff7f6c5eeecd708`.

This is the document of a well of a scan:

```
{"node":{"name":"A1","path":"plate/A1","role":"well","type":"collection","value":null},"scheme":1}
```

The hash of the well is
`c35d71304455357df27fbe12e8d8dcb34e24b22b528ed38929bc4c413ac3bf05`.

### The records in the database

The server stores the records in its database. The records have the same shape for every
OME-Zarr version. The [apply](apply.md) creates the node record of each new node, and
the [sync](sync.md) returns the node records again from the disk.

- A node record is what the server knows about one node: the node reference, the type,
  the name, the parent, the Fractal trait, the hash, the output, the path key, the
  provenance and the job mark. The provenance and the job mark are empty only for the
  dataset. The output is also empty for a node that no output declares. The node
  record of an auxiliary node holds its value. A node record also holds the mark `foreign` and the state of the
  node: `data`, or `no_data` after a [clear](clear.md).
- A dataset record is what the server knows about one dataset: the name, the absolute
  folder and the OME-Zarr version. The name is unique in a database. Only the dataset
  record holds an absolute folder.

A record holds no OME-Zarr metadata. The metadata stays on disk, in the documents.

The disk is authoritative for the nodes. The node records can be built again from the
disk, and the disk is never built from the records. The user owns the disk, and the data
must be valid OME-Zarr without Fractal.

A node enters the database only through a job. Data that no job created can be on disk,
and such data has no node record.

### The dataset on disk, OME-Zarr 0.5

OME-Zarr 0.5 has no collection. Each kind of group has its own list: a plate lists its
wells, a well lists its images, and an image lists its labels. 0.5 defines no table.
The apply lists the tables of a node in a group `tables`, as 0.5 lists the labels of an
image. The internal model reads each of these groups as one node that holds other nodes.

```
on disk                        records
fractal_dataset.json           collection  .                  the dataset
plate.zarr/                    plate       plate.zarr         role: plate
  A/1/                         well        plate.zarr/A/1     role: well
    0/                         image       plate.zarr/A/1/0   role: image
```

- **The dataset.** 0.5 has no document for a dataset, so Fractal has its own:
  `fractal_dataset.json`. The [sync](sync.md) writes the document for a new dataset.
  The document follows the shape of a 1.x collection where 0.5 can, under the key
  `fractal`, and lists the nodes at the root. The document is not OME-Zarr, and a 0.5
  reader ignores it. Below the root, 0.5 retains its native lists.
- **The role.** A 0.5 node has one of five roles: `plate`, `well`, `image`, `label`,
  `table`. A node has no other role, because 0.5 lists each role in its own way and the
  apply must know every role.
- **The type.** The type of a 0.5 node is its role. 0.5 has no general collection, and a
  0.5 task requires a plate, a well or an image by name. Only the dataset has the type
  `collection`.
- **The image.** One folder is one node. The image holds its labels and its tables, as the
  0.5 group of an image does. So a node reference names one node, and one node has one
  Fractal block.
- **The traits.** 0.5 has no traits. The plate group and the well group retain their
  native 0.5 metadata. The Fractal trait of a 0.5 node is in the Fractal block of the
  node. See [changeset](changeset.md).
- **The id.** A 0.5 node has no id, so an entry has none. 0.5 inlines nothing, so only
  the node reference of an auxiliary node has an id.
- **The other 0.x versions.** The 0.x shapes are for 0.5. A later 0.x version can take
  them when it lists its nodes as 0.5 does. The specification does not cover 0.4.

### The dataset on disk, OME-Zarr 1.x

OME-Zarr 1.x has collections. Here a collection is a folder with a `collection.json` that
lists its nodes. Every node has an id, and the name of a node is optional. The types are
`collection` and `multiscale`, a URI names a custom type, and a node can have any type.

```
on disk                        records
collection.json                collection  .                  the dataset
plate/collection.json          collection  plate              role: plate
  A1/collection.json           collection  plate/A1           role: well
    0.zarr/                    multiscale  plate/A1/0.zarr    role: image
```

- **The dataset.** The dataset is a native `collection.json`. The framework adds no
  file.
- **The entry.** Every entry has the id of the node that it names and a path to its
  document: `{"type": "json", "format": "relative", "href": "plate/collection.json"}`.
- **The image.** An image is a `multiscale` and holds no node. A label of the image is
  one more node in a collection.
- **The document of a node that is not a collection.** It is the attributes of the Zarr
  group of the node, under the key `ome`. The shape allows other fields, because this
  specification does not describe the metadata of the type, for example the pyramid of a
  multiscale.
- **The traits.** A node has a list of traits, and each trait has a type. A plate is a
  collection with a `plate` trait, and a well is a collection with a `well` trait. Both
  traits are provisional.
- **The label.** No list links a label to its image. The provenance of the label names
  the hash of the image, and a `derived_from` selection finds the label. See
  [selection](selection.md).
- **The Fractal trait.** The role is free, and it is in the Fractal trait, which is one
  trait of the node. The type of the trait is a custom type, so the document names the
  Fractal extension. Only a document that holds a trait of Fractal names it.
  `FRACTAL_EXTENSION_1X` holds the id, the version and the three schemas of the extension.
- **The id.** A node reference can name an inlined node, with the path of the document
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

## Witness

[`mock/witnesses/node_05.py`](../mock/witnesses/node_05.py) and
[`mock/witnesses/node_1x.py`](../mock/witnesses/node_1x.py), one script for each
OME-Zarr version. The scripts write every document directly, because the mock has no
converter. Each node has the provenance and the job mark that a `convert` step would
leave. Each script computes the hash of the dataset, of the job and of each node. A test
computes the hashes of the example of this page again.

```
uv run python -m mock.witnesses.node_05
uv run python -m mock.witnesses.node_1x
```
