"""Track 2 starter. Output checking and the LLM plumbing are done. The decisions are yours.

You may use rules only, a model only, or both. Keep decide()'s inputs and outputs for Round 2.
"""
import json

ACTIONS = {
    "EXPLORE": [],
    "MOVE_TO_ADJACENT_LOCATION": ["direction"],
    "INSPECT": ["target"],
    "TAKE_PICTURE": ["target"],
    "RETURN": [],
    "STOP_AND_REPORT": ["report"],
}


def parse_mission(instruction):
    """-> {"goal", "required_evidence", "constraints": [...], "finish", "missing_or_ambiguous": [...]}"""
    text = instruction.lower()

    goal = ""
    if "cup" in text:
        goal = "find cup"
        if "saucer" in text and "next to" in text:
            goal = "find cup next to saucer"

    required_evidence = ""
    if "picture" in text or "photo" in text:
        required_evidence = "photo"

    constraints = []
    if "do not enter" in text and "kitchen" in text:
        constraints.append("do not enter kitchen")

    finish = ""
    if "return" in text and "start" in text:
        finish = "return to start"

    missing_or_ambiguous = []
    if "return" not in text:
        missing_or_ambiguous.append("whether to return")

    colours = (
        "red", "blue", "green", "yellow", "black", "white",
        "orange", "purple", "pink", "brown", "gray", "grey",
    )
    if "the cup" in text and "saucer" not in text:
        if not any(colour in text for colour in colours):
            missing_or_ambiguous.append("which cup")

    return {
        "goal": goal,
        "required_evidence": required_evidence,
        "constraints": constraints,
        "finish": finish,
        "missing_or_ambiguous": missing_or_ambiguous,
    }


def decide(instruction, current_observation, prior_experiences, current_run_memory):
    """-> {"action": {...}, "reason": str, "confidence": float, "unknowns": [str, ...], "source": "llm"|"rules"|"fallback"}
    unknowns: what you still don't know that matters, e.g. "whether a saucer is next to d1"."""
    raise NotImplementedError("decide")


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
    raise NotImplementedError("check_rules")


def parse_json(text):
    """Pull the first JSON object out of a model reply. Returns None if there isn't one."""
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        return None
    try:
        return json.loads(text[start:end + 1])
    except json.JSONDecodeError:
        return None
