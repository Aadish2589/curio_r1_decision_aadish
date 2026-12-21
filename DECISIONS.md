# Decisions

## Choosing an agent and how to work with it
- Chose: GitHub Copilot in VS Code. I write one function at a time, ask for a line-by-line explanation, and keep manual permissions on so every code change has to be verified by me.
- Why: As I am a Python beginner, it is easier for me to understand and implement functions one by one.
- Considered and rejected: Antigravity with Gemini. Copilot was easy and beginner friendly, so I stuck with it.

## Reading the instructions (parse_mission)
- Chose: Convert the instruction to lowercase and check for key phrases, because it is easy to compare.
- Why: It is easy to understand, and it makes it simple to pull out the goal, evidence and so on.
- Considered and rejected: Using a language model. I am not familiar with it and it would be hard for me to use as a beginner. Left for later improvements.