# AI use

I built the Decision track (Track 02) with GitHub Copilot in VS Code, it wrote and edited the code. My raw logs, agent instructions and setup are in `agent/` (see `agent/SETUP.md`).

| agent and model | what you used it for | which files / parts |
|---|---|---|
| GitHub Copilot, VS Code Agent mode (model: Copilot Fusion) | Wrote and edited the code, one function at a time, from prompts I wrote. I read each diff before pressing Keep. | `parse_mission`, the helper functions (`get_glimpses`, `kitchen_directions`, `failed_directions`), the rules in `decide()`, `check_rules()` and the propose-then-check restructure in `round1/track2_decision/starter/decision.py`; tests 6 to 9 in `tests/test_decision.py` [CHECK: also K1 to K3 and `tests/check_helpers.py`?] |

No model or mock was used inside the robot. `decide()` is rules only.

How you split the work before handing it to the agent:

I first decided what the robot has to do: parse the mission, choose an action from the scenario, and check the action against the rules. I then split it into small steps and gave Copilot one function at a time, instead of one big prompt: `parse_mission`, then helpers, then the navigation rules, then the rules for ambiguity, photographing, budget and hidden cups, then colour, then `check_rules`, then moving the kitchen and repeat checks out of `decide()` so they live in `check_rules()`. I put the project rules in `.github/copilot-instructions.md` (only edit `decision.py`, rules only, keep the return formats, explain simply). After every step I ran `run_demos.py` and compared the actions with what I expected by hand, then committed. I chose the design myself (decide as the driver, `check_rules` as the safety inspector, a `USE_CHECK_RULES` switch so I could run an ablation).

One thing the agent got wrong, and how you caught it:

The hidden-cup rule would have inspected the same cup forever. It inspected whenever the run memory was not empty and never checked whether that cup had already been inspected. Part of it was my fault, since the line in my prompt was garbled, and Copilot followed it. I caught it by reading the generated code before committing and fixed it with a follow-up prompt. After that, reviewing the code turned up two more problems that the 11 demos could not show. The relation name was `"next to"` but the simulator uses `"next_to"`, so the rule that photographs the target could never fire. Colour words were matched inside other words, so "ordered" counted as "red". Then my own test 3 failed because `kitchen_directions` ignored the text on signs (the demo s5 had hidden this because its glimpses showed a fridge too). I fixed each with a small prompt and kept a test for it.

One part you wrote or rewrote fully yourself, and why:

`tests/ablation.py` and tests 1 to 5 in `tests/test_decision.py`. I wanted to understand how to test the robot without asking an AI for the answer. I decided the unsafe door for each case by hand before running anything. The first run of the ablation said 1 unsafe move with `check_rules` on, when I expected 0. The cause was a typo in my own script (case 3 used the wrong observation, and the sign label was misspelled). I fixed my script and not the code, then got 0 of 4 on and 4 of 4 off.

If you used a mock instead of a real model (Decision track), say which behaviour you tested without one:

I used no model and no mock. Everything was tested with plain Python rules. The demos, my own tests and the ablation run with no model and no network.