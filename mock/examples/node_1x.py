"""The example script of the node chapter, for OME-Zarr 1.x.

One dataset with a plate, a well and three images, and the records that describe
it. The script writes every document directly on disk, as a probe of a scan
``import`` and its apply leave it. The id of a node is its name here, which RFC-8 advises against. See
``docs/node.md``.

    uv run python -m mock.examples.node_1x
"""

import hashlib
import json
import shutil
from pathlib import Path

from fractal_spec.models.changeset.common import JobMark, ProbeProvenance
from fractal_spec.models.node.common import FractalTrait, NodeRef
from fractal_spec.models.node.db import DatasetRecord, NodeRecord

OUT = Path(__file__).parent / "out" / "node_1x"


def build(root: str) -> tuple[DatasetRecord, list[NodeRecord]]:
    """Write the dataset in ``root``. Return the dataset record and the node
    records: six records, for six folders."""
    folder = Path(root)

    # A document that has a Fractal trait names the Fractal extension, because
    # the type of the trait is a custom type.
    extension = {
        "id": "https://fractal.example.org/v3/",
        "version": "1.0",
        "name": "Fractal",
        "schemas": [
            {
                "type": "jsonschema",
                "url": "https://fractal.example.org/v3/fractal-trait-1x.schema.json",
            },
            {
                "type": "jsonschema",
                "url": "https://fractal.example.org/v3/provenance-trait-1x.schema.json",
            },
            {
                "type": "jsonschema",
                "url": "https://fractal.example.org/v3/job-mark-trait-1x.schema.json",
            },
        ],
    }

    # The hash. The canonical form of a document is RFC 8785. For the values of
    # this script, ``json.dumps`` with sorted keys and no white space writes the
    # same text.
    # a. The dataset has no job. Its hash is the hash of one fixed document.
    text = json.dumps({"dataset": True, "scheme": 1}, sort_keys=True, separators=(",", ":"))
    dataset_hash = hashlib.sha256(text.encode()).hexdigest()

    # b. The provenance that a probe of a scan ``import`` leaves on each node.
    #    It names the scan, and no node: a scan task takes no node.
    provenance = {
        "scheme": 1,
        "scan": "import",
        "task": {"package": "example-tasks", "name": "import", "version": "1.0.0"},
        "parameters": {},
    }

    # c. The hash of each node. A node of a scan takes its hash from the node:
    #    its type, its role, its name, its path and no value. No output of
    #    ``import`` declares a path, so the key is the path.
    made = {}
    for output, type_, name, path in [
        ("plate", "collection", "plate", "plate"),
        ("well", "collection", "A1", "plate/A1"),
        ("image", "multiscale", "0", "plate/A1/0.zarr"),
        ("image", "multiscale", "1", "plate/A1/1.zarr"),
        ("image", "multiscale", "2", "plate/A1/2.zarr"),
    ]:
        node = {"type": type_, "role": output, "name": name, "path": path, "value": None}
        text = json.dumps({"scheme": 1, "node": node}, sort_keys=True, separators=(",", ":"))
        made[path] = {
            "hash": hashlib.sha256(text.encode()).hexdigest(),
            "output": output,
            "key": path,
        }
    # The job mark that the probe leaves: the id of its scan request and its id.
    job_mark = {
        "run": "0b0d3f6e-5a57-4a7c-9d53-0d6d2b1c8a11",
        "job": "6f1c2a9e-3b0f-4a43-8c5e-2f7d9e4b1c02",
    }

    # 1. The dataset is a native collection. It lists the plate. One kind of
    #    list for every node: an entry in the collection that holds it.
    dataset_document = {
        "ome": {
            "version": "1.0",
            "type": "collection",
            "id": "dataset",
            "name": "dataset",
            "nodes": [
                {
                    "type": "collection",
                    "id": "plate",
                    "name": "plate",
                    "path": {
                        "type": "json",
                        "format": "relative",
                        "href": "plate/collection.json",
                    },
                }
            ],
        }
    }
    folder.mkdir(parents=True)
    (folder / "collection.json").write_text(json.dumps(dataset_document, indent=2) + "\n")

    # 2. The plate is a collection with a ``plate`` trait and a Fractal trait.
    #    It lists the well. Each node has the provenance trait: its hash, its
    #    output, its key and the provenance.
    plate_document = {
        "ome": {
            "version": "1.0",
            "type": "collection",
            "id": "plate",
            "name": "plate",
            "extensionManifest": [extension],
            "traits": [
                {"type": "plate", "rows": [{"name": "A"}], "columns": [{"name": "1"}]},
                {"type": "https://fractal.example.org/v3/trait", "role": "plate", "values": {}},
                {
                    "type": "https://fractal.example.org/v3/provenance",
                    **made["plate"],
                    "provenance": provenance,
                },
                {"type": "https://fractal.example.org/v3/job-mark", **job_mark},
            ],
            "nodes": [
                {
                    "type": "collection",
                    "id": "A1",
                    "name": "A1",
                    "path": {"type": "json", "format": "relative", "href": "A1/collection.json"},
                }
            ],
        }
    }
    (folder / "plate").mkdir()
    (folder / "plate/collection.json").write_text(json.dumps(plate_document, indent=2) + "\n")

    # 3. The well is a collection with a ``well`` trait and a Fractal trait.
    #    It lists the three images.
    well_document = {
        "ome": {
            "version": "1.0",
            "type": "collection",
            "id": "A1",
            "name": "A1",
            "extensionManifest": [extension],
            "traits": [
                {"type": "well", "row_index": 0, "column_index": 0},
                {
                    "type": "https://fractal.example.org/v3/trait",
                    "role": "well",
                    "values": {"row": "A", "column": "1"},
                },
                {
                    "type": "https://fractal.example.org/v3/provenance",
                    **made["plate/A1"],
                    "provenance": provenance,
                },
                {"type": "https://fractal.example.org/v3/job-mark", **job_mark},
            ],
            "nodes": [
                {
                    "type": "multiscale",
                    "id": name,
                    "name": name,
                    "path": {"type": "zarr", "format": "relative", "href": f"{name}.zarr"},
                }
                for name in ["0", "1", "2"]
            ],
        }
    }
    (folder / "plate/A1").mkdir()
    (folder / "plate/A1/collection.json").write_text(json.dumps(well_document, indent=2) + "\n")

    # 4. The three images of the well. An image is a multiscale. It holds no
    #    node.
    for name in ["0", "1", "2"]:
        image_document = {
            "zarr_format": 3,
            "node_type": "group",
            "attributes": {
                "ome": {
                    "version": "1.0",
                    "type": "multiscale",
                    "id": name,
                    "name": name,
                    "extensionManifest": [extension],
                    "traits": [
                        {
                            "type": "https://fractal.example.org/v3/trait",
                            "role": "image",
                            "values": {},
                        },
                        {
                            "type": "https://fractal.example.org/v3/provenance",
                            **made[f"plate/A1/{name}.zarr"],
                            "provenance": provenance,
                        },
                        {"type": "https://fractal.example.org/v3/job-mark", **job_mark},
                    ],
                }
            },
        }
        (folder / f"plate/A1/{name}.zarr").mkdir()
        (folder / f"plate/A1/{name}.zarr/zarr.json").write_text(
            json.dumps(image_document, indent=2) + "\n"
        )

    # 5. The records. Only the dataset record has an absolute folder. The
    #    records have the same shape as the 0.5 records.
    dataset = DatasetRecord(name="dataset", folder=root, ome_zarr_version="1.0")
    records = [
        NodeRecord(path=".", type="collection", name="dataset", hash=dataset_hash),
        NodeRecord(
            path="plate",
            type="collection",
            name="plate",
            parent=NodeRef(path="."),
            fractal=FractalTrait(role="plate"),
            **made["plate"],
            provenance=ProbeProvenance.model_validate(provenance),
            job_mark=JobMark.model_validate(job_mark),
        ),
        NodeRecord(
            path="plate/A1",
            type="collection",
            name="A1",
            parent=NodeRef(path="plate"),
            fractal=FractalTrait(role="well", values={"row": "A", "column": "1"}),
            **made["plate/A1"],
            provenance=ProbeProvenance.model_validate(provenance),
            job_mark=JobMark.model_validate(job_mark),
        ),
        *[
            NodeRecord(
                path=f"plate/A1/{name}.zarr",
                type="multiscale",
                name=name,
                parent=NodeRef(path="plate/A1"),
                fractal=FractalTrait(role="image"),
                **made[f"plate/A1/{name}.zarr"],
                provenance=ProbeProvenance.model_validate(provenance),
                job_mark=JobMark.model_validate(job_mark),
            )
            for name in ["0", "1", "2"]
        ],
    ]
    return dataset, records


if __name__ == "__main__":
    shutil.rmtree(OUT, ignore_errors=True)
    dataset, records = build(str(OUT))
    print(
        f"dataset record: {dataset.name}, OME-Zarr {dataset.ome_zarr_version}, in {dataset.folder}"
    )
    print("documents on disk:")
    for file in sorted(OUT.rglob("*.json")):
        print(f"  {file.relative_to(OUT)}")
    print("node records:")
    for record in records:
        print(
            f"  {record.type:11} {record.path:18} role: {record.fractal.role or '-':6} hash: {record.hash[:12]}"
        )
