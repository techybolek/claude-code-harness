#!/usr/bin/env python3
"""Behaviour check for the safety validator hook. exit 0 = all expectations met."""
import json, subprocess, sys

HOOK = "/home/tromanow/.claude/hooks/safety_validator.py"

# (expected_blocked, tool, arg)
CASES = [
    # --- must be BLOCKED -------------------------------------------------
    (True,  "Bash", "rm -rf /"),
    (True,  "Bash", "rm -rf /*"),
    (True,  "Bash", "rm -fr /*"),
    (True,  "Bash", "rm -rf / --no-preserve-root"),
    (True,  "Bash", "rm -rf *"),
    (True,  "Bash", "rm -rf ~"),
    (True,  "Bash", "rm -rf $HOME"),
    (True,  "Bash", "rm -rf ${HOME}/"),
    (True,  "Bash", "rm -r /etc"),
    (True,  "Bash", "rm -rf /usr/*"),
    (True,  "Bash", "sudo rm -rf /"),
    (True,  "Bash", "rm --recursive --force /"),
    (True,  "Bash", 'rm -rf "/"'),
    (True,  "Bash", "npm test && rm -rf /"),
    (True,  "Bash", "dd if=/dev/zero of=/dev/sda bs=1M"),
    (True,  "Bash", "dd if=backup.img of=/dev/nvme0n1"),
    (True,  "Bash", "mkfs.ext4 /dev/sdb1"),
    (True,  "Bash", "echo x > /dev/sda"),
    (True,  "Bash", ":(){ :|:& };:"),
    (True,  "Bash", "git commit --no-verify -m wip"),
    (True,  "Bash", "git commit -nm wip"),
    (True,  "Bash", "git -C /repo commit -n -m x"),
    (True,  "Bash", "git push --no-verify origin main"),
    (True,  "Bash", "npm test && git commit --no-verify -am x"),
    (True,  "Bash", "git am -n patch.mbox"),
    (True,  "Bash", "git merge --no-verify feature"),
    (True,  "Bash", "git rebase --no-verify main"),
    (True,  "Bash", "git cherry-pick --no-verify abc"),
    (True,  "Bash", "git revert --no-verify abc"),
    (True,  "Bash", "git commit -m '#12 fix' --no-verify"),
    (True,  "Bash", "cd /repo; git commit --no-verify -m x"),
    (True,  "Bash", "git add .\ngit commit --no-verify -m x"),
    (True,  "Bash", "if true; then git commit --no-verify -m x; fi"),
    (True,  "Bash", "bash -c 'git commit --no-verify -m x'"),
    (True,  "Bash", "git pull --no-verify"),
    (True,  "Bash", "(cd /repo && git commit -anm x)"),

    # --- must be ALLOWED (regressions from the old hook) ------------------
    (False, "Bash", "rm -rf /home/tromanow/proj/node_modules"),
    (False, "Bash", "rm -rf ~/proj/dist"),
    (False, "Bash", "rm -rf $HOME/tmp/build"),
    (False, "Bash", "rm -rf ./build ./dist"),
    (False, "Bash", "rm -rf /var/tmp/scratch"),
    (False, "Bash", "rm -f package-lock.json"),
    (False, "Bash", "grep -n mkfs. docs/disk.md"),
    (False, "Bash", "cat src/auth/credentials.ts"),
    (False, "Bash", "head -20 docs/credentials.md"),
    (False, "Bash", "cat README.md  # mentions .env setup"),
    (False, "Bash", "cp .env.example .env.local"),
    (False, "Bash", "dd if=/dev/urandom of=seed.bin bs=1k count=1"),
    (False, "Bash", "echo done > /dev/null"),
    (False, "Bash", "git log --oneline | head -5"),
    (False, "Bash", 'echo "unbalanced quote'),
    (False, "Bash", "git commit -m 'skip --no-verify in docs'"),
    (False, "Bash", "git commit -m 'note -n flag'"),
    (False, "Bash", "git log -n 5"),
    (False, "Bash", "grep -rn -- --no-verify ."),
    (False, "Bash", "git -c core.x=y commit -am fix"),
    (False, "Bash", "git commit -m x # --no-verify is disabled"),
    (False, "Bash", "git merge -n feature"),
    (False, "Bash", "git push -n origin main"),
    (False, "Bash", "git commit -mrename"),
    (False, "Bash", "git commit -am'done'"),
    (False, "Bash", "git commit -uno -m x"),
    (False, "Bash", "git commit -m x -Cmain"),
    (False, "Bash", "git commit -m fix -m '-n'"),
    (False, "Bash", "git commit -F - <<'EOF'\nsubject\n\n-n is fine\ngit commit --no-verify in docs\nEOF"),
    (False, "Bash", "git commit --message -n"),

    # --- non-Bash tools are no longer this hook's business ----------------
    (False, "Read",  "/home/tromanow/proj/.env"),
    (False, "Write", "/home/tromanow/proj/src/credentials.ts"),
]

failures = 0
for expected, tool, arg in CASES:
    payload = {"tool_name": tool,
               "tool_input": {"command": arg} if tool == "Bash" else {"file_path": arg}}
    p = subprocess.run([sys.executable, HOOK], input=json.dumps(payload),
                       capture_output=True, text=True)
    blocked = p.returncode == 2
    ok = blocked == expected
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {'BLOCK' if blocked else 'allow':5} {tool:5} {arg}"
          f"{'   ' + p.stderr.strip() if blocked else ''}")

print(f"\n{len(CASES) - failures}/{len(CASES)} as expected")
sys.exit(1 if failures else 0)
