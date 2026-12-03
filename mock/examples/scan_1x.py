"""The example script of the scan page, for OME-Zarr 1.x.

The scan ``find_units`` returns one unit for each file of a folder outside the
dataset. The scan probes two times:

- The folder has three files. The first probe returns three new units.
- Then one file changes, one file goes and one file comes. The second probe
  returns one unit that is the same, one changed unit and one new unit. The unit
  of the file that went is not seen, and it stays in the list.

The list of the scan is read from the job lines of the ledger. See
``docs/scan.md`` and ``docs/apply.md``.

    uv run python -m mock.examples.scan_1x
"""

import hashlib
import json
import shutil
from pathlib import Path
from uuid import uuid4

from fractal_spec.models.apply.common import ApplyInput, ApplyResult, JobToApply
from fractal_spec.models.task.common import ProbeJob, TaskRef
from mock.examples.node_1x import build
from mock.framework.apply_1x import apply_probe
from mock.framework.harness_1x import run_probe
from mock.tasks.find_units_1x import DEFINITION

OUT = Path(__file__).parent / "out" / "scan_1x"


def run(root: str) -> tuple[list[ApplyResult], set[str]]:
    """Write the dataset in ``<root>/dataset`` and the raw files in
    ``<root>/raw``, then probe two times. Return the two apply results and the
    hashes of the list of the scan, as the ledger gives them."""
    dataset, _ = build(f"{root}/dataset")
    work = f"{root}/work"
    raw = Path(root) / "raw"
    raw.mkdir()
    for name in ["a", "b", "c"]:
        (raw / f"{name}.raw").write_text("pixels")

    # 1. The scan of the workflow: an id, the scan task and the parameters. The
    #    hash of the job of a probe is the hash of the provenance of the probe.
    task = TaskRef(package="example-tasks", name="find_units", version="1.0.0")
    parameters = {"raw_path": str(raw)}
    provenance = {
        "scheme": 1,
        "scan": "find_units",
        "task": task.model_dump(),
        "parameters": parameters,
    }
    text = json.dumps(provenance, sort_keys=True, separators=(",", ":"))
    probe_hash = hashlib.sha256(text.encode()).hexdigest()

    results = []
    for number in [1, 2]:
        # 2. Before the second probe, the outside of the dataset changes: the
        #    file ``b`` grows, the file ``c`` goes and the file ``d`` comes.
        if number == 2:
            (raw / "b.raw").write_text("more pixels")
            (raw / "c.raw").unlink()
            (raw / "d.raw").write_text("pixels")

        # 3. One scan request starts one probe. The server gives the scan request
        #    an id and creates the job of the probe, which names no step and no
        #    node.
        job = ProbeJob(
            run=uuid4(),
            job=uuid4(),
            hash=probe_hash,
            scan="find_units",
            ome_zarr_version=dataset.ome_zarr_version,
            dataset_folder=dataset.folder,
            task=task,
            command=DEFINITION.command,
            parameters=parameters,
        )

        # 4. The harness runs the scan task, and the apply compares each unit
        #    with the ledger. The apply computes the scan result.
        run_probe(job, work)
        result = apply_probe(ApplyInput(dataset=dataset, jobs=[JobToApply(job=job)]), work)
        (scan,) = result.scans
        print(f"probe {number}: {len(scan.new)} new, {len(scan.changed)} changed, {scan.same} same")
        print(f"  new: {[node.id for node in scan.new]}")
        print(f"  changed: {[node.id for node in scan.changed]}")
        print(f"  not seen: {[node.id for node in scan.not_seen]}")
        results.append(result)

    # 5. The list of the scan, from the ledger: each hash that a job line of the
    #    scan holds and whose entry is not ``gone``.
    ledger = Path(dataset.folder) / "fractal" / "ledger.jsonl"
    lines = [json.loads(line) for line in ledger.read_text().splitlines()]
    print(f"the ledger has the lines {[line['line'] for line in lines]}")
    gone = {line["hash"] for line in lines if line["line"] == "state" and line["state"] == "gone"}
    listed = set()
    for line in lines:
        if line["line"] == "job" and line["provenance"].get("scan") == "find_units":
            listed |= set(line["nodes"])
    listed -= gone
    print(f"the list of the scan has {len(listed)} nodes")

    return results, listed


if __name__ == "__main__":
    shutil.rmtree(OUT, ignore_errors=True)
    run(str(OUT))
