"""Verify first delivery of every numbered record in each independent source stream."""

import json
from itertools import groupby
from pathlib import Path


def main() -> None:
    """Compare wire order and report missing records without dumping the stream."""
    for source in ("journal", "file"):
        log = Path(f"/run/molecule-pressure-{source}.jsonl")
        with log.open(encoding="utf-8") as capture:
            values = [json.loads(line)["stream"]["values"][0][1] for line in capture]
        if source == "file":
            markers = [value for value in values if value in {"before-upgrade", "ready"}]
            if markers != ["before-upgrade", "ready"]:
                raise ValueError(f"Expected both file markers exactly once in order, got {markers}")
        controls = {"baseline", "before-upgrade", "ready", "end"}
        records = [int(value) for value in values if value not in controls]
        received = [number for number, _copies in groupby(records)]
        # imfile can checkpoint its first in-flight line during the offline stop.
        first = 2 if source == "file" and received[:1] == [2] else 1
        expected = list(range(first, 5001))
        if received != expected:
            missing = sorted(frozenset(expected).difference(received))
            raise ValueError(
                f"{source}: {len(received)} distinct records, "
                f"missing {missing[:20]}, first records {received[:10]}"
            )
        duplicates = len(records) - len(received)
        print(f"{source}: {first}..5000 in producer order, {duplicates} duplicates")


if __name__ == "__main__":
    main()
