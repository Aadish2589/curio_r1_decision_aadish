# Agent setup

## Tools
- Agent and model: GitHub Copilot, Agent mode (manual permissions on), model "Copilot Fusion"
- Editor and extensions: Visual Studio Code 1.151.1; GitHub Copilot / Copilot Chat; Python
- Python version: 3.15.3 (Windows)

## Recreate the environment
Exact commands, from a fresh clone (Windows Command Prompt):

```bash
git clone https://github.com/Aadish2589/curio_r1_decision_aadish.git
cd curio_r1_decision_aadish
py -m pip install -r requirements.txt
py smoke_test.py
cd round1\track2_decision
py starter\run_demos.py
```

## Agent instructions and config
List every system instruction, rules file and config file the agent used, with its path.
Keep each file where the agent reads it.

| file | what it tells the agent |
|---|---|
| .github/copilot-instructions.md | Only edit decision.py, rules-only plain Python, keep function names and formats, explain simply (I'm a beginner), never edit the data files |

## Logs
Raw chat exports are in agent/logs/, one file per session, named by date.

## Screen recording
Link (about 5-10 minutes, fast-forwarded or highlighted, briefly narrated): add at the end