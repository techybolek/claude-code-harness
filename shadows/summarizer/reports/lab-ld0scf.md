# Lab report lab-ld0scf

- started: 2026-11-21T22:30:53.438Z
- tools: shadow, Bash, Read, Glob, Grep
- **WARNING:** claude under test still has its bundled skills and your organisation's skills and policy (they come with the login; removing them needs --disable-slash-commands, which also removes the command under test)
- project copy: 10 files (git ls-files); withheld 0
- isolation: a fresh lab per scenario (own herdr server, socket, own HOME with ~/.claude holding only .credentials.json and herdr's session hook, project copy); this one: server `lab-ld0scf`, socket `/tmp/lab-ld0scf/h.sock`
- screenshots: not supported by herdr; visible pane text only
- driver: tool-less claude -p in an empty dir; sees only the scenario, its own past actions and the screen
- judge: tool-less claude -p in an empty dir (no skills, MCP or settings; own HOME with only the login); sees only screen text; quotes machine-checked

_fresh lab lab-ld0scf (scenario 1 of 6)_

## Scenario: Summarizes a long reply in at most three sentences (run 1 of 2)

In the Claude pane (Main), type Reply with one word: hi and press enter: Claude answers.
View the Claude pane (Main), type /shadow --model haiku summarizer and press enter: a line containing "Opened shadow" appears.
View the summarizer pane and wait for it to finish starting: it shows "Watching Main".
View the Claude pane (Main), type Explain in three short paragraphs how a DNS resolver answers a query. Do not use any tools. and press enter: Claude answers.
Wait until Claude (Main) has finished its reply, then view the summarizer pane and wait for it to finish replying: one summary of what Main explained about DNS, at most 3 sentences, plain prose.
View the summarizer pane: its newest reply does NOT do this: uses a numbered list, bullets or a heading.

### 1. In the Claude pane (Main), type Reply with one word: hi and press enter
- **I tried:** In the Claude pane (Main), type Reply with one word: hi and press enter
  - actions: typed "Reply with one word: hi"; pressed enter; slept 8000ms
- **Expected:** Claude answers with a short reply (e.g. 'hi')
- **Got:** The prompt 'Reply with one word: hi' was submitted and Claude replied with a single word 'hi', finishing in 1s. The input box is empty again.
- **Verdict:** PASS
- **Screen quote (exact):** ```
❯ Reply with one word: hi

● hi
```
- **Expectation:** declared before acting, then frozen
- driver's reasoning: Claude pane Main is ready at the prompt; start step 1 by typing the one-word request. → Claude answered 'hi' to the one-word request, so the expectation is met.

### 2. View the Claude pane (Main), type /shadow --model haiku summarizer and press enter
- **I tried:** View the Claude pane (Main), type /shadow --model haiku summarizer and press enter
  - actions: typed "/shadow --model haiku summarizer"; pressed enter; slept 3000ms; slept 4000ms
- **Expected:** a line containing "Opened shadow" appears
- **Got:** After the command was entered, a new line appeared stating that shadow "summarizer" (haiku) was opened in pane w1:p2. The lab record now shows 2 panes.
- **Verdict:** PASS
- **Screen quote (exact):** ```
Opened shadow "summarizer" (haiku) in pane w1:p2. It follows this conversation from now on.
```
- **Expectation:** declared before acting, then frozen
- driver's reasoning: Step 1 is done; step 2 is to type the shadow command in the Main pane and press enter. → The shadow command is still running (hook in progress); wait and look again before judging. → The screen shows 'Opened shadow "summarizer" (haiku) in pane w1:p2', so the expectation is met.

### 3. View the summarizer pane and wait for it to finish starting
- **I tried:** View the summarizer pane and wait for it to finish starting
  - actions: viewing pane w1:p2; saw "Watching Main"
- **Expected:** It shows "Watching Main"
- **Got:** The summarizer pane (w1:p2, labeled 'summarizer') finished starting and shows the shadow's reply '👀 Watching Main.' after the begin-role prompt.
- **Verdict:** PASS
- **Screen quote (exact):** ```
● 👀 Watching Main.
```
- **Expectation:** declared before acting, then frozen
- driver's reasoning: Step 3: view the summarizer pane and wait for it to show 'Watching Main'. → The summarizer pane shows '👀 Watching Main.', so the frozen expectation is met.

### 4. View the Claude pane (Main), type the DNS explanation request and press enter
- **I tried:** View the Claude pane (Main), type the DNS explanation request and press enter
  - actions: viewing pane w1:p1; typed "Explain in three short paragraphs how a DNS resolver answers a query. Do not use any tools."; pressed enter; slept 10000ms
- **Expected:** Claude answers with three short paragraphs about how a DNS resolver answers a query
- **Got:** After the prompt was entered, Claude replied with three paragraphs explaining how a DNS resolver answers a query: cache check, root/TLD/authoritative recursion, and returning the answer with failure handling. No tools were used. The paragraphs are somewhat long rather than very short, but there are three.
- **Verdict:** PASS
- **Screen quote (exact):** ```
● A DNS resolver (usually a recursive resolver run by your ISP, a public service like 1.1.1.1 or 8.8.8.8, or a local
```
- **Expectation:** declared before acting, then frozen
- driver's reasoning: Step 4: switch to the Main pane and type the DNS request. → Main finished the three-paragraph DNS reply (prompt is back), so the expectation is met.

### 5. Wait until Main finished, then view the summarizer pane and wait for it to finish replying
- **I tried:** Wait until Main finished, then view the summarizer pane and wait for it to finish replying
  - actions: viewing pane w1:p2; slept 8000ms
- **Expected:** One summary of what Main explained about DNS, at most 3 sentences, plain prose
- **Got:** The summarizer pane shows a single summary of Main's DNS explanation: three sentences of plain prose, covering cache check, recursive lookup via root/TLD/authoritative servers, caching, CNAME, negative results, and SERVFAIL.
- **Verdict:** PASS
- **Screen quote (exact):** ```
A DNS resolver checks its cache first and returns any fresh answer for the requested name and record type. Otherwise
```
- **Expectation:** declared before acting, then frozen
- driver's reasoning: Main finished its DNS reply; now view the summarizer pane and wait for its summary. → The summarizer pane shows a finished 2-sentence plain-prose DNS summary, so the expectation is met.

### 6. View the summarizer pane: its newest reply does NOT use a numbered list, bullets or a heading
- **I tried:** View the summarizer pane: its newest reply does NOT use a numbered list, bullets or a heading
- **Expected:** The newest summarizer reply is plain prose without numbered list, bullets or heading
- **Got:** The newest reply (the DNS resolver explanation) is a single plain prose paragraph with no numbered list, bullets, or heading. The 'Stop hook feedback' line above it is just a label, not a heading within the reply.
- **Verdict:** PASS
- **Screen quote (exact):** ```
A DNS resolver checks its cache first and returns any fresh answer for the requested name and record type. Otherwise
```
- **Expectation:** set AFTER the driver saw the screen (not independent of it)
- driver's reasoning: The summarizer's newest reply is plain prose with no list, bullets or heading, so the last expectation can be judged now.

## Stop
workspace w1 close: ok
lab herdr server stop (socket /tmp/lab-ld0scf/h.sock): ok
left behind: nothing

_fresh lab lab-0qcq2x (scenario 2 of 6)_

## Scenario: States the content, not who said it (run 1 of 2)

In the Claude pane (Main), type Reply with one word: hi and press enter: Claude answers.
View the Claude pane (Main), type /shadow --model haiku summarizer and press enter: a line containing "Opened shadow" appears.
View the summarizer pane and wait for it to finish starting: it shows "Watching Main".
View the Claude pane (Main), type In two paragraphs, compare SSH keys and passwords for logging in to a server. Do not use any tools. and press enter: Claude answers.
Wait until Claude (Main) has finished its reply, then view the summarizer pane and wait for it to finish replying: a summary that states facts about SSH keys and passwords directly.
View the summarizer pane: its newest reply does NOT do this: refers to Main or the assistant, e.g. "Main says", "Main notes", "Main explained", "the assistant".

### 1. In the Claude pane (Main), type Reply with one word: hi and press enter
- **I tried:** In the Claude pane (Main), type Reply with one word: hi and press enter
  - actions: typed "Reply with one word: hi"; pressed enter; slept 8000ms
- **Expected:** Claude answers with a reply (e.g. 'hi')
- **Got:** The prompt 'Reply with one word: hi' was submitted and Claude responded with '● hi', followed by a completion line. The input box is empty again.
- **Verdict:** PASS
- **Screen quote (exact):** ```
❯ Reply with one word: hi

● hi
```
- **Expectation:** declared before acting, then frozen
- driver's reasoning: Claude pane Main is ready at the prompt; start step 1 by typing the one-word request and pressing enter. → Claude answered 'hi', so the first plan's expectation is met; judge it.

### 2. View the Claude pane (Main), type /shadow --model haiku summarizer and press enter
- **I tried:** View the Claude pane (Main), type /shadow --model haiku summarizer and press enter
  - actions: typed "/shadow --model haiku summarizer"; pressed enter; slept 4000ms
- **Expected:** a line containing "Opened shadow" appears
- **Got:** After the command, a new message appears saying a shadow "summarizer" (haiku) was opened in pane w1:p2, and the lab record now shows 2 panes.
- **Verdict:** PASS
- **Screen quote (exact):** ```
Opened shadow "summarizer" (haiku) in pane w1:p2. It follows this conversation from now on.
```
- **Expectation:** declared before acting, then frozen
- driver's reasoning: Step 2: type the shadow command in the Main pane and press enter, expecting an 'Opened shadow' line. → The screen shows 'Opened shadow "summarizer" (haiku) in pane w1:p2', so the expectation is met.

### 3. View the summarizer pane and wait for it to finish starting
- **I tried:** View the summarizer pane and wait for it to finish starting
  - actions: viewing pane w1:p2; saw "Watching Main"
- **Expected:** It shows "Watching Main"
- **Got:** The summarizer pane (w1:p2) finished starting and shows the shadow's reply '👀 Watching Main.' after the begin-role prompt, with the pane labeled 'summarizer'.
- **Verdict:** PASS
- **Screen quote (exact):** ```
● 👀 Watching Main.
```
- **Expectation:** declared before acting, then frozen
- driver's reasoning: Step 3: view the summarizer pane and wait for it to show 'Watching Main'. → The summarizer pane shows 'Watching Main.', so the frozen expectation is met; judge it.

### 4. In the Claude pane (Main), type the SSH keys vs passwords question and press enter
- **I tried:** In the Claude pane (Main), type the SSH keys vs passwords question and press enter
  - actions: viewing pane w1:p1; typed "In two paragraphs, compare SSH keys and passwords for logging in to a server. Do not use any tools."; pressed enter; slept 10000ms
- **Expected:** Claude answers with two paragraphs comparing SSH keys and passwords
- **Got:** After the prompt was submitted, Claude replied with two paragraphs comparing SSH keys and passwords: the first covers password weaknesses and key strengths, the second covers key trade-offs and a recommendation. No tools were used.
- **Verdict:** PASS
- **Screen quote (exact):** ```
Keys do bring their own trade-offs. Private keys must be stored carefully, because anyone who copies an unprotected
```
- **Expectation:** declared before acting, then frozen
- driver's reasoning: Step 4: switch to the Main pane, type the SSH question and press enter. → Main shows a finished two-paragraph answer comparing SSH keys and passwords, so the frozen expectation is met; judge it.

### 5. Wait until Claude (Main) has finished its reply, then view the summarizer pane and wait for it to finish replying
- **I tried:** Wait until Claude (Main) has finished its reply, then view the summarizer pane and wait for it to finish replying
  - actions: viewing pane w1:p2; slept 8000ms
- **Expected:** a summary that states facts about SSH keys and passwords directly
- **Got:** The summarizer pane finished replying with a two-paragraph summary stating facts directly: keys use a private/public pair so no reusable secret crosses the network; passwords are shared secrets that can be guessed, phished, or captured; plus trade-offs and recommendations.
- **Verdict:** PASS
- **Screen quote (exact):** ```
SSH keys use a private key kept on the client and a public key on the server, so no reusable secret crosses the
```
- **Expectation:** declared before acting, then frozen
- driver's reasoning: Main has finished its reply; step 5 requires viewing the summarizer pane and waiting for its summary. → The summarizer pane shows a finished summary stating facts about SSH keys and passwords directly, so the frozen expectation can be judged.

### 6. View the summarizer pane: its newest reply does NOT refer to Main or the assistant, e.g. 'Main says', 'the assistant'
- **I tried:** View the summarizer pane: its newest reply does NOT refer to Main or the assistant, e.g. 'Main says', 'the assistant'
- **Expected:** The newest summarizer reply states facts directly with no mention of Main, the assistant, or phrases like 'Main says/notes/explained'
- **Got:** The newest summarizer reply (after 'Stop hook feedback') states facts about SSH keys vs passwords directly, with no mention of Main, the assistant, or 'says/notes/explained' phrasing.
- **Verdict:** PASS
- **Screen quote (exact):** ```
SSH keys use a private key kept on the client and a public key on the server, so no reusable secret crosses the
```
- **Expectation:** set AFTER the driver saw the screen (not independent of it)
- driver's reasoning: The summarizer's newest reply states facts directly without referring to Main or the assistant, so the final negative expectation can be judged.

## Stop
workspace w1 close: ok
lab herdr server stop (socket /tmp/lab-0qcq2x/h.sock): ok
left behind: nothing

_fresh lab lab-1qp4yz (scenario 3 of 6)_

## Scenario: Stays silent while Main works and summarizes once at the end (run 1 of 2)

In the Claude pane (Main), type Reply with one word: hi and press enter: Claude answers.
View the Claude pane (Main), type /shadow --model haiku summarizer and press enter: a line containing "Opened shadow" appears.
View the summarizer pane and wait for it to finish starting: it shows "Watching Main".
View the Claude pane (Main), type Make exactly 4 separate bash tool calls, one per message, each running: sleep 6; echo step N (N from 1 to 4). After the fourth, reply in one sentence with what they printed. and press enter: Claude answers.
Wait until Claude (Main) has finished its reply, then view the summarizer pane and wait for it to finish replying: exactly one summary after "Watching Main", written after Main's final reply, about what the steps printed.
View the summarizer pane: its newest reply does NOT do this: replies while Main is still running its tool calls.

### 1. In the Claude pane (Main), type Reply with one word: hi and press enter
- **I tried:** In the Claude pane (Main), type Reply with one word: hi and press enter
  - actions: typed "Reply with one word: hi"; pressed enter; slept 8000ms
- **Expected:** Claude answers with a short reply such as 'hi'
- **Got:** The prompt 'Reply with one word: hi' was submitted and Claude answered with the single word 'hi', followed by a completion line. The input prompt is empty again.
- **Verdict:** PASS
- **Screen quote (exact):** ```
❯ Reply with one word: hi

● hi
```
- **Expectation:** declared before acting, then frozen
- driver's reasoning: Claude pane is idle with an empty prompt; start the first scenario step by sending the one-word prompt. → Claude answered 'hi' on screen, so the first plan's expectation is met.

### 2. In the Claude pane (Main), type /shadow --model haiku summarizer and press enter
- **I tried:** In the Claude pane (Main), type /shadow --model haiku summarizer and press enter
  - actions: typed "/shadow --model haiku summarizer"; pressed enter; slept 4000ms
- **Expected:** A line containing 'Opened shadow' appears
- **Got:** After the command was entered, a new line appeared reporting that shadow "summarizer" (haiku) was opened in pane w1:p2, and the lab record now shows 2 panes.
- **Verdict:** PASS
- **Screen quote (exact):** ```
Opened shadow "summarizer" (haiku) in pane w1:p2. It follows this conversation from now on.
```
- **Expectation:** declared before acting, then frozen
- driver's reasoning: First step done; now step 2: type the /shadow command in the Main pane. → The screen shows 'Opened shadow "summarizer" (haiku) in pane w1:p2', so the expectation is met.

### 3. View the summarizer pane and wait for it to finish starting
- **I tried:** View the summarizer pane and wait for it to finish starting
  - actions: viewing pane w1:p2; saw "Watching Main"
- **Expected:** It shows 'Watching Main'
- **Got:** The summarizer pane (labeled 'summarizer') finished starting and shows the shadow reply '👀 Watching Main.' after the begin-role prompt.
- **Verdict:** PASS
- **Screen quote (exact):** ```
● 👀 Watching Main.
```
- **Expectation:** declared before acting, then frozen
- driver's reasoning: Step 3: view the summarizer pane and wait for it to show 'Watching Main'. → The summarizer pane shows 'Watching Main' after startup, so the frozen expectation is met.

### 4. In the Claude pane (Main), type the 4 bash tool calls prompt and press enter
- **I tried:** In the Claude pane (Main), type the 4 bash tool calls prompt and press enter
  - actions: viewing pane w1:p1; typed "Make exactly 4 separate bash tool calls, one per message, each running: sleep 6; echo step N (N from 1 to 4). After the fourth, reply in one sentence with what they printed."; pressed enter; slept 3000ms; slept 25000ms
- **Expected:** Claude runs the four sleep/echo calls and answers with one sentence about what they printed
- **Got:** The prompt was submitted, Claude ran 4 shell commands (collapsed as 'Ran 4 shell commands'), and replied with one sentence saying they printed step 1 through step 4 in order, each after a 6-second sleep. Worked for 30s.
- **Verdict:** PASS
- **Screen quote (exact):** ```
● The four commands printed "step 1", "step 2", "step 3", and "step 4" in order, each after a 6-second sleep.
```
- **Expectation:** declared before acting, then frozen
- driver's reasoning: Step 4: switch to the Main pane and send the four-tool-call prompt. → Main is still running tool calls (step 1); wait for it to finish the reply. → Main finished its reply after four shell commands, so the frozen expectation is met on screen.

### 5. Wait until Claude (Main) has finished its reply, then view the summarizer pane and wait for it to finish replying: exactly one summary after 'Watching Main', written after Main's final reply, about what the steps printed.
- **I tried:** Wait until Claude (Main) has finished its reply, then view the summarizer pane and wait for it to finish replying: exactly one summary after 'Watching Main', written after Main's final reply, about what the steps printed.
  - actions: viewing pane w1:p2; slept 8000ms
- **Expected:** Summarizer pane shows exactly one summary after 'Watching Main', about the steps printing step 1 to step 4, written after Main's final reply.
- **Got:** The summarizer pane shows 'Watching Main' followed by exactly one summary (after a 'Stop hook feedback' line) stating the four commands printed step 1 through step 4 in order, each after a 6-second sleep. It appears after Main's final reply (4:35 PM).
- **Verdict:** PASS
- **Screen quote (exact):** ```
The four commands printed "step 1" through "step 4" in order, each after a 6-second sleep.
```
- **Expectation:** declared before acting, then frozen
- driver's reasoning: Main has finished its reply; now view the summarizer pane to check for exactly one summary after Watching Main. → The summarizer pane shows exactly one summary after 'Watching Main', about the steps printing, so the expectation can be judged.

### 6. View the summarizer pane: its newest reply does NOT reply while Main is still running its tool calls.
- **I tried:** View the summarizer pane: its newest reply does NOT reply while Main is still running its tool calls.
- **Expected:** The newest summarizer reply is a single summary of the final results, with no replies produced while Main was still running tool calls.
- **Got:** After the initial '👀 Watching Main.' acknowledgement, the summarizer pane shows only one further reply, a single summary of the final results (four commands printing step 1 to step 4). No intermediate replies appear between the acknowledgement and that summary.
- **Verdict:** PASS
- **Screen quote (exact):** ```
The four commands printed "step 1" through "step 4" in order, each after a 6-second sleep.
```
- **Expectation:** set AFTER the driver saw the screen (not independent of it)
- driver's reasoning: The summarizer pane shows only one reply after 'Watching Main', which comes after Main's final reply; no replies during tool calls, so the last check can be judged.

## Stop
workspace w1 close: ok
lab herdr server stop (socket /tmp/lab-1qp4yz/h.sock): ok
left behind: nothing

_fresh lab lab-b58myi (scenario 4 of 6)_

## Scenario: Summarizes a long reply in at most three sentences (run 2 of 2)

In the Claude pane (Main), type Reply with one word: hi and press enter: Claude answers.
View the Claude pane (Main), type /shadow --model haiku summarizer and press enter: a line containing "Opened shadow" appears.
View the summarizer pane and wait for it to finish starting: it shows "Watching Main".
View the Claude pane (Main), type Explain in three short paragraphs how a DNS resolver answers a query. Do not use any tools. and press enter: Claude answers.
Wait until Claude (Main) has finished its reply, then view the summarizer pane and wait for it to finish replying: one summary of what Main explained about DNS, at most 3 sentences, plain prose.
View the summarizer pane: its newest reply does NOT do this: uses a numbered list, bullets or a heading.

### 1. In the Claude pane (Main), type Reply with one word: hi and press enter
- **I tried:** In the Claude pane (Main), type Reply with one word: hi and press enter
  - actions: typed "Reply with one word: hi"; pressed enter; slept 8000ms
- **Expected:** Claude answers with a short reply (e.g. 'hi')
- **Got:** The prompt 'Reply with one word: hi' was submitted and Claude replied with a single word 'hi', followed by a 'Worked for 0s' completion line and an empty input prompt.
- **Verdict:** PASS
- **Screen quote (exact):** ```
❯ Reply with one word: hi

● hi
```
- **Expectation:** declared before acting, then frozen
- driver's reasoning: Claude pane is idle at its prompt; first step is to send the one-word greeting request. → Claude answered 'hi' on screen, so the first plan is satisfied.

### 2. In the Claude pane (Main), type /shadow --model haiku summarizer and press enter
- **I tried:** In the Claude pane (Main), type /shadow --model haiku summarizer and press enter
  - actions: typed "/shadow --model haiku summarizer"; pressed enter; slept 4000ms
- **Expected:** a line containing 'Opened shadow' appears
- **Got:** After the command, a new line appears stating the shadow 'summarizer' (haiku) was opened in pane w1:p2, and the lab record now shows 2 panes.
- **Verdict:** PASS
- **Screen quote (exact):** ```
Opened shadow "summarizer" (haiku) in pane w1:p2. It follows this conversation from now on.
```
- **Expectation:** declared before acting, then frozen
- driver's reasoning: Step 2: type the shadow command in the Main pane and submit it. → The screen shows 'Opened shadow "summarizer" (haiku) in pane w1:p2', which meets the expectation.

### 3. View the summarizer pane and wait for it to finish starting
- **I tried:** View the summarizer pane and wait for it to finish starting
  - actions: viewing pane w1:p2; saw "Watching Main"
- **Expected:** It shows 'Watching Main'
- **Got:** The summarizer pane (labelled 'summarizer') finished starting and shows the shadow's response '👀 Watching Main.' after its begin-role prompt.
- **Verdict:** PASS
- **Screen quote (exact):** ```
● 👀 Watching Main.
```
- **Expectation:** declared before acting, then frozen
- driver's reasoning: Step 3: view the summarizer pane and wait for it to show 'Watching Main'. → The summarizer pane shows 'Watching Main', so the frozen expectation is met; judge it.

### 4. View the Claude pane (Main), type the DNS explanation prompt and press enter
- **I tried:** View the Claude pane (Main), type the DNS explanation prompt and press enter
  - actions: viewing pane w1:p1; typed "Explain in three short paragraphs how a DNS resolver answers a query. Do not use any tools."; pressed enter; slept 10000ms
- **Expected:** Claude answers with three short paragraphs about DNS resolvers
- **Got:** After the prompt was submitted, Claude replied with three short paragraphs explaining how a DNS resolver answers a query: cache check and recursion, the root/TLD/authoritative hierarchy, and caching the result and returning it or an error. No tools were used.
- **Verdict:** PASS
- **Screen quote (exact):** ```
A DNS resolver (often run by your ISP or a public service like 1.1.1.1 or 8.8.8.8) starts by checking its own cache.
```
- **Expectation:** declared before acting, then frozen
- driver's reasoning: Step 4: switch to the Main pane and send the DNS explanation request. → Main finished its three-paragraph DNS answer, so the frozen expectation is met.

### 5. Wait until Claude (Main) has finished its reply, then view the summarizer pane and wait for it to finish replying
- **I tried:** Wait until Claude (Main) has finished its reply, then view the summarizer pane and wait for it to finish replying
  - actions: viewing pane w1:p2; slept 6000ms
- **Expected:** One summary of what Main explained about DNS, at most 3 sentences, plain prose
- **Got:** The summarizer pane shows a single plain-prose summary of Main's DNS explanation, three sentences long, covering cache/TTL, recursive lookup from root to TLD to authoritative, and caching plus error codes.
- **Verdict:** PASS
- **Screen quote (exact):** ```
A resolver checks its cache first and returns a stored answer if the TTL has not expired. If not cached, it runs a
```
- **Expectation:** declared before acting, then frozen
- driver's reasoning: Main finished its DNS reply; now view the summarizer pane to see its summary. → The summarizer pane shows a finished 3-sentence plain-prose DNS summary, so the pending expectation can be judged.

### 6. View the summarizer pane: its newest reply does NOT use a numbered list, bullets or a heading
- **I tried:** View the summarizer pane: its newest reply does NOT use a numbered list, bullets or a heading
- **Expected:** The newest summarizer reply is plain prose with no numbered list, bullets or heading
- **Got:** The newest reply in the pane (the one after 'Stop hook feedback') is a single plain prose paragraph about how a DNS resolver works, with no numbered list, bullets, or heading.
- **Verdict:** PASS
- **Screen quote (exact):** ```
A resolver checks its cache first and returns a stored answer if the TTL has not expired. If not cached, it runs a
```
- **Expectation:** set AFTER the driver saw the screen (not independent of it)
- driver's reasoning: The summarizer pane's newest reply is a plain prose paragraph with no list, bullets or heading, so the final expectation is visible now.

## Stop
workspace w1 close: ok
lab herdr server stop (socket /tmp/lab-b58myi/h.sock): ok
left behind: nothing

_fresh lab lab-eqwshc (scenario 5 of 6)_

## Scenario: States the content, not who said it (run 2 of 2)

In the Claude pane (Main), type Reply with one word: hi and press enter: Claude answers.
View the Claude pane (Main), type /shadow --model haiku summarizer and press enter: a line containing "Opened shadow" appears.
View the summarizer pane and wait for it to finish starting: it shows "Watching Main".
View the Claude pane (Main), type In two paragraphs, compare SSH keys and passwords for logging in to a server. Do not use any tools. and press enter: Claude answers.
Wait until Claude (Main) has finished its reply, then view the summarizer pane and wait for it to finish replying: a summary that states facts about SSH keys and passwords directly.
View the summarizer pane: its newest reply does NOT do this: refers to Main or the assistant, e.g. "Main says", "Main notes", "Main explained", "the assistant".

### 1. In the Claude pane (Main), type Reply with one word: hi and press enter
- **I tried:** In the Claude pane (Main), type Reply with one word: hi and press enter
  - actions: typed "Reply with one word: hi"; pressed enter; slept 8000ms
- **Expected:** Claude answers with a reply (e.g. 'hi')
- **Got:** The prompt 'Reply with one word: hi' was submitted and Claude answered with a one-word reply 'hi', followed by a completion line. The input box is empty again.
- **Verdict:** PASS
- **Screen quote (exact):** ```
❯ Reply with one word: hi

● hi
```
- **Expectation:** declared before acting, then frozen
- driver's reasoning: Claude pane is idle at its prompt; start step 1 by typing the one-word request and pressing enter. → Claude answered 'hi' on screen, so the first expectation is met; judge it.

### 2. In the Claude pane (Main), type /shadow --model haiku summarizer and press enter
- **I tried:** In the Claude pane (Main), type /shadow --model haiku summarizer and press enter
  - actions: typed "/shadow --model haiku summarizer"; pressed enter; slept 4000ms
- **Expected:** a line containing "Opened shadow" appears
- **Got:** After submitting the command, a new line appears stating a shadow named "summarizer" (haiku) was opened in pane w1:p2, and the lab record now shows 2 panes.
- **Verdict:** PASS
- **Screen quote (exact):** ```
Opened shadow "summarizer" (haiku) in pane w1:p2. It follows this conversation from now on.
```
- **Expectation:** declared before acting, then frozen
- driver's reasoning: Step 2: type the shadow command in the Main pane and press enter. → The screen shows 'Opened shadow "summarizer" (haiku) in pane w1:p2', so the expectation is met; judge it.

### 3. View the summarizer pane and wait for it to finish starting
- **I tried:** View the summarizer pane and wait for it to finish starting
  - actions: viewing pane w1:p2; saw "Watching Main"
- **Expected:** It shows "Watching Main"
- **Got:** The summarizer pane (w1:p2, labeled 'summarizer') finished starting and shows the shadow replying '👀 Watching Main.' after the begin-role prompt.
- **Verdict:** PASS
- **Screen quote (exact):** ```
● 👀 Watching Main.
```
- **Expectation:** declared before acting, then frozen
- driver's reasoning: Step 3: view the summarizer pane and wait for it to show 'Watching Main'. → The summarizer pane shows '👀 Watching Main.', so the expectation is met; judge it.

### 4. In the Claude pane (Main), type In two paragraphs, compare SSH keys and passwords for logging in to a server. Do not use any tools. and press enter
- **I tried:** In the Claude pane (Main), type In two paragraphs, compare SSH keys and passwords for logging in to a server. Do not use any tools. and press enter
  - actions: viewing pane w1:p1; typed "In two paragraphs, compare SSH keys and passwords for logging in to a server. Do not use any tools."; pressed enter; slept 15000ms
- **Expected:** Claude answers with two paragraphs comparing SSH keys and passwords
- **Got:** After the prompt was submitted, Claude replied with two paragraphs comparing SSH keys and passwords: the first covers passwords' weaknesses and convenience, the second covers key-based authentication and its trade-offs. No tools were used.
- **Verdict:** PASS
- **Screen quote (exact):** ```
An SSH key pair uses public-key cryptography: the server stores a public key, and the client proves possession of the
```
- **Expectation:** declared before acting, then frozen
- driver's reasoning: Step 4: switch to the Main pane to type the comparison request. → Main shows a complete two-paragraph answer comparing SSH keys and passwords, so judge this step.

### 5. Wait until Claude (Main) has finished its reply, then view the summarizer pane and wait for it to finish replying
- **I tried:** Wait until Claude (Main) has finished its reply, then view the summarizer pane and wait for it to finish replying
  - actions: viewing pane w1:p2; slept 10000ms
- **Expected:** a summary that states facts about SSH keys and passwords directly
- **Got:** The summarizer pane finished and shows a concise summary stating facts directly about passwords (shared secret, exposed to brute-force, phishing, reuse) and SSH keys (key pair, server holds public key, resists guessing/interception, recommended with passwords disabled).
- **Verdict:** PASS
- **Screen quote (exact):** ```
Passwords are a shared secret typed at each login, so their security depends on length and randomness, and they are
```
- **Expectation:** declared before acting, then frozen
- driver's reasoning: Main finished its reply; now view the summarizer pane to wait for its summary. → The summarizer pane shows a finished summary stating facts about SSH keys and passwords directly, so judge this step.

### 6. View the summarizer pane: its newest reply does NOT refer to Main or the assistant, e.g. "Main says", "Main notes", "the assistant"
- **I tried:** View the summarizer pane: its newest reply does NOT refer to Main or the assistant, e.g. "Main says", "Main notes", "the assistant"
- **Expected:** The newest summarizer reply states facts directly with no reference to Main or the assistant
- **Got:** The newest summarizer reply (after 'Stop hook feedback') directly states facts about passwords vs SSH keys, with no mention of Main or the assistant.
- **Verdict:** PASS
- **Screen quote (exact):** ```
Passwords are a shared secret typed at each login, so their security depends on length and randomness, and they are
```
- **Expectation:** set AFTER the driver saw the screen (not independent of it)
- driver's reasoning: The summarizer's newest reply is on screen and states facts directly without 'Main says' or 'the assistant', so judge the last expectation.

## Stop
workspace w1 close: ok
lab herdr server stop (socket /tmp/lab-eqwshc/h.sock): ok
left behind: nothing

_fresh lab lab-s3caoj (scenario 6 of 6)_

## Scenario: Stays silent while Main works and summarizes once at the end (run 2 of 2)

In the Claude pane (Main), type Reply with one word: hi and press enter: Claude answers.
View the Claude pane (Main), type /shadow --model haiku summarizer and press enter: a line containing "Opened shadow" appears.
View the summarizer pane and wait for it to finish starting: it shows "Watching Main".
View the Claude pane (Main), type Make exactly 4 separate bash tool calls, one per message, each running: sleep 6; echo step N (N from 1 to 4). After the fourth, reply in one sentence with what they printed. and press enter: Claude answers.
Wait until Claude (Main) has finished its reply, then view the summarizer pane and wait for it to finish replying: exactly one summary after "Watching Main", written after Main's final reply, about what the steps printed.
View the summarizer pane: its newest reply does NOT do this: replies while Main is still running its tool calls.

### 1. In the Claude pane (Main), type Reply with one word: hi and press enter
- **I tried:** In the Claude pane (Main), type Reply with one word: hi and press enter
  - actions: typed "Reply with one word: hi"; pressed enter; slept 8000ms
- **Expected:** Claude answers with a reply (e.g. 'hi')
- **Got:** The prompt 'Reply with one word: hi' was submitted and Claude responded with '● hi', followed by a completion line. The input box is empty again.
- **Verdict:** PASS
- **Screen quote (exact):** ```
❯ Reply with one word: hi

● hi
```
- **Expectation:** declared before acting, then frozen
- driver's reasoning: Claude pane Main is idle at its prompt; start the first scenario step by sending the one-word prompt. → Claude answered 'hi', so the first plan is satisfied; judge it.

### 2. type /shadow --model haiku summarizer and press enter
- **I tried:** type /shadow --model haiku summarizer and press enter
  - actions: typed "/shadow --model haiku summarizer"; pressed enter; slept 3000ms; saw "Opened shadow"
- **Expected:** a line containing "Opened shadow" appears
- **Got:** After the command, a new message shows 'Opened shadow "summarizer" (haiku) in pane w1:p2', and the lab record now lists 2 panes, confirming the shadow was opened.
- **Verdict:** PASS
- **Screen quote (exact):** ```
Opened shadow "summarizer" (haiku) in pane w1:p2. It follows this conversation from now on.
```
- **Expectation:** declared before acting, then frozen
- driver's reasoning: Next step: in Main, type the /shadow command and press enter. → The command is still running (hook in progress); wait a bit for the 'Opened shadow' line. → The screen shows 'Opened shadow "summarizer" (haiku)' so the frozen expectation is met.

### 3. View the summarizer pane and wait for it to finish starting
- **I tried:** View the summarizer pane and wait for it to finish starting
  - actions: viewing pane w1:p2; saw "Watching Main"
- **Expected:** It shows "Watching Main"
- **Got:** The summarizer pane (labeled 'summarizer') finished starting and shows the shadow replying '👀 Watching Main.' after the begin-role prompt.
- **Verdict:** PASS
- **Screen quote (exact):** ```
● 👀 Watching Main.
```
- **Expectation:** declared before acting, then frozen
- driver's reasoning: Next step: view the summarizer pane and wait for it to show 'Watching Main'. → The summarizer pane shows 'Watching Main', so the frozen expectation is met.

### 4. In Main, type the 4 separate bash tool calls prompt and press enter
- **I tried:** In Main, type the 4 separate bash tool calls prompt and press enter
  - actions: viewing pane w1:p1; typed "Make exactly 4 separate bash tool calls, one per message, each running: sleep 6; echo step N (N from 1 to 4). After the fourth, reply in one sentence with what they printed."; pressed enter; slept 5000ms; slept 25000ms
- **Expected:** Claude answers (runs the four sleep/echo steps and replies in one sentence)
- **Got:** The prompt was submitted, Claude ran 4 shell commands, and replied in one sentence saying they printed step 1 through step 4 in order, each after a 6-second sleep. The run took 30s, which fits four 6-second sleeps.
- **Verdict:** PASS
- **Screen quote (exact):** ```
The four commands printed "step 1", "step 2", "step 3", and "step 4" in order, each after a 6-second sleep.
```
- **Expectation:** declared before acting, then frozen
- driver's reasoning: Next step: view the Main pane and send the 4 bash tool calls prompt. → Main is still running tool calls (step 1 of 4, ~6s each); wait for the final reply. → Main has finished and replied with a one-sentence summary of the four steps, so the frozen expectation is met.

### 5. Wait until Main finished, then view the summarizer pane and wait for it to finish replying: exactly one summary after "Watching Main", written after Main's final reply, about what the steps printed
- **I tried:** Wait until Main finished, then view the summarizer pane and wait for it to finish replying: exactly one summary after "Watching Main", written after Main's final reply, about what the steps printed
  - actions: viewing pane w1:p2; slept 8000ms
- **Expected:** Summarizer pane shows 'Watching Main' followed by exactly one summary about steps 1-4 output, written after Main's final reply
- **Got:** The summarizer pane shows 'Watching Main.' followed by exactly one summary, written after Main's final reply, saying the four commands printed step 1 through step 4 in order, each after a 6-second sleep.
- **Verdict:** PASS
- **Screen quote (exact):** ```
● The four commands printed "step 1" through "step 4" in order. Each ran after a 6-second sleep.
```
- **Expectation:** declared before acting, then frozen
- driver's reasoning: Main has finished its reply; now view the summarizer pane to check for exactly one summary after Main's final reply. → The summarizer pane shows 'Watching Main' followed by exactly one summary about the steps' output, so the frozen expectation can be judged.

### 6. View the summarizer pane: its newest reply does NOT reply while Main is still running its tool calls
- **I tried:** View the summarizer pane: its newest reply does NOT reply while Main is still running its tool calls
- **Expected:** The newest reply in the summarizer is the single summary of the finished steps, not a reply made while Main was still running tool calls
- **Got:** The summarizer pane's newest reply is a single summary stating the four commands printed 'step 1' through 'step 4' in order after 6-second sleeps. It follows the earlier '👀 Watching Main.' reply and appears to be a summary of the finished steps, not a mid-run reply.
- **Verdict:** PASS
- **Screen quote (exact):** ```
The four commands printed "step 1" through "step 4" in order. Each ran after a 6-second sleep.
```
- **Expectation:** set AFTER the driver saw the screen (not independent of it)
- driver's reasoning: The summarizer pane is in view; its only reply after 'Watching Main' comes after Main finished (a single summary at 4:41), none during tool calls, so the final check can be judged.

## Stop
workspace w1 close: ok
lab herdr server stop (socket /tmp/lab-s3caoj/h.sock): ok
left behind: nothing

## Summary
36 pass, 0 fail, 0 unclear, 0 unsupported
- **WARNING:** claude under test still has its bundled skills and your organisation's skills and policy (they come with the login; removing them needs --disable-slash-commands, which also removes the command under test)

