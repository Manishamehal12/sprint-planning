import random

RUNS = 2000
MIN_HISTORY = 5
DEFAULT_SPREAD = 0.5


def ratios_from_history(finished_tasks, hours_per_point):
    ratios = []
    for task in finished_tasks:
        estimated = task["points"] * hours_per_point
        if estimated > 0 and task["actual_hours"] is not None and task["actual_hours"] > 0:
            ratios.append(task["actual_hours"] / estimated)
    return ratios


def simulate(task_hours, done_hours, ratios, seed=1):
    generator = random.Random(seed)
    use_history = len(ratios) >= MIN_HISTORY
    totals = []
    for run in range(RUNS):
        total = done_hours
        for hours in task_hours:
            if use_history:
                ratio = generator.choice(ratios)
            else:
                ratio = generator.lognormvariate(0, DEFAULT_SPREAD)
            total = total + hours * ratio
        totals.append(total)
    return totals


def chance_of_fitting(task_hours, done_hours, capacity, ratios, seed=1):
    totals = simulate(task_hours, done_hours, ratios, seed)
    fits = len([t for t in totals if t <= capacity])
    return fits / len(totals)


def risk_level(chance):
    if chance >= 0.8:
        return "Low risk"
    if chance >= 0.5:
        return "Medium risk"
    return "High risk"


def risk_summary(task_hours, done_hours, capacity, ratios):
    totals = sorted(simulate(task_hours, done_hours, ratios))
    fits = len([t for t in totals if t <= capacity])
    chance = fits / len(totals)
    median_ratio = sorted(ratios)[len(ratios) // 2] if len(ratios) > 0 else None
    return {
        "chance": chance,
        "level": risk_level(chance),
        "median_hours": totals[len(totals) // 2],
        "p80_hours": totals[int(len(totals) * 0.8)],
        "totals": totals,
        "history_count": len(ratios),
        "enough_history": len(ratios) >= MIN_HISTORY,
        "median_ratio": median_ratio,
    }


def tasks_to_defer(candidates, fixed_hours, done_hours, capacity, ratios, target=0.8):
    kept = list(candidates)
    removed = []
    while True:
        hours = list(fixed_hours) + [hours for task_id, hours in kept]
        if chance_of_fitting(hours, done_hours, capacity, ratios) >= target:
            break
        if len(kept) == 0:
            break
        removed.append(kept.pop(0))
    return removed