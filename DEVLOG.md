## 2026-12-21
- Did: Installed Python 3.15 and Git, created the GitHub repo and pushed the kit. Set up VS Code with Copilot (Agent mode) and an agent instructions file. Implemented parse_mission() with Copilot and tested it on three instructions.
- Broke / got stuck on: The first push was rejected (GH007) because my commit email was private on GitHub, so I switched to the noreply address and amended my first commit before pushing.
- Next: helper functions (get_glimpses, kitchen_directions, failed_directions), then decide() and check_rules().
- Known limitation: parse_mission only handles one restriction, worded like "do not enter ... kitchen".


## 2026-12-21
- Did: Added helper functions, implemented decide() altough it has bugs like it wont work for anything other than find cup next to saucer
- Broke / got stuck on: noticed that in the decide() fun in setting up the rule i messed up and set it up so that the function just inspects a cup repeatedly if the cup is hidden and does not check if it has been already inspected
- Next: gona edit the parse_mission() function so that it returns the colour too in the goal. then, get back to decide() and edit it a little according to the colour restriction.