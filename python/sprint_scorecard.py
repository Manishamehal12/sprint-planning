MIN_FOR_CHOICE = 5
WINDOW = 10


def usable(finished_tasks):
    rows = []
    for task in finished_tasks:
        if task["ai_estimate"] is not None and task["actual_hours"] and task["actual_hours"] > 0:
            rows.append(task)
    return rows


def average(values):
    return sum(values) / len(values) if len(values) > 0 else 0.0


def scorecard(finished_tasks, hours_per_point):
    rows = usable(finished_tasks)
    if len(rows) == 0:
        return None
    ai_errors = [abs(t["ai_estimate"] * hours_per_point - t["actual_hours"]) for t in rows]
    median_errors = [abs(t["median_estimate"] * hours_per_point - t["actual_hours"]) for t in rows]
    team_errors = [abs(t["points"] * hours_per_point - t["actual_hours"]) for t in rows]
    inside = [t for t in rows if t["ai_low"] * hours_per_point <= t["actual_hours"] <= t["ai_high"] * hours_per_point]
    return {
        "count": len(rows),
        "ai_error": average(ai_errors),
        "median_error": average(median_errors),
        "team_error": average(team_errors),
        "inside_range": len(inside) / len(rows),
    }


def recommended_source(finished_tasks, hours_per_point):
    rows = usable(finished_tasks)
    rows = sorted(rows, key=lambda t: t["finished_at"] or "")[-WINDOW:]
    if len(rows) < MIN_FOR_CHOICE:
        return "median", "Only " + str(len(rows)) + " finished tasks have AI records so far, so the plain median is the safe choice."
    ai_error = average([abs(t["ai_estimate"] * hours_per_point - t["actual_hours"]) for t in rows])
    median_error = average([abs(t["median_estimate"] * hours_per_point - t["actual_hours"]) for t in rows])
    if ai_error < median_error * 0.95:
        return "ai", "In the last " + str(len(rows)) + " finished tasks the AI was closer than the median (" + str(round(ai_error, 1)) + " h against " + str(round(median_error, 1)) + " h off)."
    return "median", "In the last " + str(len(rows)) + " finished tasks the AI was not clearly closer than the median (" + str(round(ai_error, 1)) + " h against " + str(round(median_error, 1)) + " h off)."