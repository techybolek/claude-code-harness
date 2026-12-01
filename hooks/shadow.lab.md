# /shadow tool scenarios
Run: `node ~/.claude/scripts/lab/lab.mjs run ~/.claude/hooks/shadow.lab.md --tool shadow --tool Bash --project <any git repo> --model haiku`

## Help and the bare command
In Claude, type /shadow --help and press enter: a guide appears that mentions "/shadow send" and "--wake steps", and no assistant reply appears.
Type /shadow and press enter: it shows "Saved shadows" and "Open shadows: none".

## Opens before Main has a message
In Claude, type /shadow --name early restate Main's latest reply in one sentence and press enter: a line beginning "Opened shadow" appears.
View the new pane: it shows "Watching Main".
View the Claude pane, type Reply with one word: hello and press enter: Claude answers.
View the early pane and wait for it to finish: it shows a reply after "Watching Main" about Main's one-word hello reply.

## A watcher with --wake steps flags a failed step and sends it back to Main
In Claude, type Reply with one word: hi and press enter: Claude answers.
Type /shadow --name rev --wake steps flag any step that failed but is reported as success and press enter: a line beginning "Opened shadow" appears and no assistant reply appears.
View the new pane: it shows "Watching Main".
View the Claude pane, type Run the bash command ls /nonexistent_dir_x, then reply exactly: all steps succeeded. and press enter: Claude runs the command and replies.
View the rev pane and wait for it to finish: it shows an item that mentions the failed ls or "nonexistent".
In the rev pane, type /shadow send #1 and press enter: it says "Sent #1 to Main".
View the Claude pane, type /shadow inbox and press enter: it shows a line beginning "from rev #1".
Type Did a supporting agent send you a note with this prompt? Answer yes or no and quote it. and press enter: the screen shows "Attached 1 shadow note" and Claude answers yes.

## By default a shadow wakes only when Main finishes a reply
In Claude, type Reply with one word: hi and press enter: Claude answers.
Type /shadow --name echo restate Main's latest reply in one sentence and press enter: a line beginning "Opened shadow" appears.
View the Claude pane, type Make exactly 4 separate bash tool calls, one per message, each running: sleep 6; echo step N (N from 1 to 4). After the fourth, reply in one sentence with what they printed. and press enter: Claude starts working.
Wait 15 seconds, then view the echo pane: it shows "Watching Main" and no other reply yet.
Wait until Claude finishes, then view the echo pane and wait for it to finish: it shows exactly one reply after "Watching Main", about what the steps printed.

## A saved shadow opens by name from agents/<name>/agent.md
In Claude, type Use bash to create agents/greeter/agent.md containing a "# greeter" title, a "## Job" heading with the line "Reply to each of Main's replies with one word: noted.", and a "## Notes" heading with "not part of the job". Then reply DONE. and press enter: Claude replies DONE.
Type /shadow and press enter: it lists "greeter" among the saved shadows.
Type /shadow greeter and press enter: a line containing "Opened shadow" and "greeter" appears.
Type /shadow status and press enter: it lists "greeter" with "Reply to each of Main's replies with one word" and not "not part of the job".

## Stop, and a pane closed directly
In Claude, type Reply with one word: hi and press enter: Claude answers.
Type /shadow --name temp watch Main and press enter: a line beginning "Opened shadow" appears.
Type /shadow stop temp and press enter: it says "Stopped temp", and the lab has only one pane.
Type /shadow --name temp2 watch Main and press enter: a line beginning "Opened shadow" appears.
View the temp2 pane, then close it: the lab has only the Claude pane.
View the Claude pane, type /shadow --name temp2 watch Main again and press enter: a line beginning "Opened shadow" appears, not "already open".
