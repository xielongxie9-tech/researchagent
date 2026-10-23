def calculate_tasks_coverage(
        planner_topics : list[str],
        complete_topics : list[str],
):
    if not planner_topics:
        return 1.0

    planned = set(planner_topics)
    completed = set(complete_topics)

    return len(completed)/len(planned)