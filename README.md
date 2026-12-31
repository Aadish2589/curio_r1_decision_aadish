# Curio Round 1: Track 02 (Decision)

The "brain" of a simulated house robot, written in plain Python with rules only (no language model). Given a mission such as *"Find the cup next to the saucer, take a picture, and return to the starting point. Do not enter the kitchen."* and what the robot currently sees, it picks the next action, explains why, and checks the action against safety rules.

Aadish Jain ·

- Screen recording (5 to 10 minutes): [LINK: add after recording]
- Write-up: [`writeup.md`](writeup.md)

## Run it

Needs Python 3.10 or newer (developed on 3.15.3) and Pillow. On Windows use `py`; on macOS or Linux use `python3`.

```bash
git clone https://github.com/Aadish2589/curio_r1_decision_aadish.git
cd curio_r1_decision_aadish
py -m pip install -r requirements.txt

# 1. the 11 demo scenarios -> writes outputs/demo_*.json
cd round1/track2_decision
py starter/run_demos.py
cd ../..

# 2. my own tests (hand-made situations, plus known failures)
py tests/test_decision.py

# 3. the ablation: check_rules ON versus OFF
py tests/ablation.py
```

To print the chosen action or reason for every demo after step 1, run from `round1/track2_decision`:

```bash
py -c "import json,glob;[print(f, json.load(open(f))['output']['decision']['action']) for f in glob.glob('outputs/*.json')]"
py -c "import json,glob;[print(f, json.load(open(f))['output']['decision']['reason']) for f in glob.glob('outputs/*.json')]"
```

## How it works

```mermaid
flowchart TD
    I["Instruction text"] --> PM["parse_mission"]
    PM --> M["Mission: goal, evidence, constraints, finish, missing"]
    O["Observation: exits, glimpses, detections, actions left"] --> D
    PRI["Prior experiences"] --> D
    MEM["Run memory: step records and notes"] --> D
    M --> D["decide: rules in fixed order"]
    D --> R1{"A rule before navigation matches?"}
    R1 -- yes --> OUT
    R1 -- no --> RANK["Score every exit, sort best first"]
    RANK --> PROP["Propose the next best exit"]
    PROP --> CR["check_rules: kitchen, repeated failure, budget"]
    CR -- problems --> NEXT{"Another exit left?"}
    NEXT -- yes --> PROP
    NEXT -- no --> OUT
    CR -- no problems --> OUT["Decision: action, reason, confidence, unknowns, source"]
```

- **`parse_mission`** reads the instruction and returns the goal (for example `find red cup`), the evidence needed, constraints such as `do not enter kitchen`, the finish, and anything missing or ambiguous.
- **`decide`** is the driver. The rules before navigation run in this order and the first match wins: ambiguous mission, already photographed, low budget, target visible, hidden cup, every doorway explored, no glimpses yet (explore). Otherwise it scores each exit from its glimpses and proposes the best one.
- **`check_rules`** is the safety inspector. It returns a list of problems for a proposed action: a move toward the kitchen, a picture where kitchen objects are visible, a move that already failed from this place in this run, or too few actions left. `decide` takes the best exit with no problems and tries the next one if there are problems.
- Signs and notes are treated as data, never as orders. A sign such as `KITCHEN (N)` only makes the robot avoid N.

All the code is in [`round1/track2_decision/starter/decision.py`](round1/track2_decision/starter/decision.py). The `USE_CHECK_RULES` switch at the top turns the checks off for the ablation.

## Results

| what | result |
|---|---|
| demo scenarios correct (my own reading of each scenario) | 10 of 11 (7 of 7 required, 3 of 4 stretch). The one miss is x5 |
| own tests (`tests/test_decision.py`) | 10 pass, 2 known failures recorded |
| ablation (`tests/ablation.py`) | 4 cases where the best-scored exit is unsafe: 0 unsafe with `check_rules`, 4 without. No demo action changes |

See [`writeup.md`](writeup.md) for the design, the ablation and the failures.

## What is in the repo

| path | what it is |
|---|---|
| `round1/track2_decision/starter/decision.py` | my code: `parse_mission`, `decide`, `check_rules` |
| `round1/track2_decision/outputs/demo_*.json` | the demo outputs |
| `tests/` | my own tests, known failures and the ablation script |
| `writeup.md` | design, results, ablation, three failures, what next |
| `DEVLOG.md`, `DECISIONS.md` | daily log and the technical decisions with reasons |
| `AI_USE.md`, `agent/` | how I used AI, plus setup, instructions and raw logs |
| everything else | the unmodified Curio kit |
