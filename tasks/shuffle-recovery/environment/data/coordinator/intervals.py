def _merge(intervals):
    merged = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        else:
            merged.append([start, end])
    return merged


def coverage_from_winners(winners):
    # Legacy checkpoints tracked one high-water interval per output partition.
    # AQE can now reuse or coalesce these labels.
    partitions = {}
    for winner in winners:
        partition = int(winner["output_partition"])
        current = partitions.get(partition)
        if current is None:
            partitions[partition] = [
                winner["source_split"],
                int(winner["start_offset"]),
                int(winner["end_offset"]),
            ]
        else:
            current[1] = min(current[1], int(winner["start_offset"]))
            current[2] = max(current[2], int(winner["end_offset"]))
    by_split = {}
    for split, start, end in partitions.values():
        by_split.setdefault(split, []).append([start, end])
    return {split: _merge(values) for split, values in sorted(by_split.items())}
