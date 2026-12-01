# Node

Each shape lives in one of four places. The place says where the shape exists.

| module | where the shape exists | shapes | schema |
| --- | --- | --- | --- |
| [`common.py`](../src/fractal_spec/models/node/common.py) | every version and the server | `NodeRef`, `ResolvedNodeRef`, `FractalTrait`, `Kept`, `Path` | |
| [`v0x.py`](../src/fractal_spec/models/node/v0x.py) | a 0.x disk only | `DatasetDocument0x`, `Dataset0x`, `Entry0x`, `Role0x` | [`dataset-0x`](../schemas/dataset-0x.schema.json) |
| [`v1x.py`](../src/fractal_spec/models/node/v1x.py) | a 1.x disk only | `CollectionDocument1x`, `Collection1x`, `Entry1x`, `NodeDocument1x`, `Node1x`, `Trait1x`, `FractalTrait1x`, `KeptTrait1x`, `Extension1x`, `ExtensionSchema1x` | [`collection-1x`](../schemas/collection-1x.schema.json), [`node-1x`](../schemas/node-1x.schema.json), [`fractal-trait-1x`](../schemas/fractal-trait-1x.schema.json), [`kept-trait-1x`](../schemas/kept-trait-1x.schema.json) |
| [`db.py`](../src/fractal_spec/models/node/db.py) | the server only | `NodeRecord`, `DatasetRecord` | [`node-record`](../schemas/node-record.schema.json), [`dataset-record`](../schemas/dataset-record.schema.json) |

The provenance and the job mark in a node record, `Provenance` and `JobMark`, are shapes
of the [changeset](changeset.md) chapter.

## Purpose

Fractal runs tasks that write OME-Zarr 0.5 or 1.x. The two versions store a dataset in
different ways. The framework describes both with one internal model, so that the server
has one shape for every version.

This chapter defines that model: the node, the node reference, the Fractal trait and the
records. This chapter also defines the document of the dataset in each version.

The implementer of the server uses the records. The implementer of a system task, of
the harness or of a task uses the documents on disk.

The 1.x shapes follow the revision of RFC-8, and the words of this page follow its
words where the two agree.

## Mechanism

The chapter has three parts: the node, the records in the database, and the dataset on
disk. Only the dataset on disk depends on the OME-Zarr version.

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
- A resolved node reference is a node reference with the folder of the dataset and the
  two joined. Only the task input holds it. See [task](task.md).
- A trait states what a node is for. The Fractal trait is the one trait that the
  framework writes and reads. The Fractal trait holds the role of the node and free
  values, for example the row of a well.

### The records in the database

The server stores the records in its database. The records have the same shape for every
OME-Zarr version. The [apply](apply.md) creates the node record of each new node, and
the [sync](sync.md) returns the node records again from the disk.

- A node record is what the server knows about one node: the node reference, the type,
  the name, the parent, the Fractal trait, the provenance, the job mark and the kept
  mark. The provenance and the job mark are empty only for the dataset. A node record
  also says if the node is a buried node, see [bury](bury.md).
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
- **The id.** A 0.5 node has no id, so an entry has none. 0.5 inlines nothing, so the id
  of a node reference is always empty.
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
  the image, and a `derived_from` selection finds the label. See
  [selection](selection.md).
- **The Fractal trait.** The role is free, and it is in the Fractal trait, which is one
  trait of the node. The type of the trait is a custom type, so the document names the
  Fractal extension. Only a document that holds a trait of Fractal names it.
  `FRACTAL_EXTENSION_1X` holds the id, the version and the four schemas of the extension.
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
        "id": "https://fractal.design/v3/",
        "version": "1.0",
        "name": "Fractal",
        "schemas": [
          {"type": "jsonschema", "url": "https://fractal.design/v3/fractal-trait-1x.schema.json"},
          {"type": "jsonschema", "url": "https://fractal.design/v3/provenance-trait-1x.schema.json"},
          {"type": "jsonschema", "url": "https://fractal.design/v3/job-mark-trait-1x.schema.json"},
          {"type": "jsonschema", "url": "https://fractal.design/v3/kept-trait-1x.schema.json"}
        ]
      }
    ],
    "traits": [
      {"type": "https://fractal.design/v3/trait", "role": "image", "values": {}}
    ]
  }
}
```

### The kept node

A user can keep a node. The user writes a kept mark on the node, with a reason in
free text. A run does not delete a kept node. A kept node retains its provenance. The
[run](run.md) chapter says which jobs a kept node freezes.

In 0.5 the kept mark is the key `kept` in the Fractal block of the node, beside the
provenance: `"kept": {"reason": "corrected by hand"}`.

In 1.x the kept mark is one trait of the node, beside the Fractal trait:

```json
{"type": "https://fractal.design/v3/kept", "reason": "corrected by hand"}
```

The node record holds the kept mark. A task does not write a kept mark.

A user keeps a node through the server. The server opens no file, so the server starts
the keep. The keep is a system task that writes the kept mark in the document of a node, or
removes it. Then the server writes the kept mark in the node record. The server refuses
the keep while a run record of the dataset is `active`. A user can also write the
kept mark directly on disk, see [delete](delete.md).

## Witness

[`mock/witnesses/node_05.py`](../mock/witnesses/node_05.py) and
[`mock/witnesses/node_1x.py`](../mock/witnesses/node_1x.py), one script for each
OME-Zarr version. The scripts write every document directly, because the mock has no
converter. Each node has the provenance and the job mark that a `convert` step would
leave. A test checks the example of the kept mark against its model.

```
uv run python -m mock.witnesses.node_05
uv run python -m mock.witnesses.node_1x
```
