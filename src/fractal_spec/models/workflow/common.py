"""The workflow shapes that every version and the server share."""

from pydantic import Field, JsonValue, model_validator

from fractal_spec.models.base import Model
from fractal_spec.models.selection.common import (
    AllOf,
    AnyOf,
    FilterRef,
    HasDerived,
    Not,
    PrimarySelection,
    RelatedSelection,
    ScanEntry,
    Selection,
    SourceEntry,
    StepEntry,
    Where,
)
from fractal_spec.models.task.common import TaskRef


class Scan(Model):
    """A scan of a workflow: one use of a scan task, with the values of its
    parameters. It has no selection."""

    id: str
    """The id of the scan. An entry of ``from`` names the scan by it."""

    task: TaskRef
    """The scan task of the scan."""

    parameters: dict[str, JsonValue]
    """The values of the parameters of the scan task."""


class Step(Model):
    """A step of a workflow."""

    id: str
    """The id of the step. The framework creates it from the name of the task,
    for example ``segment`` or ``segment-2``, and it never changes."""

    name: str
    """The name of the step. The user can change it."""

    task: TaskRef
    """The task of the step."""

    parameters: dict[str, JsonValue]
    """The values of the parameters of the task."""

    primary: PrimarySelection
    """The selection of the primary node argument. The step runs one job for
    each node that it selects."""

    secondary: dict[str, Selection] = Field(default_factory=dict)
    """The selection of each secondary node argument, by name."""

    temporary: bool = False
    """True when the nodes of the step are only for later steps. The clear
    removes their data when each step that can take them is closed."""

    @model_validator(mode="after")
    def _a_walk_starts_at_a_node_of_the_step(self):
        anchors = {
            name: selection.anchor
            for name, selection in self.secondary.items()
            if isinstance(selection, RelatedSelection)
        }
        for name in anchors:
            seen = [name]
            while (anchor := anchors.get(seen[-1])) is not None:
                if anchor not in self.secondary:
                    raise ValueError(f"the anchor {anchor} is not a secondary of the step")
                if anchor in seen:
                    raise ValueError(f"the anchors of {name} make a cycle")
                seen.append(anchor)
        return self


def _names(place) -> tuple[list, list[str]]:
    """The entries of ``from`` and the names of the filters in one place: a
    selection, a relation or the condition of a filter."""
    entries, filters = list(getattr(place, "from_", ())), []
    conditions = [getattr(place, "where", place)]
    while conditions:
        one = conditions.pop()
        if isinstance(one, tuple):
            conditions += one
        elif isinstance(one, AllOf):
            conditions += one.all
        elif isinstance(one, AnyOf):
            conditions += one.any
        elif isinstance(one, Not):
            conditions.append(one.not_)
        elif isinstance(one, HasDerived):
            entries += one.from_
        elif isinstance(one, FilterRef):
            filters.append(one.filter)
    return entries, filters


class Workflow(Model):
    """A workflow: its scans and an ordered list of steps, with its filters and
    its sources."""

    scans: tuple[Scan, ...] = ()
    """The scans. The order means nothing."""

    steps: tuple[Step, ...]
    """The steps. A step comes after every step that it depends on."""

    filters: dict[str, Where] = Field(default_factory=dict)
    """The filters, by name. A filter is a condition that a ``where`` names."""

    sources: dict[str, tuple[StepEntry, ...]] = Field(default_factory=dict)
    """The sources, by name. A source is a list of entries that a ``from``
    names."""

    @model_validator(mode="after")
    def _an_id_is_one_scan_or_one_step(self):
        ids = [scan.id for scan in self.scans] + [step.id for step in self.steps]
        if len(set(ids)) != len(ids):
            raise ValueError("two scans or steps have the same id")
        return self

    @model_validator(mode="after")
    def _a_source_has_an_entry(self):
        for name, entries in self.sources.items():
            if not entries:
                raise ValueError(f"the source {name} has no entry")
        return self

    @model_validator(mode="after")
    def _a_filter_names_no_filter(self):
        for name, where in self.filters.items():
            if _names(where)[1]:
                raise ValueError(f"the filter {name} names a filter")
        return self

    @model_validator(mode="after")
    def _a_selection_names_scans_and_earlier_steps(self):
        scans = {scan.id for scan in self.scans}
        earlier = set()
        for step in self.steps:
            # Each place of the step that names steps: a selection and a relation
            # of a walk. Then the condition of each filter that such a place names.
            places = []
            for selection in [step.primary, *step.secondary.values()]:
                is_walk = isinstance(selection, RelatedSelection)
                places += selection.related if is_walk else [selection]
            entries = []
            for place in places:
                found, filters = _names(place)
                entries += found
                for name in filters:
                    if name not in self.filters:
                        raise ValueError(f"{step.id} names the filter {name}: no such filter")
                    entries += _names(self.filters[name])[0]
            # A source gives its entries in the place of its name.
            named = []
            for entry in entries:
                if isinstance(entry, SourceEntry):
                    if entry.source not in self.sources:
                        raise ValueError(
                            f"{step.id} names the source {entry.source}: no such source"
                        )
                    named += [one.step for one in self.sources[entry.source]]
                elif isinstance(entry, StepEntry):
                    named.append(entry.step)
                elif isinstance(entry, ScanEntry) and entry.scan not in scans:
                    raise ValueError(f"{step.id} names the scan {entry.scan}: no such scan")
            for one in named:
                if one not in earlier:
                    raise ValueError(f"{step.id} selects from {one}: not an earlier step")
            earlier.add(step.id)
        return self
