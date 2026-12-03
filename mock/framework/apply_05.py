"""The apply for OME-Zarr 0.5: list the new nodes of a set of jobs, write their
ledger lines and create their node records.

The apply receives one document, the apply input. It reads the job results, the
documents of the nodes and the ledger, and no node record. For each job it does
four steps, in this order: check, list, ledger, record. 0.5 lists each role in
its own way, so the apply has one rule for each type of changeset. The mock has
one of them, the rule of ``add_label``. See ``docs/apply.md``.

The mock checks three of the six reasons of a refusal: ``not_exact``,
``path_exists`` and ``no_parent``, and the rule of a label for ``not_valid``. It
has no foreign node. ``apply_probe`` applies the job of a probe, for auxiliary
nodes only.
"""

import hashlib
import json
from pathlib import Path

from fractal_spec.models.apply.common import ApplyInput, ApplyResult, Refusal
from fractal_spec.models.changeset.v0x import JobResult0x
from fractal_spec.models.ledger.common import JobLine, NodeLine, StateLine
from fractal_spec.models.node.common import FractalTrait, NodeRef
from fractal_spec.models.node.db import NodeRecord
from fractal_spec.models.run.common import ScanResult


def apply_jobs(apply_input: ApplyInput, work: str) -> ApplyResult:
    """Apply the job results of the jobs of ``apply_input``, which are jobs of steps. The job result of a
    job is in ``<work>/results/<id of the run>/<id of the job>.json``, where the
    harness of the mock wrote it."""
    dataset = Path(apply_input.dataset.folder)
    ledger = dataset / "fractal" / "ledger.jsonl"
    records, job_lines, refused = [], [], []
    claimed = set()  # the node references that the jobs of this set name

    for one in apply_input.jobs:
        job = one.job

        # Read the job result. The apply finds it from the id of the run and the
        # id of the job. A job that fails has no job result.
        file = Path(work) / "results" / str(job.run) / f"{job.job}.json"
        if not file.exists():
            continue
        job_result = JobResult0x.model_validate_json(file.read_text())

        # Read the ledger: the last state of the entry of each node hash, and
        # the hash of the node that exists at each node reference.
        lines = (
            [json.loads(line) for line in ledger.read_text().splitlines()]
            if ledger.exists()
            else []
        )
        state, exists_at = {}, {}
        for line in lines:
            if line["line"] == "node":
                state[line["hash"]] = line["state"]
                exists_at[(line["path"], line.get("id"))] = line["hash"]
            if line["line"] == "state":
                state[line["hash"]] = line["state"]
        exists_at = {place: hash_ for place, hash_ in exists_at.items() if state[hash_] != "gone"}

        # 1. Check. The apply checks every changeset of the job. A job with one
        #    refusal is not applied: the apply lists no node of the job and
        #    writes no line for it.
        job_refused = []
        new_nodes = []  # each new node: the changeset, its hash and its path key
        created = set()  # the paths of the nodes of earlier changesets of the job
        for change in job_result.changesets:
            # A 0.5 changeset has no type and no Fractal trait: the role fixes
            # both. A label has the type ``label`` and the role ``label``.
            role = change.type.removeprefix("add_")
            place = NodeRef(path=change.path)
            # The hash of the node: the hash of the job, the output and the path
            # key. The path key is empty for an exact output.
            key = None if change.output in job.exact else change.path
            text = json.dumps(
                {"job": job.hash, "output": change.output, "key": key},
                sort_keys=True,
                separators=(",", ":"),
            )
            node_hash = hashlib.sha256(text.encode()).hexdigest()

            reason, why = None, None
            # not_exact: the node of an exact output is not the node of
            # ``outputs``.
            predicted = one.outputs.get(change.output)
            if predicted is not None:
                given = (role, role, change.name, change.path, change.parent, node_hash)
                stated = (
                    predicted.type,
                    predicted.role,
                    predicted.name,
                    predicted.path,
                    predicted.parent,
                    predicted.hash,
                )
                if given != stated:
                    reason, why = "not_exact", f"{change.path} is not the node of the output"
            # path_exists: the apply tests that a node exists with the ledger. A
            # node with another hash exists at the node reference,
            # or another job of the set names the same node reference.
            if reason is None and exists_at.get((change.path, None), node_hash) != node_hash:
                reason, why = "path_exists", f"a node exists at {change.path}"
            if reason is None and (change.path, None) in claimed:
                reason, why = "path_exists", f"another job of the set creates {change.path}"
            # no_parent: the node of ``parent`` does not exist, and no earlier
            # changeset of the job creates it. The mock tests this node on disk,
            # because the example dataset has no ledger entry for the nodes that
            # the scripts wrote. Here the node of ``parent`` is an
            # image on disk.
            inside = dataset / change.parent.path / "zarr.json"
            if reason is None and not inside.exists() and change.parent.path not in created:
                reason, why = "no_parent", f"{change.parent.path} is not a node of the dataset"
            # not_valid: the rule of the type of the changeset. A label goes
            # inside an image, its folder is <image>/labels/<name>, and its
            # document has ``image-label``.
            if reason is None and change.type != "add_label":
                reason, why = "not_valid", f"the mock has no rule for {change.type}"
            if reason is None and change.path != f"{change.parent.path}/labels/{change.name}":
                reason, why = "not_valid", f"{change.path} is not <image>/labels/<name>"
            if reason is None:
                ome = json.loads((dataset / change.path / "zarr.json").read_text())["attributes"][
                    "ome"
                ]
                if ome["version"] != "0.5" or "image-label" not in ome:
                    reason, why = "not_valid", f"{change.path} is not a 0.5 label"

            if reason is not None:
                job_refused.append(Refusal(job=job.job, node=place, reason=reason, text=why))
            new_nodes.append((change, node_hash, key))
            created.add(change.path)
        # An exact output has exactly one node. An exact output with no
        # changeset is a refusal that names the node of ``outputs``.
        for name, predicted in one.outputs.items():
            if not any(change.output == name for change in job_result.changesets):
                place = NodeRef(path=predicted.path)
                why = f"the output {name} has no changeset"
                job_refused.append(Refusal(job=job.job, node=place, reason="not_exact", text=why))
        if job_refused:
            refused += job_refused
            continue

        node_lines = []
        for change, node_hash, key in new_nodes:
            role = change.type.removeprefix("add_")
            claimed.add((change.path, None))

            # 2. List. The list of the labels of an image is the group
            #    <image>/labels. The apply creates the group for the first label,
            #    and adds the name of the label to it. The apply adds nothing
            #    when the list has the name already, so the apply can run again.
            labels = dataset / change.parent.path / "labels" / "zarr.json"
            if labels.exists():
                group = json.loads(labels.read_text())
            else:
                group = {
                    "zarr_format": 3,
                    "node_type": "group",
                    "attributes": {"ome": {"version": "0.5", "labels": []}},
                }
            if change.name not in group["attributes"]["ome"]["labels"]:
                group["attributes"]["ome"]["labels"].append(change.name)
                labels.write_text(json.dumps(group, indent=2) + "\n")

            # 3. Ledger. One node line for each new node. The apply writes
            #    nothing when the ledger already holds the entry.
            node_line = NodeLine(
                line="node",
                hash=node_hash,
                state="data",
                job_hash=job.hash,
                output=change.output,
                key=key,
                path=change.path,
                type=role,
                name=change.name,
                parent=change.parent,
                fractal=FractalTrait(role=role, values=change.values),
            )
            if state.get(node_hash, "gone") == "gone":
                node_lines.append(node_line.model_dump_json())

            # 4. Record. The node record holds what the node line holds, with the
            #    provenance and the job mark of the job result.
            records.append(
                NodeRecord(
                    path=change.path,
                    type=role,
                    name=change.name,
                    parent=change.parent,
                    fractal=FractalTrait(role=role, values=change.values),
                    hash=node_hash,
                    output=change.output,
                    key=key,
                    provenance=job_result.provenance,
                    job_mark=job_result.job_mark,
                )
            )

        #    Then the job line of the job. The job line is the last write of a
        #    job, so a job with a job line is an applied job.
        job_line = JobLine(
            line="job",
            hash=job.hash,
            job_mark=job_result.job_mark,
            provenance=job_result.provenance,
            nodes=[node_hash for _, node_hash, _ in new_nodes],
        )
        if json.loads(job_line.model_dump_json()) not in lines:
            node_lines.append(job_line.model_dump_json())
        ledger.parent.mkdir(exist_ok=True)
        with open(ledger, "a") as file:
            file.writelines(line + "\n" for line in node_lines)
        job_lines.append(job_line)

    return ApplyResult(records=records, jobs=job_lines, refused=refused)


def apply_probe(apply_input: ApplyInput, work: str) -> ApplyResult:
    """Apply the job results of the jobs of ``apply_input``, which are jobs of
    probes. A scan task returns every node that it sees, each time, so the apply
    compares each node with the ledger, by node reference and by hash. The mock
    applies auxiliary nodes only, which have no list and no folder."""
    dataset = Path(apply_input.dataset.folder)
    ledger = dataset / "fractal" / "ledger.jsonl"
    records, job_lines, refused, scans = [], [], [], []

    for one in apply_input.jobs:
        job = one.job
        file = Path(work) / "results" / str(job.run) / f"{job.job}.json"
        if not file.exists():
            continue
        job_result = JobResult0x.model_validate_json(file.read_text())

        # Read the ledger: the last state of each entry, the node line of the
        # node that exists at each node reference, and the list of the scan. A
        # node is in the list when ``nodes`` of a job line of the scan holds its
        # hash, and its entry is not ``gone``.
        lines = (
            [json.loads(line) for line in ledger.read_text().splitlines()]
            if ledger.exists()
            else []
        )
        state, exists_at, listed = {}, {}, set()
        for line in lines:
            if line["line"] == "node":
                state[line["hash"]] = line["state"]
                exists_at[(line["path"], line.get("id"))] = line
            if line["line"] == "state":
                state[line["hash"]] = line["state"]
            if line["line"] == "job" and line["provenance"].get("scan") == job.scan:
                listed |= set(line["nodes"])
        exists_at = {p: line for p, line in exists_at.items() if state[line["hash"]] != "gone"}
        listed = {hash_ for hash_ in listed if state[hash_] != "gone"}

        # 1. Check. Each node is new, the same or changed. A node with another
        #    hash that is not in the list of the scan is a refusal.
        new, changed, same, returned, probe_refused = [], [], 0, [], []
        new_lines = []
        for change in job_result.changesets:
            place = NodeRef(path=change.parent.path, id=f"{change.output}/{change.key}")
            # The hash of a node of a scan comes from the node: its type, its
            # role, its name, its path and its value.
            node = {
                "type": "auxiliary",
                "role": change.fractal.role,
                "name": change.key,
                "path": change.parent.path,
                "value": change.value,
            }
            text = json.dumps({"scheme": 1, "node": node}, sort_keys=True, separators=(",", ":"))
            node_hash = hashlib.sha256(text.encode()).hexdigest()
            returned.append(node_hash)

            old = exists_at.get((place.path, place.id))
            if old is not None and old["hash"] == node_hash:
                # The same node: the apply writes nothing for it.
                same += 1
                continue
            if old is not None and old["hash"] not in listed:
                why = f"a node exists at {place.path} {place.id}"
                probe_refused.append(
                    Refusal(job=job.job, node=place, reason="path_exists", text=why)
                )
                continue
            if old is not None:
                # A changed node: a state line with ``gone`` for the old node,
                # and then the node line of the new node.
                changed.append(place)
                gone = StateLine(line="state", hash=old["hash"], state="gone")
                new_lines.append(gone.model_dump_json())
            else:
                new.append(place)
            node_line = NodeLine(
                line="node",
                hash=node_hash,
                state="data",
                job_hash=job.hash,
                output=change.output,
                key=change.key,
                path=place.path,
                id=place.id,
                type="auxiliary",
                name=change.key,
                parent=change.parent,
                fractal=change.fractal,
                value=change.value,
            )
            new_lines.append(node_line.model_dump_json())
            records.append(
                NodeRecord(
                    path=place.path,
                    id=place.id,
                    type="auxiliary",
                    name=change.key,
                    parent=change.parent,
                    fractal=change.fractal,
                    hash=node_hash,
                    output=change.output,
                    key=change.key,
                    value=change.value,
                    provenance=job_result.provenance,
                    job_mark=job_result.job_mark,
                )
            )
        # A probe with one refusal is not applied, and the list does not change.
        if probe_refused:
            refused += probe_refused
            continue

        # 2. Ledger. The state lines and the node lines, and then the job line
        #    of the probe. It holds the hash of each node that the probe
        #    returned, also of the same nodes.
        job_line = JobLine(
            line="job",
            hash=job.hash,
            job_mark=job_result.job_mark,
            provenance=job_result.provenance,
            nodes=returned,
        )
        new_lines.append(job_line.model_dump_json())
        ledger.parent.mkdir(exist_ok=True)
        with open(ledger, "a") as file:
            file.writelines(line + "\n" for line in new_lines)
        job_lines.append(job_line)

        # 3. The scan result: what the probe changed in the list. A node of the
        #    list that the probe did not return stays in the list.
        replaced = {exists_at[(place.path, place.id)]["hash"] for place in changed}
        not_seen = [
            NodeRef(path=line["path"], id=line.get("id"))
            for line in exists_at.values()
            if line["hash"] in listed - set(returned) - replaced
        ]
        scans.append(
            ScanResult(scan=job.scan, new=new, changed=changed, same=same, not_seen=not_seen)
        )

    return ApplyResult(records=records, jobs=job_lines, refused=refused, scans=scans)
