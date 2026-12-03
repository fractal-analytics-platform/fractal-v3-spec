"""The delete for OME-Zarr 1.x: remove the nodes of a delete input from the dataset.

The delete receives one document, the delete input. It reads the ledger and no
node record. For each node it does three steps, in this order: ledger, list,
folder. 1.x lists every node in the same way, so the delete has one rule for
every node. See ``docs/delete.md``.

The mock deletes a node that has its data and a document. It has no rule for an
auxiliary node, a node with no data, a missing node, unlisted data or a foreign
node.
"""

import json
import posixpath
import shutil
from pathlib import Path

from fractal_spec.models.delete.common import DeleteInput, DeleteResult
from fractal_spec.models.node.common import NodeRef


def delete_nodes(delete_input: DeleteInput) -> DeleteResult:
    """Delete the nodes of ``delete_input`` from its dataset."""
    dataset = Path(delete_input.dataset.folder)
    ledger = dataset / "fractal" / "ledger.jsonl"

    removed, gone = [], set()
    for node in delete_input.nodes:
        # Read the ledger: the last node line at each node reference, and the
        # last state of the entry of each node hash.
        lines = [json.loads(line) for line in ledger.read_text().splitlines()]
        state, entry_at = {}, {}
        for line in lines:
            if line["line"] == "node":
                state[line["hash"]] = line["state"]
                entry_at[(line["path"], line.get("id"))] = line
            if line["line"] == "state":
                state[line["hash"]] = line["state"]
        entry = entry_at[(node.path, node.id)]

        # The ledger entries inside the node: the path of the entry is the
        # folder of the node or a folder below it.
        inside = [
            line
            for line in entry_at.values()
            if line is not entry
            and (line["path"] == node.path or line["path"].startswith(node.path + "/"))
        ]
        for line in [entry, *inside]:
            removed.append(NodeRef(path=line["path"], id=line.get("id")))
            gone.add(line["hash"])

        # The delete does nothing for a node that no longer exists, so the
        # delete can run again with the same delete input.
        if state[entry["hash"]] == "gone":
            continue

        # 1. Ledger. A state line with ``gone`` for the node, and for each
        #    ledger entry inside the node. The ledger comes first.
        with open(ledger, "a") as file:
            for line in [entry, *inside]:
                if state[line["hash"]] != "gone":
                    new = {"line": "state", "hash": line["hash"], "state": "gone"}
                    file.write(json.dumps(new) + "\n")

        # 2. List. The delete removes the entry that names the node from the
        #    ``nodes`` of the collection that holds it. The path of an entry is
        #    relative to the folder of the collection. The ledger entry names
        #    the collection in ``parent``.
        collection = dataset / entry["parent"]["path"] / "collection.json"
        href = posixpath.relpath(node.path, entry["parent"]["path"])
        listing = json.loads(collection.read_text())
        listing["ome"]["nodes"] = [
            listed for listed in listing["ome"]["nodes"] if listed["path"]["href"] != href
        ]
        collection.write_text(json.dumps(listing, indent=2) + "\n")
        # 3. Folder. The delete removes the folder of the node, with the nodes
        #    inside it.
        shutil.rmtree(dataset / node.path)

    # The jobs that are no longer applied: a job is applied only while each of
    # its nodes exists. The last job line of a hash is the job. A probe is never
    # in this list.
    jobs = {}
    for line in [json.loads(line) for line in ledger.read_text().splitlines()]:
        if line["line"] == "job" and "scan" not in line["provenance"]:
            jobs[line["hash"]] = line
    no_longer_applied = [
        hash_ for hash_, line in jobs.items() if any(one in gone for one in line["nodes"])
    ]

    return DeleteResult(removed=removed, job_hashes=no_longer_applied)
