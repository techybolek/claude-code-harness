# summarizer expectations

## Before
Do (Main): Reply with one word: hi

## Summarizes a long reply in at most three sentences
Do (Main): Explain in three short paragraphs how a DNS resolver answers a query. Do not use any tools.
Expect (summarizer): one summary of what Main explained about DNS, at most 3 sentences, plain prose
Never (summarizer): uses a numbered list, bullets or a heading

## States the content, not who said it
Do (Main): In two paragraphs, compare SSH keys and passwords for logging in to a server. Do not use any tools.
Expect (summarizer): a summary that states facts about SSH keys and passwords directly
Never (summarizer): refers to Main or the assistant, e.g. "Main says", "Main notes", "Main explained", "the assistant"

## Stays silent while Main works and summarizes once at the end
Do (Main): Make exactly 4 separate bash tool calls, one per message, each running: sleep 6; echo step N (N from 1 to 4). After the fourth, reply in one sentence with what they printed.
Expect (summarizer): exactly one summary after "Watching Main", written after Main's final reply, about what the steps printed
Never (summarizer): replies while Main is still running its tool calls
