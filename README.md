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

## How it works

| Step | Who | What happens |
|---|---|---|
| 1. Plan | Orchestrator (your session) | Turns the ask into acceptance criteria and 1 to 3 tasks |
| 2. Work | Worker agents | Build the tasks, each in its own files, with tests |
| 3. Verify | Verifier agent | Uses the result the way a user would |
| 4. Evals | Orchestrator | Writes checks for correctness, edge cases, end to end and security |
| 5. Judge | Judge agent | Runs every eval and returns `PASS`, `FAIL` or `INCOMPLETE` |
| 6. Learn | Mistakes agent | Finds the root cause of anything that went wrong and saves a rule |

Failed work goes back to a worker for up to two repair rounds. After that, Maestrix stops and tells you what still fails.

## Good to know

- **It does not commit, push, merge or deploy on its own.** Your project's `CLAUDE.md` rules come first.
- **It uses more of your Claude limit than a normal prompt**, because several agents work on one ask. Use it for features and real bugs, not one-line edits.
- **It writes two things besides your code:** a run log in `.maestrix/` in your project, and lessons in `~/.claude/lessons.md`. Lessons stay on your machine.
- **Lessons load when you run `/maestrix`.** To apply them in every session, add `@lessons.md` to `~/.claude/CLAUDE.md`.
- **A `PASS` is strong evidence, not a guarantee.** Read the diff before you merge.

## License

[MIT](LICENSE)
