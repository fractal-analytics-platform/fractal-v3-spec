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
- **Server**: the service of Fractal. The server keeps the database and holds no logic of a run. The
  specification does not describe the rest of the server yet.
- **Database**: where the server keeps the records.
- **Record**: what the server keeps in the database. A record is a node record or a
  dataset record.
- **Node record**: the record of one node.
- **Dataset record**: the record of one dataset: its name, its absolute folder and its
  OME-Zarr version.
- **0.x**: an OME-Zarr version before 1.0. Today the specification covers 0.5.
- **1.x**: OME-Zarr with collections, as the revision of RFC-8 defines them. The models
  name the version `1.0`.
