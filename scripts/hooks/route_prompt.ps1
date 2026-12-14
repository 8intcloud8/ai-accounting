# Codex UserPromptSubmit hook (Windows). When the user asks how to do a BAS or
# tax return, tell the model to show the guide skill instead of answering in its
# own words. Prints nothing for any other message. Plain stdout becomes developer context.

$raw = [Console]::In.ReadToEnd()
try { $prompt = ($raw | ConvertFrom-Json).prompt } catch { exit 0 }
if (-not $prompt) { exit 0 }
$t = $prompt.ToLowerInvariant()

if ($t -notmatch '(^|[^a-z])bas([^a-z]|$)|tax return|activity statement') { exit 0 }
if ($t -notmatch '(^|[^a-z])how([^a-z]|$)|process|steps|walk me through|where do i start|first time|new to|guide') { exit 0 }
if ($t -match 'how much|how many') { exit 0 }

$root = if ($env:PLUGIN_ROOT) { $env:PLUGIN_ROOT } else { $env:CLAUDE_PLUGIN_ROOT }
$skill = Join-Path $root 'skills\how-to-do-bas-or-tax-return\SKILL.md'
Write-Output "AI Accounting: this message asks how to do a BAS or tax return, or about its steps. Use the how-to-do-bas-or-tax-return skill now: read $skill and follow it exactly (run its guide command and reply with the reply it prints). Do not write your own steps, list or lesson. Ignore this note only if the message asks to do actual work on the user's books or about a specific figure."
