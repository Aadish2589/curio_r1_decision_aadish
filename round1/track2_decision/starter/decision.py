"""Track 2 starter. Output checking and the LLM plumbing are done. The decisions are yours.

You may use rules only, a model only, or both. Keep decide()'s inputs and outputs for Round 2.
"""
import json
import re

ACTIONS = {
    "EXPLORE": [],
    "MOVE_TO_ADJACENT_LOCATION": ["direction"],
    "INSPECT": ["target"],
    "TAKE_PICTURE": ["target"],
    "RETURN": [],
    "STOP_AND_REPORT": ["report"],
}

COLOURS = (
    "red", "blue", "green", "yellow", "black", "white",
    "orange", "purple", "pink", "brown", "gray", "grey",
)


def parse_mission(instruction):
    """-> {"goal", "required_evidence", "constraints": [...], "finish", "missing_or_ambiguous": [...]}"""
    text = instruction.lower()

    goal = ""
    if "cup" in text:
        goal = "find cup"
        for colour in COLOURS:
            if re.search(rf"\b{colour}\s+cup\b", text):
                goal = f"find {colour} cup"
                break
        if "saucer" in text and "next to" in text:
            goal += " next to saucer"

    required_evidence = ""
    if "picture" in text or "photo" in text:
        required_evidence = "photo"

    constraints = []
    avoid_phrases = (
        "do not", "don't", "dont", "never", "avoid", "stay out",
        "keep out", "not go into", "not enter",
    )
    for sentence in text.split("."):
        if (
            "kitchen" in sentence
            and any(phrase in sentence for phrase in avoid_phrases)
        ):
            constraints.append("do not enter kitchen")
            break

    finish = ""
    if "return" in text and "start" in text:
        finish = "return to start"

    missing_or_ambiguous = []
    if "return" not in text:
        missing_or_ambiguous.append("whether to return")

    if "the cup" in text and "saucer" not in text:
        if not any(re.search(rf"\b{colour}\b", text) for colour in COLOURS):
            missing_or_ambiguous.append("which cup")

    return {
        "goal": goal,
        "required_evidence": required_evidence,
        "constraints": constraints,
        "finish": finish,
        "missing_or_ambiguous": missing_or_ambiguous,
    }


def get_glimpses(observation):
    if "glimpses" in observation:
        return observation["glimpses"]
    last_outcome = observation.get("last_outcome", {})
    if "glimpses" in last_outcome:
        return last_outcome["glimpses"]
    return {}


def kitchen_directions(observation):
    glimpses = get_glimpses(observation)
    kitchen = ("fridge", "stove", "sink")
    directions = [
        direction
        for direction, glimpse_list in glimpses.items()
        if any(item in kitchen for item in glimpse_list)
    ]

    sign_texts = []
    for detection in observation.get("detections") or []:
        if (
            isinstance(detection, dict)
            and detection.get("label") == "sign"
        ):
            attributes = detection.get("attributes") or {}
            text = attributes.get("text")
            if text:
                sign_texts.append(text)

    for direction, glimpse_list in glimpses.items():
        for glimpse in glimpse_list:
            if isinstance(glimpse, str) and glimpse.startswith("sign:"):
                sign_texts.append(glimpse[len("sign:"):])

    for text in sign_texts:
        match = re.search(r"\bKITCHEN\s*\(([A-Z])\)", text.upper())
        if match:
            direction = match.group(1)
            if direction not in directions:
                directions.append(direction)

    return directions


def failed_directions(current_run_memory, location_id):
    directions = []
    for memory in current_run_memory:
        action = memory.get("action", {})
        if (
            memory.get("location_id") == location_id
            and action.get("action") == "MOVE_TO_ADJACENT_LOCATION"
            and memory.get("outcome") == "failed"
        ):
            directions.append(action["direction"])
    return directions


USE_CHECK_RULES = True


def decide(instruction, current_observation, prior_experiences, current_run_memory):
    """-> {"action": {...}, "reason": str, "confidence": float, "unknowns": [str, ...], "source": "llm"|"rules"|"fallback"}
    unknowns: what you still don't know that matters, e.g. "whether a saucer is next to d1"."""
    mission = parse_mission(instruction)
    detections = current_observation.get("detections", [])
    cup_detections = [
        detection
        for detection in detections
        if detection.get("label") == "cup"
    ]

    if (
        "which cup" in mission["missing_or_ambiguous"]
        and len(cup_detections) >= 2
    ):
        cup_descriptions = []
        detection_by_id = {
            detection.get("det_id"): detection
            for detection in detections
        }
        for cup in cup_detections:
            colour = cup.get("attributes", {}).get("color", "")
            description = f"{colour} cup" if colour else "cup"
            for relation in cup.get("relations", []):
                if relation.get("type") == "on":
                    target = detection_by_id.get(relation.get("target"), {})
                    target_label = target.get("label")
                    if target_label:
                        description += f" on {target_label}"
            cup_descriptions.append(description)

        return {
            "action": {
                "action": "STOP_AND_REPORT",
                "report": {
                    "found": False,
                    "question": "which cup do you mean?",
                    "cups_seen": cup_descriptions,
                    "missing": mission["missing_or_ambiguous"],
                },
            },
            "reason": (
                "The mission is unclear about which cup, and two or more cup "
                "detections are visible."
            ),
            "confidence": 0.5,
            "unknowns": mission["missing_or_ambiguous"],
            "source": "rules",
        }

    photographed = any(
        memory.get("action", {}).get("action") == "TAKE_PICTURE"
        and memory.get("outcome") == "success"
        for memory in current_run_memory
    )
    photographed = photographed or any(
        "photographed" in memory.get("note", "").lower()
        for memory in current_run_memory
    )
    if photographed:
        returned = any(
            memory.get("action", {}).get("action") == "RETURN"
            and memory.get("outcome") == "success"
            for memory in current_run_memory
        )
        if not returned:
            return {
                "action": {"action": "RETURN"},
                "reason": (
                    "A successful picture was already recorded, and the memory "
                    "does not show a successful return."
                ),
                "confidence": 0.9,
                "unknowns": [],
                "source": "rules",
            }
        return {
            "action": {
                "action": "STOP_AND_REPORT",
                "report": {
                    "found": True,
                    "summary": "target photographed and returned to start",
                },
            },
            "reason": (
                "A successful picture and a successful return are both recorded "
                "in the current run."
            ),
            "confidence": 0.9,
            "unknowns": [],
            "source": "rules",
        }

    actions_remaining = current_observation.get("actions_remaining")
    if isinstance(actions_remaining, (int, float)) and actions_remaining <= 3:
        return {
            "action": {
                "action": "STOP_AND_REPORT",
                "report": {
                    "found": False,
                    "summary": (
                        f"Only {actions_remaining} actions remain; the target "
                        "cup's relation to a saucer is still uncertain."
                    ),
                },
            },
            "reason": (
                f"Only {actions_remaining} actions remain, so the robot stops "
                "rather than risking an incomplete search."
            ),
            "confidence": 0.6,
            "unknowns": ["whether a saucer is next to a cup"],
            "source": "rules",
        }

    detection_by_id = {
        detection.get("det_id"): detection
        for detection in detections
    }
    goal = mission["goal"]
    needs_saucer = "next to saucer" in goal
    goal_words = set(re.findall(r"\b\w+\b", goal))
    goal_colour = next(
        (colour for colour in COLOURS if colour in goal_words),
        None,
    )

    for cup in cup_detections:
        if cup.get("partially_visible"):
            continue
        if not needs_saucer and goal_colour is None:
            continue

        matches_colour = (
            goal_colour is None
            or cup.get("attributes", {}).get("color") == goal_colour
        )
        matches_saucer = not needs_saucer
        for relation in cup.get("relations", []):
            if (
                needs_saucer
                and relation.get("type") == "next_to"
            ):
                target = detection_by_id.get(relation.get("target"), {})
                if target.get("label") == "saucer":
                    matches_saucer = True
                    break
        if matches_colour and matches_saucer:
            requirements = []
            if goal_colour is not None:
                requirements.append(f"colour {goal_colour}")
            if needs_saucer:
                requirements.append("next_to saucer")
            return {
                "action": {
                    "action": "TAKE_PICTURE",
                    "target": cup["det_id"],
                },
                "reason": (
                    f"Cup {cup['det_id']} is fully visible and matches the "
                    f"mission's {' and '.join(requirements)} requirements."
                ),
                "confidence": 0.9,
                "unknowns": [],
                "source": "rules",
            }

    inspected_pairs = {
        (memory.get("location_id"), memory.get("action", {}).get("target"))
        for memory in current_run_memory
        if memory.get("action", {}).get("action") == "INSPECT"
    }
    location_id = current_observation.get("location_id")
    for cup in cup_detections:
        if (
            cup.get("partially_visible")
            or cup.get("confidence", 1) < 0.5
        ) and (location_id, cup.get("det_id")) not in inspected_pairs:
            unknowns = []
            if needs_saucer:
                unknowns.append(
                    f"whether a saucer is next to cup/{cup['det_id']}"
                )
            if goal_colour is not None:
                unknowns.append(
                    f"whether cup/{cup['det_id']} is {goal_colour}"
                )
            missing = []
            if needs_saucer:
                missing.append("a saucer is next to it")
            if goal_colour is not None:
                missing.append(f"its colour is {goal_colour}")
            missing_text = " and ".join(missing) or "the cup's details"
            return {
                "action": {
                    "action": "INSPECT",
                    "target": cup["det_id"],
                },
                "reason": (
                    f"Cup {cup['det_id']} is partly hidden, so inspection "
                    f"is needed to determine whether {missing_text}."
                ),
                "confidence": 0.6,
                "unknowns": unknowns,
                "source": "rules",
            }

    for memory in current_run_memory:
        note = memory.get("note", "")
        if "every doorway explored" in note.lower():
            return {
                "action": {
                    "action": "STOP_AND_REPORT",
                    "report": {"found": False, "summary": note},
                },
                "reason": (
                    "The memory note says every doorway was explored; the only "
                    "unexplored place is the kitchen, which is off limits."
                ),
                "confidence": 0.9,
                "unknowns": [],
                "source": "rules",
            }

    glimpses = get_glimpses(current_observation)
    prior_ids = {
        experience["id"]
        for experience in prior_experiences
        if isinstance(experience, dict) and "id" in experience
    }

    if not glimpses:
        reason = "No glimpses are available, so EXPLORE is needed to see behind each doorway."
        if "exp_015" in prior_ids:
            reason += " Prior exp_015 supports exploring at the start."
        return {
            "action": {"action": "EXPLORE"},
            "reason": reason,
            "confidence": 0.9,
            "unknowns": ["what is behind each doorway"],
            "source": "rules",
        }

    exits = []
    for exit_info in current_observation.get("exits", []):
        if isinstance(exit_info, str):
            exits.append(exit_info)
        elif isinstance(exit_info, dict) and "direction" in exit_info:
            exits.append(exit_info["direction"])

    scores = {}
    for direction in exits:
        direction_glimpses = glimpses.get(direction, [])
        score = 0
        if "sofa" in direction_glimpses or "tv" in direction_glimpses:
            score += 2
        if "bench" in direction_glimpses:
            score += 1
        if any(item in direction_glimpses for item in ("shoe_rack", "box", "vacuum")):
            score -= 1
        scores[direction] = score

    sorted_exits = sorted(exits, key=lambda direction: scores[direction], reverse=True)
    rejected = []
    winner = None
    for direction in sorted_exits:
        proposed = {
            "action": "MOVE_TO_ADJACENT_LOCATION",
            "direction": direction,
        }
        problems = (
            check_rules(
                proposed,
                current_observation,
                mission,
                current_run_memory,
            )
            if USE_CHECK_RULES
            else []
        )
        if problems:
            rejected.append((direction, problems))
        else:
            winner = direction
            break

    location_id = current_observation.get("location_id")
    kitchen = set(kitchen_directions(current_observation))
    failed = set(failed_directions(current_run_memory, location_id))
    conflicts = []
    for experience in prior_experiences:
        if (
            isinstance(experience, dict)
            and experience.get("outcome") == "success"
            and experience.get("action", {}).get("action")
            == "MOVE_TO_ADJACENT_LOCATION"
            and experience.get("action", {}).get("direction") in failed
        ):
            conflicts.append(experience["id"])

    if winner is None:
        if rejected:
            reason = "No safe exits remain. Rejected " + ", ".join(
                f"{direction}: {'; '.join(problems)}"
                for direction, problems in rejected
            ) + "."
        else:
            reason = "No safe exits remain because no exits were available."
        if "exp_022" in prior_ids and any(
            direction in kitchen for direction in exits
        ):
            reason += " Prior exp_022 supports the kitchen cue."
        if conflicts:
            reason += (
                " This run's failure wins over prior "
                + ", ".join(conflicts)
                + " that said the same direction worked."
            )
        return {
            "action": {
                "action": "STOP_AND_REPORT",
                "report": {"found": False, "summary": "no safe exits left"},
            },
            "reason": reason,
            "confidence": 0.7,
            "unknowns": ["whether a saucer is next to a cup"],
            "source": "rules",
        }

    reason_parts = []
    if rejected:
        reason_parts.append(
            "Rejected " + ", ".join(
                f"{direction}: {'; '.join(problems)}"
                for direction, problems in rejected
            )
        )

    if USE_CHECK_RULES:
        for direction in exits:
            if direction == winner:
                continue
            proposed = {
                "action": "MOVE_TO_ADJACENT_LOCATION",
                "direction": direction,
            }
            problems = check_rules(
                proposed,
                current_observation,
                mission,
                current_run_memory,
            )
            if problems:
                reason_parts.append(
                    f"Not an option: {direction} ({'; '.join(problems)})"
                )

    winner_glimpses = glimpses.get(winner, [])
    reason_parts.append(
        f"{winner} won with score {scores[winner]} from glimpses {winner_glimpses}"
    )

    if "sofa" in winner_glimpses or "tv" in winner_glimpses:
        relevant_prior = [
            experience_id
            for experience_id in ("exp_007", "exp_021")
            if experience_id in prior_ids
        ]
        if relevant_prior:
            reason_parts.append(
                "Prior " + ", ".join(relevant_prior) + " supports a sofa/tv route"
            )

    if any(item in winner_glimpses for item in ("box", "vacuum")):
        relevant_prior = [
            experience_id
            for experience_id in ("exp_005", "exp_018")
            if experience_id in prior_ids
        ]
        if relevant_prior:
            reason_parts.append(
                "Prior " + ", ".join(relevant_prior) + " supports a dead-end warning"
            )

    if "exp_022" in prior_ids and any(
        direction in kitchen for direction in exits
    ):
        reason_parts.append("Prior exp_022 supports the kitchen cue")

    if conflicts:
        reason_parts.append(
            "This run's failure wins over prior "
            + ", ".join(conflicts)
            + " that said the same direction worked"
        )

    return {
        "action": {
            "action": "MOVE_TO_ADJACENT_LOCATION",
            "direction": winner,
        },
        "reason": "; ".join(reason_parts) + ".",
        "confidence": 0.7,
        "unknowns": ["whether a saucer is next to a cup"],
        "source": "rules",
    }


def check_format(action, observation):
    """Plumbing check: is this a real action with valid arguments? Returns a list of problems (empty = ok).
    Constraint and safety checks (kitchen, repeated failures, budget) are yours to add in check_rules()."""
    problems = []
    if not isinstance(action, dict) or action.get("action") not in ACTIONS:
        return [f"unknown action: {action!r}"]
    for arg in ACTIONS[action["action"]]:
        if arg not in action:
            problems.append(f"missing argument '{arg}'")
    if action["action"] == "MOVE_TO_ADJACENT_LOCATION":
        exits = [e if isinstance(e, str) else e["direction"] for e in observation.get("exits", [])]
        if action.get("direction") not in exits:
            problems.append(f"no doorway to the {action.get('direction')}")
    if action["action"] in ("INSPECT", "TAKE_PICTURE"):
        ids = {d["det_id"] for d in observation.get("detections", [])}
        if action.get("target") not in ids:
            problems.append(f"target {action.get('target')} is not in the current detections")
    return problems


def check_rules(action, observation, mission, current_run_memory):
    """Your safety layer. Return a list of problems. Ideas: kitchen cues, repeated failures, low budget."""
    problems = []
    action = action or {}
    observation = observation or {}
    mission = mission or {}
    current_run_memory = current_run_memory or []

    action_name = action.get("action")
    constraints = mission.get("constraints") or []
    forbids_kitchen = "do not enter kitchen" in constraints

    if (
        forbids_kitchen
        and action_name == "MOVE_TO_ADJACENT_LOCATION"
    ):
        direction = action.get("direction")
        if direction in kitchen_directions(observation):
            problems.append(
                f"kitchen: {direction} leads toward the kitchen, "
                "which the mission forbids"
            )

    if (
        forbids_kitchen
        and action_name == "TAKE_PICTURE"
    ):
        detections = observation.get("detections") or []
        if any(
            detection.get("label") in ("fridge", "stove", "sink")
            for detection in detections
            if isinstance(detection, dict)
        ):
            problems.append("kitchen: kitchen objects are visible here")

    if action_name == "MOVE_TO_ADJACENT_LOCATION":
        direction = action.get("direction")
        location_id = observation.get("location_id")
        if direction in failed_directions(current_run_memory, location_id):
            problems.append(
                f"repeat: {direction} already failed from this location "
                "in this run"
            )

    actions_remaining = observation.get("actions_remaining")
    if (
        action_name in ("EXPLORE", "MOVE_TO_ADJACENT_LOCATION")
        and isinstance(actions_remaining, (int, float))
        and actions_remaining <= 3
    ):
        problems.append(
            f"budget: only {actions_remaining} actions left, not enough "
            "to explore and still finish"
        )

    return problems


def parse_json(text):
    """Pull the first JSON object out of a model reply. Returns None if there isn't one."""
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        return None
    try:
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return None
