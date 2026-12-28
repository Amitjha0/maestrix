#!/usr/bin/env python3
"""Read-only guard for cloud platforms and cloud databases (PreToolUse hook).

Reads are allowed. A command that could change something in the cloud is blocked
until the user has typed "confirm <code>" in 5 separate messages, where <code>
belongs to that exact command. That allows it once. Subagents are always blocked.
Exit 0 = no objection, exit 2 = blocked (the reason goes to stderr).

It stops mistakes, not a determined attacker: a program that hides what it calls
cannot be recognised. The real guarantee is a read-only AWS role and DB user.
"""
import hashlib, json, os, re, shlex, subprocess, sys

NEEDED = 5
USED = os.path.expanduser(os.environ.get("MAESTRIX_CLOUD_USED", "~/.claude/maestrix-cloud-confirmed.log"))

AWS = re.compile(r"(?:^|[\s;|&(`'\"/=])aws((?:\s+--?[\w-]+(?:[= ](?!-)[^\s;|&]+)?)*)\s+([a-z][a-z0-9-]*)\s+(\$\{?\w+\}?|[a-z][\w-]*)([^;|&\n]*)")
AWS_READ = re.compile(r"^(describe|list|get|head|lookup|search|filter|batch-get|select|view|estimate|simulate|validate|download)(-|$)|^(ls|tail|scan|query|wait|help|presign)$")
AWS_LOCAL = {"configure", "sso", "sts", "help"}
AWS_ALSO_OK = {("logs", "start-query"), ("logs", "stop-query"), ("logs", "start-live-tail"), ("ssm", "terminate-session"),
               ("eks", "update-kubeconfig"), ("rds", "generate-db-auth-token"), ("cloudformation", "detect-stack-drift")}
# One-word operations. Anything else without a hyphen after "aws <word>" is ordinary text, not an operation.
AWS_WORDS = {"ls", "cp", "mv", "rm", "rb", "mb", "sync", "website", "presign", "tail", "scan", "query", "wait", "help", "invoke",
             "publish", "subscribe", "unsubscribe", "deploy", "push", "register", "install", "uninstall", "package", "encrypt",
             "decrypt", "sign", "verify", "select", "converse", "login", "socks", "ssh"}

RUN = r"(?:^|[;|&(`\n]|\$\(|\b(?:sudo|env|nohup|time|exec|command|xargs|npx|then|do|sh|bash|-c)\s+['\"]?|heavy\.sh\s+|(?:\w+=(?:'[^']*'|\"[^\"]*\"|\S*)\s+)+)\s*(?:[\w./~-]*/)?"
TOOLS = {  # command: subcommands that only read or only touch this computer
    "terraform|tofu|terragrunt": r"(plan|show|output|validate|fmt|init|version|providers|graph|get|state\s+(list|show|pull)|workspace\s+(list|show|select))\b",
    "kubectl|oc": r"(get|describe|logs|top|explain|version|config|cluster-info|api-resources|api-versions|diff|port-forward|kustomize|wait|auth\s+can-i|rollout\s+(status|history))\b",
    "helm": r"(list|ls|status|get|history|show|search|template|lint|version|repo)\b",
    "cdk|pulumi|sam|serverless|sls|eksctl|copilot|eb|amplify": r"(synth|diff|ls|list|preview|print|validate|build|version|logs|status|get|describe|info|--version)\b",
}
CLOUD_VERBS = re.compile(r"\b(create|delete|update|set|add|remove|deploy|start|stop|restart|reset|patch|import|insert|cp|mv|rm|rsync|enable|disable|move|resize|run|call|execute|submit|apply|replace|purge|restore|assign|attach|detach|undelete|ssh|scp)\b")

DB_TOOL = re.compile(RUN + r"(psql|mysql|mariadb|mongosh|mongo|redis-cli|valkey-cli|pg_restore|dropdb|createdb|mongorestore|mysqlimport|mysqladmin|prisma|knex|sequelize|sequelize-cli|typeorm|drizzle-kit|flyway|liquibase|alembic)(?=\s|$)([^;|&\n]*)", re.I)
REMOTE = re.compile(r"amazonaws\.com|azure\.com|googleapis|cloudsql|neon\.tech|supabase\.co|mongodb\.net|mongodb\+srv", re.I)
PG_READONLY = re.compile(r"(set\s+(session\s+)?)?default_transaction_read_only\s*(=|to)\s*'?(on|true|1)\b'?", re.I)
PG_ESCAPE = re.compile(r"\bset\b(?!\s+[-+])|\breset\b|read\s+write|set_config|read_only\s*=\s*(off|false|0)|pg_(terminate|cancel|reload|rotate|switch|create|drop|promote)|\bprogram\b|dblink|\blo_|\\!", re.I)
SQL_WRITE = re.compile(r"\b(insert|update|delete|drop|alter|create|truncate|replace|grant|revoke|rename|load|call|set|lock|kill|flush|optimize|handler|do)\b", re.I)
MONGO_WRITE = re.compile(r"insert|update|delete|drop|create|bulkWrite|findOneAnd|findAndModify|rename|\.save|remove|\$out|\$merge|runCommand|adminCommand|shutdown|load\(", re.I)
REDIS_READ = re.compile(r"(?:^|\s)(get|mget|scan|--scan|--bigkeys|--memkeys|--stat|keys|info|ttl|pttl|type|exists|hget|hgetall|hmget|hlen|hscan|lrange|llen|smembers|scard|sscan|zrange|zcard|zscore|zscan|dbsize|memory|strlen|ping|slowlog)\b", re.I)
REDIS_WRITE = re.compile(r"(?:^|\s)(\w*set\w*|del|unlink|flush\w*|(p)?expire\w*|rename\w*|\w*push|\w*pop\w*|\w*(add|rem|incr|decr)\w*|persist|move|copy|restore|migrate|eval\w*|config|shutdown|script|reset\w*|purge)\b", re.I)
SDK = re.compile(r"\b(import|from)\s+(boto3|botocore)\b|(require\(|from\s+|import\(?\s*)['\"](@aws-sdk/(?![\w-]+/package\.json)|aws-sdk)")
_V = r"(put|delete|create|update|modify|terminate|stop|start(?!_quer|_live)|reboot|run|send|publish|invoke|register|deregister|attach|detach|associate|disassociate|enable|disable|set|add|remove|copy|upload|restore|reset|purge|execute|batch_write|batch_delete|batch_execute|transact|tag|untag|cancel|promote|failover|rotate|import|authorize|revoke|change|complete|abort|replace|move|apply|schedule|deploy)"
SDK_WRITE = re.compile(rf"\.{_V}_\w+\(|\.(publish|invoke|upload_\w+)\(|getattr\(|new\s+(?!StartQuery|StartLiveTail){_V.replace('_quer|_live', 'Query|LiveTail')}\w*Command|\.(putObject|deleteObject\w*|upload|sendMessage)\(", re.I)
DRIVER = re.compile(r"@prisma/client|\bpsycopg|\bpg['\"]|\bmysql2?\b|\bmongoose\b|\bmongodb\b|\bpymongo\b|\bioredis\b|\bredis\b|\btypeorm\b|\bsqlalchemy\b|\basyncpg\b", re.I)
RUNNER = re.compile(RUN + r"(python[\d.]*|node|tsx|ts-node|deno|bun|ruby|php|sh|bash|zsh|source)\s+([^;|&\n]*)")


VALUE_FLAGS = {"-n", "--namespace", "--context", "--kubeconfig", "--kube-context", "--cluster", "--user", "-s", "--server", "--request-timeout", "--profile", "--region", "-c", "--app", "-a", "--stack"}
CLOUD_CMDS = r"aws|kubectl|helm|terraform|tofu|gcloud|psql|mysql|redis-cli|mongosh"


def expand(cmd):
    """Put back commands kept in a variable, list or small function: R="aws --profile x"; $R ecs ..."""
    for name, value in re.findall(rf"\b(\w+)=(\((?:{CLOUD_CMDS})\b[^)]*\)|\"(?:{CLOUD_CMDS})\b[^\"]*\"|'(?:{CLOUD_CMDS})\b[^']*')", cmd) + re.findall(rf"\b(\w+)=((?:{CLOUD_CMDS}))(?=[\s;])", cmd):
        value = value if value.isalnum() else value.strip("()\"'")
        cmd = re.sub(rf"\"?\$(\{{{name}(\[[@*]\])?\}}|{name}\b)\"?", lambda _: " " + value, cmd)
    for name, body in re.findall(rf"\b(\w+)\s*\(\)\s*\{{\s*((?:{CLOUD_CMDS})\b[^}}]*?)\s+\"?\$[@*]\"?", cmd):
        cmd = re.sub(rf"(?<![\w$/.-]){name}(?=\s+[\w-])", lambda _: " " + body, cmd)
    return cmd


def without_text(cmd):
    """Drop heredoc text that is only written to a file or read by a program, unless a script is run too."""
    if re.search(RUN + r"(sh|bash|zsh|source|psql|ssh|xargs)\s|chmod\s|(?:^|[\s;&])\.{0,2}/[\w./-]+\.sh", re.sub(r"heavy\.sh", "", cmd)):
        return cmd
    return re.sub(r"<<-?\s*(['\"]?)(\w+)\1([^\n]*)\n.*?\n\s*\2(?=\s|$)", r"\3", cmd, flags=re.S)


def subcommand(args):
    words, i = args.split(), 0
    while i < len(words) and words[i].startswith("-"):
        i += 2 if words[i] in VALUE_FLAGS else 1
    return " ".join(words[i:])


def tunnel_ports():
    """Local ports of the open tunnels: an empty set means no tunnel, None means a tunnel whose port is not known."""
    if "MAESTRIX_TUNNEL" in os.environ:  # for testing: 0, 1 or a port
        t = os.environ["MAESTRIX_TUNNEL"]
        return set() if t == "0" else None if t == "1" else {t}
    out = subprocess.run(["ps", "-axo", "command"], capture_output=True, text=True, timeout=5).stdout
    ports = set()
    for line in out.split("\n"):
        if re.search(r"^(\S*/)?(session-manager-plugin|aws\s.*ssm\s+start-session|ssh\s.*-\w*L|cloud[-_]sql[-_]proxy|kubectl\s.*port-forward)", line):
            found = re.findall(r"localPortNumber\W+(\d+)|\s-\w*L\s*(?:[\w.*-]+:)?(\d+):|port-forward\s.*?\s(\d+):\d+", line)
            if not found:
                return None
            ports |= {p for group in found for p in group if p}
    return ports


def on_other_port(tool, args, cmd, ports):
    """True when the command names a database on this computer that no open tunnel leads to."""
    default = {"psql": "5432", "dropdb": "5432", "createdb": "5432", "pg_restore": "5432", "mysql": "3306", "mariadb": "3306", "redis-cli": "6379"}.get(tool)
    if not default or not ports or re.search(r"PGPORT|PGHOST|PGSERVICE|\\\\c", cmd) or any(re.search(rf"(?<!\d){p}(?!\d)", cmd) for p in ports):
        return False
    if not re.search(r"(-h\s*|--host[= ]|@)['\"]?(localhost|127\.0\.0\.1)\b", args):
        return False
    port = re.search(r"(?:\s-[pP]\s*|--port[= ]|(?:localhost|127\.0\.0\.1):)['\"]?([\d$]\w*)", args)
    port = port[1] if port else default
    return port.isdigit() and port not in ports


def read(path, cwd):
    p = os.path.join(cwd, os.path.expanduser(path.strip("'\"")))
    try:
        return open(p, errors="replace").read(500_000) if os.path.isfile(p) else ""
    except OSError:
        return ""


def aws_problem(cmd):
    for _, service, op, rest in AWS.findall(cmd):
        if service in AWS_LOCAL:
            continue
        if not ("-" in op or "$" in op or op in AWS_WORDS):
            continue
        if service == "ssm" and op == "start-session":
            if "PortForwarding" in rest:
                continue
            return "aws ssm start-session without port forwarding opens a shell on the server"
        if service == "s3" and op in ("cp", "sync"):
            paths = [w.strip("'\"") for w in rest.split() if not w.startswith("--")]
            if len(paths) >= 2 and paths[0].startswith("s3://") and not paths[1].startswith(("s3://", "$")):
                continue  # download
            return f"aws s3 {op} to the cloud"
        if (service, op) in AWS_ALSO_OK or ("$" not in op and AWS_READ.match(op)):
            continue
        return f"aws {service} {op}"


def problem(cmd, cwd, depth=0):
    """Why this command could change something in the cloud, or None."""
    cmd = expand(cmd.replace("\\\n", " "))
    full, cmd = cmd, without_text(cmd)
    cwd = next((os.path.join(cwd, os.path.expanduser(d.strip("'\""))) for d in reversed(re.findall(r"\bcd\s+('[^']+'|\"[^\"]+\"|[^\s;&|]+)", cmd))), cwd)

    found = aws_problem(cmd)
    if found:
        return found

    for names, ok in TOOLS.items():
        for m in re.finditer(RUN + rf"({names})\s+([^;|&\n]*)", cmd):
            sub = subcommand(m[2])
            if re.match(r"[a-z$]", sub) and not re.match(ok, sub):
                return f"{m[1]} {sub[:40]}"
    m = re.search(RUN + r"(gcloud|gsutil|az|doctl|heroku|flyctl|fly|vercel|netlify)\s+([^;|&\n]*)", cmd)
    if m and CLOUD_VERBS.search(m[2]) and not re.match(r"(auth|config|login|account)\b", m[2]):
        return f"{m[1]} {m[2][:40]}"

    m = re.search(RUN + r"docker\s+push\s+\S*(amazonaws\.com|gcr\.io|azurecr\.io)", cmd)
    if m:
        return "docker push to a cloud registry"
    for m in re.finditer(RUN + r"(ssh|sftp|scp|rsync)\s+([^;|&\n]*)", cmd):
        args = m[2].split()
        if m[1] == "ssh" and any(re.match(r"-\w*[NV]", a) for a in args):
            continue  # tunnel only, no shell
        if m[1] in ("scp", "rsync") and args and not re.match(r"[^/]+:", args[-1].strip("'\"")):
            continue  # download or local copy
        return f"{m[1]} into a server"
    for part in re.findall(r"\bcurl\s[^;|&\n]*", cmd):
        if REMOTE.search(part) and re.search(r"(-X\s*|--request[ =]\s*)['\"]?(PUT|POST|DELETE|PATCH)|\s(-d|-T|-F)\b|--data|--upload-file|--form", part, re.I):
            return "a curl request that sends data to the cloud"

    tunnel = "not looked up"
    def is_tunnel():
        nonlocal tunnel
        if tunnel == "not looked up":
            tunnel = tunnel_ports()
        return tunnel is None or bool(tunnel)

    for m in DB_TOOL.finditer(cmd):
        tool, args = m[1].lower(), m[2]
        env = read(".env", cwd) if tool in ("prisma", "knex", "sequelize", "sequelize-cli", "typeorm", "drizzle-kit", "alembic", "flyway", "liquibase") else ""
        host_hidden = "$" in args and not re.search(r"localhost|127\.0\.0\.1", args)
        if host_hidden and "DATABASE_URL" in cmd:  # taken from the project's own settings: look at the address there
            host_hidden = not re.search(r"^DATABASE_URL=.*@(localhost|127\.0\.0\.1)\b", read(".env", cwd), re.M)
        if not (REMOTE.search(cmd) or REMOTE.search(env) or host_hidden or is_tunnel() and not on_other_port(tool, args, cmd, tunnel)):
            continue  # a local database
        if re.match(r"\s*(--version|--help|-V)\b", args):
            continue
        if tool == "psql":
            files = "".join(read(f, cwd) or "\\!" for f in re.findall(r"(?:-f|--file=?|<)\s*([^\s<]+)", args) if f != "<")
            if not PG_READONLY.search(cmd):
                return "psql on a cloud database without a read-only session (start it with PGOPTIONS='-c default_transaction_read_only=on')"
            if PG_ESCAPE.search(PG_READONLY.sub("", cmd[m.start():])) or PG_ESCAPE.search(PG_READONLY.sub("", files)):
                return "psql with a statement that can leave read-only mode or act on the server"
        elif tool in ("mysql", "mariadb"):
            if not re.search(r"\s(-\w*e|--execute)", args) or SQL_WRITE.search(cmd):
                return f"{tool} on a cloud database with something other than a plain read"
        elif tool in ("mongosh", "mongo"):
            if "--eval" not in args or MONGO_WRITE.search(cmd[m.start():]):
                return f"{tool} on a cloud database with something other than a plain read"
        elif tool in ("redis-cli", "valkey-cli"):
            tail = re.sub(r"-[hpnau]\s+\S+", "", args)
            if REDIS_WRITE.search(tail) or not REDIS_READ.search(tail):
                return f"{tool} on a cloud cache with something other than a plain read"
        elif tool == "prisma" and re.match(r"\s*(generate|validate|format|version|-v|migrate\s+status|migrate\s+diff|db\s+pull)\b", args):
            continue
        else:
            return f"{tool}{args[:30]} on a cloud database"
    if re.search(r"\b(npm|pnpm|yarn)\s+(run\s+)?\S*(seed|migrat|import|load|backfill)\S*", cmd) and (REMOTE.search(cmd + read(".env", cwd)) or is_tunnel()):
        return "a database script while a cloud database is connected"

    if depth < 2:
        for m in RUNNER.finditer(cmd):
            shell = m[1] in ("sh", "bash", "zsh", "source")
            if shell:  # the first word is the script; the rest is its input, or the command that heavy.sh runs
                words, i, text = m[2].split(), 0, False
                while i < len(words) and re.match(r"[-+]\w", words[i]):
                    text = text or bool(re.match(r"-\w*c", words[i]))
                    i += 2 if words[i] in ("-o", "+o", "-O") else 1
                script = "" if text or i >= len(words) else words[i].strip("'\"")
                body = "" if script.endswith("heavy.sh") else read(script, cwd) if script else ""
                rest = " ".join(words[i:] if text else words[i + 1:]).strip("'\"")
                inner = problem(body, cwd, depth + 1) if body else None
                if inner:
                    return f"a script that runs: {inner}"
                inner = problem(rest, cwd, depth + 1) if rest else None
                if inner:
                    return inner
                continue
            files = [read(w, cwd) for w in m[2].split()[:6] if re.search(r"\.\w+['\"]?$", w) and not w.endswith("cloud-guard.py")]
            code = re.sub(r"['\"][^'\"\s]*/package\.json['\"]", "", "\n".join([full, *files]))  # a version check opens nothing
            if re.search(r"jest|vitest|playwright|eslint|tsc\b", m[2]):
                continue  # test and lint tools
            if SDK.search(code) and SDK_WRITE.search(code):
                return "a program that changes something through the AWS SDK"
            if DRIVER.search(code) and not PG_READONLY.search(code) and is_tunnel():
                return "a program that opens a database while a cloud tunnel is connected (use psql with a read-only session)"
    return None


OWN = re.compile(r"cloud-guard|maestrix-cloud-confirmed")
READERS = {"cat", "less", "head", "tail", "grep", "egrep", "fgrep", "rg", "ls", "wc", "echo", "printf", "diff", "cmp", "stat", "file", "shasum"}


def touches_guard(cmd):
    """True unless every pipeline that names the guard or its log only reads.

    Anything it cannot follow (substitutions, groups, loops, odd quoting) counts as touching.
    """
    if not OWN.search(cmd):
        return False
    text = re.sub(r"\d?>&\d|[\d&]?>>?\s*/dev/null(?=[\s;|&]|$)", " ", cmd.replace("\\\n", " "))
    lex = shlex.shlex(text, posix=True, punctuation_chars=";&|()<>\n")
    lex.whitespace, lex.commenters = " \t\r", ""
    try:
        tokens = list(lex)
    except ValueError:
        return True
    pipelines = [[[]]]
    for t in tokens:
        if t in ("|", "|&"):
            pipelines[-1].append([])
        elif t.strip(";&|\n") == "":
            pipelines.append([[]])
        elif t in (">", ">>"):
            pipelines[-1][-1].append(t)
        elif t in ("{", "}", "do", "then", "else") or set(t) <= set("()<>;&|\n") or "$(" in t or "`" in t:
            return True
        else:
            pipelines[-1][-1].append(t)
    return any(OWN.search(" ".join(sum(p, []))) and not all(c and c[0] in READERS and not {">", ">>"} & set(c) and "--pre" not in " ".join(c) for c in p)
               for p in pipelines)


def confirmations(transcript, code):
    seen = set()
    try:
        for line in open(transcript, errors="replace"):
            if code not in line:
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            if d.get("type") != "user" or (d.get("origin") or {}).get("kind") != "human" or d.get("isSidechain"):
                continue
            c = (d.get("message") or {}).get("content")
            texts = [c] if isinstance(c, str) else [b.get("text", "") for b in c or [] if isinstance(b, dict)]
            if any(t.strip().lower().strip("`.") == f"confirm {code}" for t in texts):
                seen.add(d.get("uuid"))
    except OSError:
        pass
    return len(seen)


def main():
    data = json.load(sys.stdin)
    tool, args = data.get("tool_name", ""), data.get("tool_input") or {}
    path = str(args.get("file_path", ""))
    if tool in ("Edit", "Write", "NotebookEdit"):
        if OWN.search(path) or re.search(r"\.claude/projects/.*\.jsonl$", path):
            block("Maestrix does not change its own cloud guard or the chat record.")
        return
    cmd = args.get("command") or args.get("script") or ""
    if '"kind"' in cmd and "human" in cmd or touches_guard(cmd):
        block("Maestrix does not change its own cloud guard or the chat record.")
    why = problem(cmd, data.get("cwd") or os.getcwd())
    if not why:
        return
    if data.get("agent_id") or "--agent" in sys.argv:
        block(f"READ-ONLY CLOUD RULE: blocked ({why}). Agents never change anything in the cloud. Do not look for another way. "
              "Report it under Blocked, with the exact command, and carry on with reads.")
    code = hashlib.sha256(" ".join(cmd.split()).encode()).hexdigest()[:6]
    # One line per allowed command, so two copies of this guard checking the same call count it once.
    key = f"{data.get('session_id')} {code} "
    call = key + str(data.get("tool_use_id") or os.urandom(8).hex())
    lines = open(USED).read().split("\n") if os.path.exists(USED) else []
    used = len({line for line in lines if line.startswith(key)} - {call})
    have = confirmations(data.get("transcript_path", ""), code) - NEEDED * used
    if have >= NEEDED:
        with open(USED, "a") as f:
            f.write(call + "\n")
        return
    block(f"READ-ONLY CLOUD RULE: blocked ({why}). It runs only after the user types this in {NEEDED} separate messages: confirm {code}\n"
          f"So far: {max(have, 0)} of {NEEDED}. Do not look for another way. Tell the user in simple words what the exact command would change, "
          "whether it can be undone and how, and what they need to type. The code is for this exact command and allows it once.")


def block(reason):
    print(reason, file=sys.stderr)
    sys.exit(2)


if __name__ == "__main__":
    main()
