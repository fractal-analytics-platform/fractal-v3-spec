"""The witness of the node chapter, for OME-Zarr 0.5.

One dataset with a plate, a well and three images, and the records that describe
it. The script writes every document directly on disk, as if a converter and the apply
had run. See ``docs/node.md``.

    uv run python -m mock.witnesses.node_05
"""

import hashlib
import json
import shutil
from pathlib import Path

from fractal_spec.models.changeset.common import JobMark, Provenance
from fractal_spec.models.node.common import FractalTrait, NodeRef
from fractal_spec.models.node.db import DatasetRecord, NodeRecord

OUT = Path(__file__).parent / "out" / "node_05"


def build(root: str) -> tuple[DatasetRecord, list[NodeRecord]]:
    """Write the dataset in ``root``. Return the dataset record and the node
    records: six records, for six folders."""
    folder = Path(root)

    # The hash. The canonical form of a document is RFC 8785. For the values of
    # this witness, ``json.dumps`` with sorted keys and no white space writes the
    # same text.
    # a. The dataset has no job. Its hash is the hash of one fixed document.
    text = json.dumps({"dataset": True, "scheme": 1}, sort_keys=True, separators=(",", ":"))
    dataset_hash = hashlib.sha256(text.encode()).hexdigest()

    # b. The provenance that a ``convert`` step would leave on each node. Its
    #    primary node is the dataset, named by its hash. The hash of the job is
    #    the hash of the provenance.
    provenance = {
        "scheme": 1,
        "task": {"package": "example-tasks", "name": "convert", "version": "1.0.0"},
        "parameters": {},
        "primary": {"name": "dataset", "node": dataset_hash},
        "secondary": {},
    }
    text = json.dumps(provenance, sort_keys=True, separators=(",", ":"))
    job_hash = hashlib.sha256(text.encode()).hexdigest()

    # c. The hash of each node: the hash of the job, the promise and the key.
    #    No promise of ``convert`` declares a path, so the key is the path.
    made = {}
    for promise, path in [
        ("plate", "plate.zarr"),
        ("well", "plate.zarr/A/1"),
        ("image", "plate.zarr/A/1/0"),
        ("image", "plate.zarr/A/1/1"),
        ("image", "plate.zarr/A/1/2"),
    ]:
        node = {"job": job_hash, "promise": promise, "key": path}
        text = json.dumps(node, sort_keys=True, separators=(",", ":"))
        made[path] = {
            "hash": hashlib.sha256(text.encode()).hexdigest(),
            "promise": promise,
            "key": path,
        }
    # The job mark that the same job would leave: the id of its run and its id.
    job_mark = {
        "run": "0b0d3f6e-5a57-4a7c-9d53-0d6d2b1c8a11",
        "job": "6f1c2a9e-3b0f-4a43-8c5e-2f7d9e4b1c02",
    }

    # 1. The dataset. 0.5 has no document for a dataset, so the framework writes its
    #    own, ``fractal_dataset.json``. It lists the nodes at the root.
    dataset_document = {
        "fractal": {
            "type": "collection",
            "name": "dataset",
            "ome_zarr_version": "0.5",
            "nodes": [
                {
                    "type": "plate",
                    "name": "plate",
                    "path": {"type": "zarr", "format": "relative", "href": "plate.zarr"},
                }
            ],
        }
    }
    folder.mkdir(parents=True)
    (folder / "fractal_dataset.json").write_text(json.dumps(dataset_document, indent=2) + "\n")

    # 2. The plate. Below the root, 0.5 has its native lists: a plate lists
    #    its wells. The Fractal block is beside ``ome``. It holds the hash, the
    #    promise and the key of the node, beside the provenance.
    plate_document = {
        "zarr_format": 3,
        "node_type": "group",
        "attributes": {
            "ome": {
                "version": "0.5",
                "plate": {
                    "name": "plate",
                    "rows": [{"name": "A"}],
                    "columns": [{"name": "1"}],
                    "wells": [{"path": "A/1", "rowIndex": 0, "columnIndex": 0}],
                },
            },
            "fractal": {
                "role": "plate",
                "values": {},
                **made["plate.zarr"],
                "provenance": provenance,
                "job_mark": job_mark,
            },
        },
    }
    (folder / "plate.zarr").mkdir()
    (folder / "plate.zarr/zarr.json").write_text(json.dumps(plate_document, indent=2) + "\n")

    # 3. The well. A well lists its images.
    well_document = {
        "zarr_format": 3,
        "node_type": "group",
        "attributes": {
            "ome": {
                "version": "0.5",
                "well": {"images": [{"path": "0"}, {"path": "1"}, {"path": "2"}]},
            },
            "fractal": {
                "role": "well",
                "values": {"row": "A", "column": "1"},
                **made["plate.zarr/A/1"],
                "provenance": provenance,
                "job_mark": job_mark,
            },
        },
    }
    (folder / "plate.zarr/A/1").mkdir(parents=True)
    (folder / "plate.zarr/A/1/zarr.json").write_text(json.dumps(well_document, indent=2) + "\n")

    # 4. The three images of the well. One folder is one node. An image will
    #    hold its labels.
    array_document = {
        "zarr_format": 3,
        "node_type": "array",
        "shape": [4, 4],
        "data_type": "uint16",
        "chunk_grid": {"name": "regular", "configuration": {"chunk_shape": [4, 4]}},
        "chunk_key_encoding": {"name": "default"},
        "fill_value": 0,
        "codecs": [{"name": "bytes", "configuration": {"endian": "little"}}],
    }
    for name in ["0", "1", "2"]:
        image_document = {
            "zarr_format": 3,
            "node_type": "group",
            "attributes": {
                "ome": {
                    "version": "0.5",
                    "multiscales": [
                        {
                            "name": name,
                            "axes": [
                                {"name": "y", "type": "space"},
                                {"name": "x", "type": "space"},
                            ],
                            "datasets": [
                                {
                                    "path": "0",
                                    "coordinateTransformations": [
                                        {"type": "scale", "scale": [1, 1]}
                                    ],
                                }
                            ],
                        }
                    ],
                },
                "fractal": {
                    "role": "image",
                    "values": {},
                    **made[f"plate.zarr/A/1/{name}"],
                    "provenance": provenance,
                    "job_mark": job_mark,
                },
            },
        }
        (folder / f"plate.zarr/A/1/{name}/0").mkdir(parents=True)
        (folder / f"plate.zarr/A/1/{name}/zarr.json").write_text(
            json.dumps(image_document, indent=2) + "\n"
        )
        (folder / f"plate.zarr/A/1/{name}/0/zarr.json").write_text(
            json.dumps(array_document, indent=2) + "\n"
        )

    # 5. The records. Only the dataset record has an absolute folder. In 0.5
    #    the type of a node is its role. Only the dataset is a ``collection``.
    dataset = DatasetRecord(name="dataset", folder=root, ome_zarr_version="0.5")
    records = [
        NodeRecord(path=".", type="collection", name="dataset", hash=dataset_hash),
        NodeRecord(
            path="plate.zarr",
            type="plate",
            name="plate",
            parent=NodeRef(path="."),
            fractal=FractalTrait(role="plate"),
            **made["plate.zarr"],
            provenance=Provenance.model_validate(provenance),
            job_mark=JobMark.model_validate(job_mark),
        ),
        NodeRecord(
            path="plate.zarr/A/1",
            type="well",
            name="A1",
            parent=NodeRef(path="plate.zarr"),
            fractal=FractalTrait(role="well", values={"row": "A", "column": "1"}),
            **made["plate.zarr/A/1"],
            provenance=Provenance.model_validate(provenance),
            job_mark=JobMark.model_validate(job_mark),
        ),
        *[
            NodeRecord(
                path=f"plate.zarr/A/1/{name}",
                type="image",
                name=name,
                parent=NodeRef(path="plate.zarr/A/1"),
                fractal=FractalTrait(role="image"),
                **made[f"plate.zarr/A/1/{name}"],
                provenance=Provenance.model_validate(provenance),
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
