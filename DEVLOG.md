## 2026-12-21
- Did: Installed Python 3.15 and Git, created the GitHub repo and pushed the kit. Set up VS Code with Copilot (Agent mode) and an agent instructions file. Implemented parse_mission() with Copilot and tested it on three instructions.
- Broke / got stuck on: The first push was rejected (GH007) because my commit email was private on GitHub, so I switched to the noreply address and amended my first commit before pushing.
- Next: helper functions (get_glimpses, kitchen_directions, failed_directions), then decide() and check_rules().
- Known limitation: parse_mission only handles one restriction, worded like "do not enter ... kitchen".


## 2026-12-22
- Did: Added helper functions, implemented decide() altough it has bugs like it wont work for anything other than find cup next to saucer
- Broke / got stuck on: noticed that in the decide() fun in setting up the rule i messed up and set it up so that the function just inspects a cup repeatedly if the cup is hidden and does not check if it has been already inspected
- Next: gona edit the parse_mission() function so that it returns the colour too in the goal. Then, get back to decide() and edit it a little according to the colour restriction.

- Did (added, written late): Round 1 navigation rules scored 6 of 11 on the demos. Round 2 added the rules for ambiguity, already photographed, low budget, target visible, hidden cup and everything explored, which brought it to 10 of 11. The one wrong demo is x5, where the robot goes back to the living room it already visited.
- Broke / got stuck on (added): Found by reading the code : the relation name was "next to" but the simulator uses "next_to", so the target rule could never fire. None of the 11 demos could show this.

## 2026-12-23 (written late in the day)
- Did: parse_mission now puts the colour in the goal, and the target rule works for "red cup" as well as "cup next to saucer". Colour words are matched as whole words. The colour list is defined once. The already-inspected check now uses (location, det_id), because a det_id is only valid inside one observation. Wrote check_rules (kitchen, repeated failed move, low budget). Restructured decide() so it ranks the exits by score and check_rules approves or rejects them, with a switch USE_CHECK_RULES for the ablation. Reasons now list every exit that is not an option and why. Wrote my own tests in tests/test_decision.py.
- Broke / got stuck on: Colour words matched inside other words, so "ordered" counted as "red" and "which cup" was never flagged. My own test 3 failed because kitchen_directions ignored sign text; the demo s5 had hidden this because its glimpses also showed a fridge. Fixed it so a sign like "KITCHEN (N)" is read as a warning, never as an instruction. Test 2 failed because I forgot to pass the memory to the test, which was my mistake and not the code's.
- Next: add the three known-failure tests (x5 revisit, "Don't go into the kitchen", two restricted rooms), fix the "Don't go into the kitchen" case in parse_mission, run the ablation with and without check_rules.
- Known limitations: parse_mission only knows the kitchen as a restricted room and only some phrasings of the restriction. The robot does not use the "Visited ..." note, so it can walk back into a room it already searched. A few rules rely on exact words in a note ("every doorway explored", "photographed").