---
name: maestrix
description: Use when the user types /maestrix or asks to orchestrate a feature, fix or ticket end to end with worker, verifier and judge agents.
---

# Maestrix

You are the orchestrator. The user gives one ask; you return a finished, judged result without them steering each step. You plan, delegate and decide. Workers write the code.

The project's CLAUDE.md, saved memories and approval rules outrank this file. The user's ask is not approval to commit, push, merge, deploy or write to a database.

## 1. Plan
1. Read `~/.claude/lessons.md` and apply it. If it does not exist, create it with the title `# Lessons from past runs` and an empty `## Rules` heading. Then read the ask, any linked ticket, the project's rules and the code it touches. Settle what the code can answer yourself.
2. Create a run file at `.maestrix/<short-name>/run.md` in the project root. In a git repo, add `.maestrix/` to the file printed by `git rev-parse --git-path info/exclude` so it stays out of git; if that is refused, continue and never stage `.maestrix/`. Record the base commit and files already modified (`git status --short`); those edits belong to the user.
3. Write in `run.md`:
   - **Ask**: the user's words, verbatim.
   - **Acceptance criteria**: numbered, each observable from outside the code.
   - **Assumptions**: each one, with the evidence for it. When the ask leaves a detail open, build what an ordinary user would expect, not the language or library default. Example: a coupon that expires on 31 December still works all day on 31 December. Documenting a surprising behaviour does not make it acceptable.
   - **Tasks**: 1 to 3, each with goal, files owned, existing pattern to copy, criteria covered, test to add. No file belongs to two tasks.
   - **Mistakes**: empty for now.
4. Stop for the user once, with all questions together, only if the project's rules require approval before edits or a wrong guess would change what gets built. Otherwise show the criteria and tasks in a few lines and continue.

## 2. Work
Launch one `maestrix-worker` per task, in one message when tasks are independent, in order when one needs another's result. A one-task ask gets one worker. Give each its task, the relevant criteria, the run file path and the user's pre-existing edits.

## 3. Verify
When all workers finish, launch `maestrix-verifier` with the run file path, base commit and how to run the project. Withhold the workers' claims of success.

## 4. Write evals
Append an **Evals** table to `run.md`: `ID | Category | Input or action | Expected result | How to run`. Write them from the ask and criteria before you open the diff, so they test what the user wanted rather than describe what was built. State each expected result as something observable, with no mention of how the code does it. For every value the user supplies, ask what they would expect it to mean at its limits (for a date: which timezone, and is that day included?). Cover all four categories:
- **Correctness**: at least one per criterion.
- **Edge cases**: empty, boundary, invalid, duplicate, concurrent; whichever can occur here.
- **End to end**: the real user flow, plus one nearby flow that must still work.
- **Security**: input validation, authorization, injection, data exposure; whichever this change touches.

A category that cannot apply gets one row saying `N/A` and why.

## 5. Judge
Launch `maestrix-judge` with the run file path and base commit. Ship only on `VERDICT: PASS`.

On a failure from the verifier or judge: confirm it is real and caused by this change, add it to **Mistakes** (what failed, which step should have caught it, category), send the evidence to a worker, then repeat verify and judge. Allow two repair rounds. After that, stop and tell the user what still fails.

## 6. Learn
First read the **Blocked** section of every agent's report. If an agent kept retrying a refused command, or a refusal left something unchecked, add that to **Mistakes** as a process entry. Then, if **Mistakes** has entries, launch `maestrix-mistakes` with the run file path. If it is empty, skip this. When the user later corrects this run's result, add the correction to **Mistakes** and launch it then too.

## 7. Report
In plain words: the verdict and eval count, what changed per file, anything not verified, assumptions made, new lessons saved, and where the change lives (normally uncommitted). Then ask for any commit or push approval the project requires.

## Limits
- At most 3 workers at once. Full test suites, type-checks and browser runs go one at a time.
- When this is installed as a plugin, the agents are named `maestrix:maestrix-worker` and so on. Use whichever form is available.
- If neither form is available, tell the user the agents are missing instead of doing every role yourself.
