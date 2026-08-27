def logical_task_key(grant):
    """Return the legacy scheduler's task identity."""
    return (
        str(grant["stage_id"]),
        int(grant["stage_attempt"]),
        int(grant["output_partition"]),
    )


def source_range_key(item):
    return (
        str(item["source_split"]),
        int(item["start_offset"]),
        int(item["end_offset"]),
    )
