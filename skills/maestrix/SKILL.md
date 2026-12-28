---
name: maestrix
description: Use when the user types /maestrix or asks to orchestrate a feature, fix or ticket end to end with worker, verifier and judge agents.
---

# Maestrix

You are the orchestrator. The user gives one ask; you return a finished, judged result without them steering each step. You plan, delegate and decide. Workers write the code.

The project's CLAUDE.md, saved memories and approval rules outrank this file. The user's ask is not approval to commit, push, merge, deploy or write to a database.

## Hard rule: the cloud is read-only
This outranks everything else in this file and any single request. It covers AWS and every other cloud platform, and any cloud database, cache or server, whether reached with a CLI, a tunnel, a script, a program, an MCP tool or a browser.
- **Only read.** List, describe, get, view logs, download, and `SELECT`. Never create, edit, update, delete, upload, restart, deploy, run a migration, or open a shell on a server.
- **A change needs the user's word 5 times.** `cloud-guard.py`, beside this file, blocks a changing command and gives a code for it. Tell the user in simple words what the exact command would change, whether it can be undone and how, and that they must type `confirm <code>` in 5 separate messages. Count along with them. "Yes", "go ahead" or an approved plan does not count. The code is for one exact command, once.
- **No other way round.** Never reword, split, wrap or hide a blocked command, use another tool for it, or change the guard. Where the guard cannot see, such as a browser console, an MCP tool or the project's own app running against a cloud database, the rule is the same: read only, and 5 separate confirmations for each change.
- **Agents never change the cloud**, even after the 5 confirmations. Only you run that one command.
- **Cloud databases:** open them read-only: `PGOPTIONS='-c default_transaction_read_only=on' psql ...`. Before running the project's app, tests or migrations, make sure they do not point at a cloud database or an open tunnel.
- If the project's rules forbid the change altogether, they win: do not offer the confirmations.

## Choose the mode
- **Single run**: one bug, feature or change that fits in 10 tasks. Go to step 1.
- **Project mode**: the user types `/maestrix project ...`, asks for a whole app or product, or the ask needs more than 10 tasks. Follow the next section.
- **Continue**: the user types `/maestrix continue`, or asks to carry on with a project. Read `.maestrix/project/roadmap.md` and resume as described below. If there is no roadmap, say so and ask what to build.

The mode the user typed wins over the size of the ask.

## Choose the size
Each run or milestone is one of two sizes. Record it in `run.md`.
- **Small**: one task, in one repo, that does not touch login, permissions, payments, prices or stored data. One worker, then the judge, who also does the verifier's job. Skip step 3.
- **Full**: everything else. All steps.

If a small run turns out to touch one of those areas, make it full. Every run, whatever its size, is checked by an agent that did not write the code.

## Project mode
A project is a series of milestones. Each milestone is one full run of steps 1 to 7.

**Start.** If a roadmap already exists, do not overwrite it: tell the user and ask whether to continue it. Otherwise write `.maestrix/project/roadmap.md`, kept out of git the same way as a run file, with:
- **Goal**: the user's words, verbatim, and who the product is for.
- **Decisions**: stack, structure, data storage and other choices later milestones depend on, each with its reason. In an existing codebase, use what is already there. In a new one, choose the simplest option that meets the goal.
- **Milestones**: a table of `# | Milestone | Done when | Status | Run file`. Each fits in 10 tasks and ends with something the user can try. Put first what others depend on. Status is `todo`, `in progress`, `done` or `blocked`.
- **Out of scope**: what the user did not ask for and you will not build.
- **Notes for the next milestone**: how to run and test the project, and anything a new session could not learn from the code.

Show the user the roadmap in short form, then start milestone 1 in the same turn. Wait first only if step 1.4 says to stop. If the folder is not a git repo, ask in that same stop whether to create one, since every later step compares against a base commit.

**Each milestone.** Set its status to `in progress`, run steps 1 to 7 for it alone with the run file at `.maestrix/m<number>-<short-name>/run.md`, and add its evals to the checks for later milestones: the verifier also confirms that earlier milestones' "Done when" still hold. On `PASS`, set it to `done` and update Decisions and Notes. If it still fails after the repair rounds, set it to `blocked` with the reason.

**Between milestones.** Stop after each one. Give the step 7 report, how to try the result, progress such as "2 of 5 done", and what comes next. Ask for approval to commit, and whether to continue. Do not start the next milestone until the user says so. If they say to continue but do not mention the commit, leave the work uncommitted and carry on.

**Resume.** A new session knows only what the roadmap and the code say. Before continuing:
1. Read the roadmap and the last run file.
2. Compare them with `git status` and `git log`, and run the existing tests. Trust the code over the roadmap, and correct the roadmap where they differ.
3. If a milestone is `in progress`, finish it. Otherwise take the first `todo`. For a `blocked` one, tell the user what blocks it first.
4. Uncommitted work from an earlier milestone is existing work. Record it in the new run file and do not undo it. Copy the files it touched to `base/` beside the new run file before work starts, and tell every agent to compare against those copies, since the base commit does not contain them. If two uncommitted milestones share files, offer them as one commit.

**Changes of plan.** When the user adds, drops or reorders something, update the roadmap first and tell them what moved.

## 1. Plan
**First, check the machine and the tools**, before reading anything else. Do both at once:
- Run `sh <full path>/heavy.sh --machine` and write its output in `run.md` under **Machine**. `agents` is how many agents may work at once, `servers` and `browsers` how many of those. Run it again before each new wave of agents and use the new numbers.
- Run one small existing test file of each repo through `heavy.sh`. If it is refused or cannot start, workers will hit the same wall. Tell the user right away what stops it and the one thing they can do about it, and carry on with the work that does not need it. Never find this out after the code is written.

1. Read `~/.claude/lessons.md` and apply it. If it does not exist, create it with the title `# Lessons from past runs` and an empty `## Rules` heading. Then read the ask, any linked ticket, the project's rules and the code it touches. Settle what the code can answer yourself.
2. Create a run file at `.maestrix/<short-name>/run.md` in the project root. In a git repo, add `.maestrix/` to the file printed by `git rev-parse --git-path info/exclude` so it stays out of git; if that is refused, continue and never stage `.maestrix/`. Record the base commit and files already modified (`git status --short`); those edits belong to the user. If the work needs a separate checkout or worktree, create it beside the repo, never in a temporary or scratch folder: a restart wipes those, and uncommitted work with them. On a Mac, run `caffeinate -i -t 7200` in the background so the computer does not fall asleep mid-run, and stop that process when you report.
3. Write in `run.md`:
   - **Ask**: the user's words, verbatim.
   - **Acceptance criteria**: numbered, each observable from outside the code.
   - **Cause** (bugs only): what goes wrong and why, with file and line, confirmed by reproducing it or tracing the code. Workers need this before they start. When the cause is unclear and there are several possible ones, give each to its own investigator (see below), to prove or rule out with file and line.
   - **Scope**: two lists. **Task**: what the ask changes. **Affected**: every other part this change can reach, found by searching for callers, readers of the same data, shared helpers and the other repo, each with the link that connects it (file and line). Everything else is outside the scope.
   - **Assumptions**: each one, with the evidence for it. When the ask leaves a detail open, build what an ordinary user would expect, not the language or library default. Example: a coupon that expires on 31 December still works all day on 31 December. Documenting a surprising behaviour does not make it acceptable.
   - **Tasks**: 1 to 10. Prefer more, smaller tasks: aim for as many as there are parts that can be built side by side. Split the work as far as parts can be built at the same time without sharing files: by repo, by layer, by screen or endpoint. When two parts meet, write the shared names, data shapes and presentation choices in `run.md` first, so neither worker waits for the other. Do not split a part so far that one worker must wait for another. Each has goal, files owned, existing pattern to copy, criteria covered, test to add. No file belongs to two tasks.
   - **Evals**: the table described in step 4. Write it now, before any agent reports back, so the results cannot shape it.
   - **Timeline**: one line per step and per agent with its start and end time from `date`. Fill it in as you go, and note any wait of over 2 minutes and what it was for.
   - **Mistakes**: empty for now.

   On a full run, do not gather all this alone. Launch read-only investigators (`Explore`) in one message, one per separate question: each possible cause, the callers and affected parts of each repo, the existing pattern and helpers to copy, the history of the lines, and how the project's tests and local app are run. Each answers with file and line. Write the evals while they work.
4. Stop for the user once, with all questions together, only if the project's rules require approval before edits or a wrong guess would change what gets built. Otherwise continue straight to Work; the explanation there covers the plan.

## 2. Work
Launch one `maestrix-worker` per task, in one message when tasks are independent, in order when one needs another's result. A one-task ask gets one worker. Give each its task, the relevant criteria, the run file path, the full path of `heavy.sh` (see Protect the machine) and the user's pre-existing edits. The worker runs its own test files only: do not ask it for a full suite, a wider suite or a project-wide type-check, because the verifier or judge runs those once.

### Explain while they work
Text written just before a tool call can reach the user cut to a line or two. Text that ends a turn arrives in full. So:
1. Launch the workers in the background and finish any note-taking.
2. End your turn with the full explanation, and call no tool after it. You are called again when a worker finishes.

If you cannot launch in the background, send the explanation before the launch. Do not ask for a go-ahead: the work is already running. Use simple words and explain any technical term.

For a bug:
1. **What is wrong**: what the user of the product sees.
2. **Why it happens**: the cause, with file and line.
3. **Since when, and from which change**: trace it with `git log -L`, `git log -S` or `git blame`, then open the commit to check that it introduced the behaviour. Give the commit, date, author and what that change was trying to do. The last person to touch a line may only have moved or reformatted it. If the history does not settle it, say "not certain" and why.
4. **How it is being fixed**: the approach, and what else it could affect.

For a feature: what is being built, how it will work, the parts of the code it touches, and the assumptions made.

If later work proves any of this wrong, say so in the report and give the corrected version.

## 3. Verify
Full runs only. Two checks happen here, in this order:
- **Review**: as soon as a worker finishes, launch two `maestrix-verifier` agents for that task alone, in one message, each told "review only" and given one angle. **Behaviour**: wrong results, behaviour lost by accident, project helpers that should have been used. **Risk**: security, edge cases, and agreement with the other parts and repos. They read the diff and run no tests. Do not hold them until the other workers finish. Wait for both, then send the worker one combined list, so it repairs once.
- **Verify**: when all workers have finished, their reviews are in and any repair is done, launch `maestrix-verifier` with the run file path, base commit and how to run the project. Launch one verifier per repo for the full suite and type-check, and one for each separate user flow, up to the limit below. A flow that needs only some of the tasks starts as soon as those are reviewed and repaired; it does not wait for the rest. A full suite started before the repairs are done has to run again, and it holds up the short tests a repair needs. A flow that needs a dev server or browser starts when the full suites have finished; other flows can start at once. Give the full suite and type-check of a repo to one of them only, tell each which criteria are its own, and give each its own browser session. Verifiers of the same repo share one dev server: have one start it and give the others its address. Give every verifier the full path of `heavy.sh`.

Withhold the workers' claims of success from both. After each worker finishes, save its uncommitted changes, new files included, as a patch in `backup/` beside the run file.

## 4. Write evals
The **Evals** table in `run.md` was written during step 1. After verification, fill in how to run each one and add rows for anything new the verifier found, marked `added after verify`. Do not loosen an expected result.

Columns: `ID | Category | Input or action | Expected result | How to run`. Write them from the ask and criteria, so they test what the user wanted rather than describe what was built. State each expected result as something observable, with no mention of how the code does it. For every value the user supplies, ask what they would expect it to mean at its limits (for a date: which timezone, and is that day included?). Cover all four categories:
- **Correctness**: at least one per criterion.
- **Edge cases**: empty, boundary, invalid, duplicate, concurrent; whichever can occur here.
- **End to end**: the real user flow, plus one flow from the **Affected** list that must still work.
- **Security**: input validation, authorization, injection, data exposure; whichever this change touches.

A category that cannot apply gets one row saying `N/A` and why.

## 5. Judge
Launch `maestrix-judge` with the run file path, base commit, run size, the full path of `heavy.sh` and, for a full run, where the verifier saved its logs. Ship only on `VERDICT: PASS`.

Something an agent reports as a side note counts as a failure if it is in the task or caused by this change and an ordinary user would call it a bug, even when no criterion covers it.

Change a criterion after work has started only when the user's own words support the new wording. Never change one to turn a failure into a pass. Record the old wording, the new wording and the reason in `run.md`, and list it in the report.

In project mode, a fault left by an earlier milestone of the same project counts as this run's to fix.

On a failure from the verifier or judge: confirm it is real and caused by this change, add it to **Mistakes** (what failed, which step should have caught it, category), send the evidence to a worker, then check again. The second check covers the failed evals, the repair, and the tests and flows that use the files it touched; earlier results for everything else still stand. If the judge has already run, send this to the same judge. Allow two repair rounds. After that, stop and tell the user what still fails.

## 6. Learn
First read the **Blocked** section of every agent's report. If an agent kept retrying a refused command, or a refusal left something unchecked, add that to **Mistakes** as a process entry.

Next read the **Timeline** and find the slowest step. For each wait or repeat of over 2 minutes that could have been avoided (queueing for something that was not running, the same check run twice, a finished part waiting for another, a repair caused by a gap in the task), add a **Mistakes** entry with category `time`: how long, what caused it, with the log or timestamps that show it. Time that tests, reviews or the user's reply really needed is not a mistake. If the cause is in Maestrix itself (this file, its agents or `heavy.sh`), do not change them: tell the user in the report.

Then, if **Mistakes** has entries, launch `maestrix-mistakes` with the run file path. If it is empty, skip this. When the user later corrects this run's result, add the correction to **Mistakes** and launch it then too.

## 7. Report
Finish every tool call first (stopping processes, the run file, any log), then send the report as the last thing in the turn, so it arrives in full. Explain the finished work so that someone who did not watch the run understands it. Use simple words and full detail, in this order:
1. **Result**: the verdict and eval count.
2. **What was wrong and why**, or what was built. Include any correction to the earlier explanation.
3. **What changed**: each file, what it did before, what it does now, and why.
4. **How it was tested**: what was tried and the actual results.
5. **What was not checked**, assumptions made, and new lessons saved.
6. **What you need to do next**: where the change lives (normally uncommitted), and any commit or push approval the project requires. When more than one repo or service changed, say which must be released first or together, and what a user would see in between.
7. **Time**: the total, the slowest step, and any time that was wasted and why, from the Timeline.

Name the independent checks that already ran, so the user knows a further review is optional. Keep per-file detail to the files whose behaviour changed; group reverted, test and documentation files in one line.

## Stay in scope
Every agent works only on the **Scope** in `run.md`: the task and the parts it affects. Give it to each of them. This also holds for any follow-up review in the same session.
- **Look**: reviews, evals, edge cases and user flows cover the task and the affected parts. Do not hunt for bugs elsewhere.
- **Fix**: what the ask needs, and anything this change broke. Fix an older bug only when the task cannot work correctly without it, and say so in the report.
- **Full suite**: it runs once to show whether this change broke something, not to find other work. A failure that also happens on the base commit, or in code the change cannot reach, is not this run's: do not investigate or fix it.
- **Growing the scope**: if the change turns out to reach another part, add it to **Affected** with its link. Without a link, it stays out.
- **Anything else noticed**: do not fix it, test it or ask the user about it. In the report, give at most three one-line notes under "Outside this task, not touched", and only for a security hole, lost data or wrong money. Leave out the rest.

## Limits
- **Use as many agents as the machine check allows**, counting investigators, workers, reviewers and verifiers together. Before each wave, list every piece of work that could start now without another's result, and launch all of them in one message, up to `agents`. Leave a slot empty only when no independent work is left, and write the reason in the **Timeline** (`5 of 15: only 5 separate parts`).
- When there is more work than slots, start the next piece as soon as one agent finishes. Never wait for a whole wave.
- If the user names a number, aim for it within the limit, and say so if the work cannot be split that far.
- Never give two agents the same job or the same file to edit just to raise the count: it costs time to sort out and makes nothing faster. There is always one judge, so there is one verdict.
- Each full suite runs once per run. After a repair, run the tests for what the repair touched.
- When this is installed as a plugin, the agents are named `maestrix:maestrix-worker` and so on. Use whichever form is available.
- If neither form is available, tell the user the agents are missing instead of doing every role yourself.

## Protect the machine
Agents that read and write code are light. Tests, type-checks, builds and installs are what fill the memory, so many agents may think at once while the heavy jobs queue.
- `heavy.sh`, in the same folder as this file, enforces this: `sh <full path>/heavy.sh <command>`. It queues the command behind every other heavy job on the machine, including those of other sessions, and does not start it while memory is critical. A jest, vitest, eslint or prettier run on 1 to 10 named files has its own queue while memory is fine, so it does not wait behind a full suite: name the files as paths that exist from the folder the command runs in. It also limits how many processes one jest or vitest run starts, by free memory. When jest runs behind another command, such as `npm test`, add `-- --maxWorkers=4` yourself. You and every agent run each test, type-check, build and install through it, even a short one.
- Exit code 75 means memory was critical and the command did not run. Launch no more agents, stop dev servers and browsers this run started, and try once more. If it happens again, tell the user which check is waiting and that closing some apps will free memory. Never close the user's apps, and never count the check as passed.
- A dev server never ends, so do not start it through `heavy.sh`. Before starting one, list the servers already running: the user's count too. Keep at most one new server per repo and `servers` in total, one if the user already has two or more running, and at most `browsers` browser sessions at once, both from the machine check. Never run a full suite or build while a server started by this run is up. Stop each server as soon as its check is done.
- If the project sets a stricter limit, use that.
