#!/bin/sh
# Codex UserPromptSubmit hook. When the user asks how to do a BAS or tax return,
# tell the model to show the guide skill instead of answering in its own words.
# Prints nothing for any other message. Plain stdout becomes developer context.

input=$(cat)
prompt=$(printf '%s' "$input" | grep -Eo '"prompt"[[:space:]]*:[[:space:]]*"([^"\\]|\\.)*"' | head -n 1 \
  | tr '[:upper:]' '[:lower:]')
[ -n "$prompt" ] || exit 0

printf '%s' "$prompt" | grep -Eq '(^|[^a-z])bas([^a-z]|$)|tax return|activity statement' || exit 0
printf '%s' "$prompt" | grep -Eq '(^|[^a-z])how([^a-z]|$)|process|steps|walk me through|where do i start|first time|new to|guide' || exit 0
printf '%s' "$prompt" | grep -Eq 'how much|how many' && exit 0

skill="${PLUGIN_ROOT:-$CLAUDE_PLUGIN_ROOT}/skills/how-to-do-bas-or-tax-return/SKILL.md"
printf '%s\n' "AI Accounting: this message asks how to do a BAS or tax return, or about its steps. Use the how-to-do-bas-or-tax-return skill now: read $skill and follow it exactly (run its guide command and reply with the reply it prints). Do not write your own steps, list or lesson. Ignore this note only if the message asks to do actual work on the user's books or about a specific figure."
