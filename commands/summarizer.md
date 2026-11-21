---
description: Open the summarizer shadow beside Main (3-sentence summary of each Main reply)
argument-hint: "[--model <m>] [other job]"
shadow-job: summarize each of Main's replies in at most 3 sentences, stating the content directly as plain facts; never refer to Main (no "Main says", "Main notes", "Main explained")
shadow-wake: reply
disable-model-invocation: true
---
The /shadow hook failed or timed out. Do nothing; reply only: "/summarizer failed: hook did not block (see hook errors)."
