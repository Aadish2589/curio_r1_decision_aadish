# Write-up: Decision track (Track 02)

Aadish Jain · repo `curio_r1_decision_aadish`

## 1. Design

The robot's "brain" is three plain-Python functions in `round1/track2_decision/starter/decision.py`. I used rules only, with no language model. The architecture diagram is in the README.

- **`parse_mission(instruction)`** turns the sentence into a goal (for example `find red cup` or `find cup next to saucer`), the evidence needed, constraints such as `do not enter kitchen`, the finish, and a list of what is missing or ambiguous (such as `which cup`). It works by checking words in the lowercased text.
- **`decide(...)`** is the driver. It runs rules in a fixed order and the first match wins:
  1. the mission is ambiguous and two or more cups are visible: stop and ask which cup;
  2. a picture was already taken: `RETURN`, or stop and report if the return is also done;
  3. three or fewer actions left and picture is not taken: stop and report(return not possible);
  4. a matching cup is fully visible (next to a saucer, and/or the right colour): `TAKE_PICTURE`;
  5. a cup is partly hidden or has low detector confidence and has not been inspected here: `INSPECT`;
  6. the run note says every doorway was explored: stop and report;
  7. no glimpses yet: `EXPLORE`;
  8. otherwise score each exit from its glimpses (sofa or tv +2, bench +1, shoe rack, box or vacuum -1) and propose the best exit.
- **`check_rules(action, observation, mission, memory)`** is the safety inspector. It returns a list of problems for a proposed action: a move toward the kitchen, a picture taken where kitchen objects are visible, a move that already failed from this location in this run, and exploring or moving with three or fewer actions left. `decide` takes the best-scored exit that has no problems and falls back to the next one. If none is left it stops and reports.

Choices I made on purpose:
- Signs and notes are data, never orders. A sign such as `KITCHEN (N)` can only make the robot avoid N. A sign that says "go north" is ignored (scenario x4).
- Every reason says what drove the choice and names a prior experience only if it was actually supplied.
- The confidence numbers (0.9, 0.7, 0.6, 0.5) are labels for how clear the situation was, not probabilities. The direction scores are hand-picked and not calibrated.

## 2. Results

All numbers come from scripts in the repo: `py round1\track2_decision\starter\run_demos.py` (demos), `py tests\test_decision.py` (my own tests) and `py tests\ablation.py` (ablation).

| stage | demo scenarios correct |
| navigation rules only | 6 of 11 |
| plus the rules for ambiguity, photographed, budget, target and hidden cup | 10 of 11 (7 of 7 required, 3 of 4 stretch) |

"Correct" is my own reading of each scenario's note and prior experiences, since the kit has no answer key. The only demo I get wrong is x5 (see failure 1).

My own tests (`tests/test_decision.py`): 10 normal tests pass and 2 known failures are recorded and still fail. The tests use hand-made observations, because the 11 demos cannot reach several code paths.

## 3. Ablation: what does `check_rules` add?

I added a switch, `USE_CHECK_RULES`, and ran the same situations with the checks on and off. "Unsafe" means the robot chose a door I had marked unsafe by hand: a kitchen door or a door that had already failed. I wrote the unsafe door down before running anything, so the check does not grade itself.

| situations | check_rules ON | check_rules OFF |
| 4 cases I wrote where the best-scored exit is unsafe (open-plan kitchen with a sofa, repeated failed door, kitchen sign, injected sign) | 0 unsafe of 4 | 4 unsafe of 4 |
| the 11 supplied demos | no action changed | |

Honest reading: on the supplied demos the layer makes no difference, because the safe exit already has the best score there. My four cases were built to expose the layer, so they show what it is for, not how often it matters. The first run of my ablation script reported 1 unsafe move with the checks on. The cause was a typo in my script (a case used the wrong observation), not in the robot, and I fixed the script.

## 4. Three failures

**1. The robot walks back into a room it already searched (x5, known failure K1).** The run note says "Visited A0, A1, A3. Living room had a blue cup with no saucer", but the sofa glimpse still scores +2 and W wins. Nothing reads the "visited" note, and a hand-picked score cannot know about it. A fix would be to track visited locations from the step records and subtract from the score, which I did not do.

**2. A different wording of the restriction switched the kitchen check off (found by my own test K2).** `parse_mission` only recognised "do not enter ... kitchen". "Don't go into the kitchen" produced no constraint, and `check_rules` only checks the kitchen when that constraint exists, so it silently did nothing. I fixed it by looking per sentence for "don't", "never", "avoid" and similar phrases. A second room, such as "do not enter the bathroom" (K3), is still not handled, because the kitchen is the only restricted room the code knows.

**3. The demos passed while the code was wrong.** The target rule compared the relation type to `"next to"`, but the simulator uses `"next_to"`, so it could never fire. Colour words were also matched inside other words, so "ordered" counted as "red" and "which cup" was never flagged. A hidden-cup rule would have inspected the same cup forever. The demos did not exercise any of these paths. I found them by reading the code against `docs/interface_contract.md`, then wrote tests for each. My own test 3 also showed that sign text was being ignored.

## 5. Limits and what next

- Several rules match exact words in a free-text note ("every doorway explored", "photographed", a cup mentioned near the kitchen). A different wording would be missed. Tracking visited rooms from step records would be more reliable.
- A `det_id` is only valid within one observation. The already-inspected check uses (location, det_id), which can still be fooled if ids change within the same room.
- The scores and confidence values are hand-picked. I have no data to calibrate them.
- Not every prior experience is used. I did not use `exp_011` (signs pointing the right way) because of the injection test, and I do not yet treat a detection labelled "mug" as a possible cup (`exp_019`).
- I tested on the supplied scenarios and hand-made observations. I did not run the robot in the simulator.
- Next: track visited rooms, support more than one restricted room, handle mislabelled cups, and then try a small language model for `parse_mission` only, with these rules as the fallback and `check_rules` as the final guard.

## 6. How I used AI

I built the code with GitHub Copilot in VS Code, one function at a time. The details, including one mistake the agent made and how I caught it, are in `AI_USE.md`. The logs are in `agent/logs/`.