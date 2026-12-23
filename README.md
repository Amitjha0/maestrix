# Maestrix

**Your personal agent team for Claude Code. One ask in, verified work out.**

Created by [Amit Jha](https://github.com/Amitjha0).

You describe what you want once. Maestrix plans it, builds it, checks it, judges it, and writes down what it learned.

## Install

In Claude Code:

```
/plugin marketplace add Amitjha0/maestrix
/plugin install maestrix@maestrix
```

If Claude says the agents are missing right after installing, start a new session.

## Use

```
/maestrix Add coupon codes. Admins create them, customers apply one at checkout.
```

If another command has the same name, use `/maestrix:maestrix`.

For something bigger than one task, such as a whole app:

```
/maestrix project Build a booking site for a small salon.
/maestrix continue
```

Project mode writes a roadmap of milestones and stops after each one, so you can try it before it goes on. `continue` picks up the next milestone, even in a new session.

## How it works

| Step | Who | What happens |
|---|---|---|
| 1. Plan | Orchestrator (your session) | Turns the ask into acceptance criteria, a scope, checks and 1 to 10 tasks |
| 2. Work | Worker agents, one per separate part | Build the tasks, each in its own files, with tests. Meanwhile you get an explanation of what is wrong, why, and how it is being fixed |
| 3. Verify | Reviewer and verifier agents | Two reviewers read each part: one for wrong behaviour, one for security and edge cases. Verifiers run the full tests once and use the result the way a user would |
| 4. Evals | Orchestrator | Completes the checks for correctness, edge cases, end to end and security that were written in step 1 |
| 5. Judge | Judge agent | Scores every eval and returns `PASS`, `FAIL` or `INCOMPLETE` |
| 6. Learn | Mistakes agent | Finds the root cause of anything that went wrong or wasted time, and saves a rule. Never a rule that skips tests or checks |
| 7. Report | Orchestrator | Explains what changed, how it was tested, what was not checked, what to do next and how long it took |

Failed work goes back to a worker for up to two repair rounds. After that, Maestrix stops and tells you what still fails.

Small, low-risk tasks take a shorter path: one worker, then the judge.

## Good to know

- **It does not commit, push, merge or deploy on its own.** Your project's `CLAUDE.md` rules come first.
- **It sticks to your task and the parts that task affects.** It does not hunt for or fix bugs elsewhere.
- **It uses more of your Claude limit than a normal prompt**, because several agents work on one ask. Use it for features and real bugs, not one-line edits.
- **It chooses the number of agents itself, up to 15 at once.** To ask for a number, add it to the request: `use up to 8 agents`.
- **It is built to go easy on your computer.** Tests, type-checks, builds and installs are queued one at a time through `heavy.sh`, across every Maestrix session, and do not start while memory is critical. Jest and Vitest runs also get fewer processes when free memory is low. This needs `lockf` (macOS) or `flock` (Linux). Without either, commands still run but are not queued.
- **On a Mac it keeps the computer awake during a run**, for up to two hours.
- **For a bug, it names the commit and author that introduced it**, taken from your git history.
- **It writes these besides your code:** run notes in `.maestrix/` in your project, lessons in `~/.claude/lessons.md`, and an empty lock file at `~/.claude/maestrix-heavy.lock`. They stay on your machine.
- **Lessons load when you run `/maestrix`.** To apply them in every session, add `@lessons.md` to `~/.claude/CLAUDE.md`.
- **A `PASS` is strong evidence, not a guarantee.** Read the diff before you merge.

## License

[MIT](LICENSE)
