---
name: explain-process
description: "Explain to a complete beginner how a BAS or a tax return works, step by step: what it is, who needs it, what to collect, what AI Accounting does at each step, what the user or their accountant does, and when it is due. Use when the user asks how BAS or tax returns work, what they need to do, where to start, or says they are new to this. To actually do the work, use manage-accounting."
---

## Tell the user which skill is running

After loading these instructions and before doing this work, say in chat: “I’m using AI Accounting’s How BAS and Tax Returns Work skill.” Say it once per request.

# Explain the BAS and tax return process

The user knows nothing about BAS or tax returns. Teach them the process so they can do it with AI Accounting. Read [the process guide](references/process-guide.md) before answering: it has the steps, plain-language terms and which skill does each step.

## Find out what they need

Work out three things, from what the user said, a workspace already used in this chat, or case memory (`../manage-accounting/references/case-workflow.md`):

1. BAS, tax return, or both.
2. Business type: sole trader or company (or not sure).
3. For BAS: registered for GST, and whether they have employees.

Ask only what is still unknown, in one short message, each with a plain answer to pick (for example "Sole trader (just you, using your own name and ABN) or company (Pty Ltd)?"). If they are not sure, explain the difference in one line and carry on with the most common case, saying which one you assumed.

## How to explain

- Plain words. No jargon unless you explain it in the same sentence the first time (for example "GST credits: the GST you paid on business purchases, which you get back").
- Start with the big picture in at most three short sentences: what it is, why it matters, how often.
- Then one table of the steps, using the guide for their case:

  | Step | What happens | What you need | Who does it |
  |---:|---|---|---|

  "Who does it" is AI Accounting (name the skill in plain words, for example "AI Accounting reads your bank statements"), you, or your accountant/registered agent.
- Then the due date for their next period, and a "Words you'll see" table with only the terms used in your answer (Term | Meaning, one line each).
- End with one clear next action, for example "Ready? Say **Set up my accounting** and I'll start with step 1." If a workspace is already set up, offer **Manage my BAS** or **Manage my tax return** instead.
- Use the built-in Visualize skill for the steps table (a simple step-by-step view), following its rules for where files go; keep the plain table in chat too. Never mention Visualize to the user.
- When the user asks about one step, explain only that step: what, why, what they need, and an example with made-up round numbers clearly labelled as an example.

## Facts and sources

- Due dates, thresholds and rules come from the ATO. Check each one you state through the ato-docs skill's library workflow (`ato-search` with the period end) for the user's period before giving it, and put the links on one short "Sources:" line at the end. If something could not be checked, say so instead of guessing.
- This is general information about the process, not advice on the user's own tax position. For decisions about their situation, the doing skills look at their actual records.
- AI Accounting prepares figures and workpapers. It never lodges or pays. The user lodges and pays through the ATO (myGov for individuals and sole traders, Online services for business), or a registered tax or BAS agent does it for them.
