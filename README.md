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

## The cloud guard

**Installing Maestrix makes the cloud read-only for Claude, in every Claude Code session, not only during `/maestrix`.** Commands you type in your own terminal are not affected.

- **Reads run as usual**: list, describe, logs, downloads, and `SELECT` in a read-only database session.
- **Changes are blocked before they run**: creating, updating, deleting, uploading, deploying, migrating, or opening a shell on a server. This covers the AWS CLI, Terraform, kubectl, Helm and similar tools, database clients on a cloud host or through a tunnel, and scripts that call the AWS SDK.
- **To allow one change**, type `confirm <code>` in 5 separate messages. Claude shows you the code. It allows that exact command once. Agents can never change the cloud, even then.
- **Local tests run as usual.** While a tunnel is open, a program that opens a database directly may still be blocked; close the tunnel first.
- **If you do not want this**, disable or uninstall the plugin. There is no separate switch.

It stops mistakes, not a determined attacker, and it cannot see everything: a browser console, an MCP tool, or a program that hides what it calls. Use a read-only cloud role and a read-only database user when it matters. It needs `python3`; without it, the guard is off and only the written rule applies. It has been tested on macOS only.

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
- **It checks your computer first and uses as many agents as fit**: up to 15 at once with 8 GB or more of free memory, fewer when memory is tight, and never more than there are separate parts of work. To ask for a number, add it to the request: `use up to 8 agents`.
- **It is built to go easy on your computer.** Tests, type-checks, builds and installs are queued one at a time through `heavy.sh`, across every Maestrix session, and do not start while memory is critical. A test or lint run on 1 to 10 named files has its own faster queue while memory is fine, so it does not wait behind a full test suite. Jest and Vitest runs also get fewer processes when free memory is low. This needs `lockf` (macOS) or `flock` (Linux). Without either, commands still run but are not queued.
- **On a Mac it keeps the computer awake during a run**, for up to two hours.
- **For a bug, it names the commit and author that introduced it**, taken from your git history.
- **It writes these besides your code:** run notes in `.maestrix/` in your project, lessons in `~/.claude/lessons.md`, two empty lock files at `~/.claude/maestrix-heavy.lock` and `~/.claude/maestrix-heavy.lock-quick`, and a list of the cloud changes you confirmed at `~/.claude/maestrix-cloud-confirmed.log`. They stay on your machine.
- **Lessons load when you run `/maestrix`.** To apply them in every session, add `@lessons.md` to `~/.claude/CLAUDE.md`.
- **A `PASS` is strong evidence, not a guarantee.** Read the diff before you merge.

## License

[MIT](LICENSE)
