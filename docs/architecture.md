# Architecture Deep Dive

## Browser Control via CDP

AI Doctor communicates with Chrome through the Chrome DevTools Protocol (CDP), which is Chrome's built-in debugging interface. When Chrome is started with `--remote-debugging-port=9222`, it exposes:

- **HTTP API** on `localhost:9222` — list tabs, get version info
- **WebSocket endpoints** — one per tab, for real-time DOM interaction

### Connection Flow

```
AI Doctor                    Chrome (port 9222)
    │                              │
    │── GET /json/version ────────▶│
    │◀── {webSocketDebuggerUrl} ──│
    │                              │
    │── WS connect (browser) ─────▶│
    │                              │
    │── Target.createTarget ──────▶│  (opens new tab)
    │◀── {targetId} ──────────────│
    │                              │
    │── WS connect (tab) ─────────▶│  (connects to specific tab)
    │                              │
    │── Runtime.evaluate ─────────▶│  (executes JavaScript)
    │◀── {result: ...} ───────────│
    │                              │
    │── Target.closeTarget ───────▶│  (closes tab)
```

### Why Two WebSocket Connections?

- **Browser-level WS**: Used for tab management (create/close targets)
- **Tab-level WS**: Used for page interaction (JS execution, screenshots)

Chrome requires separate WebSocket connections for browser-level and page-level commands.

## Response Detection Algorithm

The hardest part of browser-based AI consultation is knowing when the AI has finished generating its response. AI Doctor uses **dual detection**:

### Method 1: Stop Button Monitoring
Most AI chat interfaces show a "Stop generating" button while producing text. When it disappears, generation is complete.

```javascript
// Check if stop button exists
const btn = document.querySelector('button[aria-label="Stop generating"]');
return btn ? 'generating' : 'done';
```

### Method 2: Content Stability
Monitor the response text length across multiple polling intervals. If the length stays constant for N consecutive checks, the response is likely complete.

```
Interval 1: 1234 chars → new content
Interval 2: 1567 chars → new content
Interval 3: 1890 chars → new content (stable_count=1)
Interval 4: 1890 chars → stable     (stable_count=2)
→ Response complete!
```

### Combined Logic

```
if stop_button_gone AND stable_count >= 2:
    → DONE (fast path)
elif stop_button_visible AND stable_count >= 4:
    → DONE (conservative — might be a streaming pause)
else:
    → KEEP WAITING
```

The stop button is the primary signal. Content stability is a safety net to prevent premature extraction during streaming pauses.

## Input Handling

Different AI sites use different input mechanisms:

| Site | Input Type | Why Special |
|------|-----------|-------------|
| DeepSeek | `textarea` | React state management — need `nativeSetter` + input event |
| Claude | `contenteditable` div | `document.execCommand('insertText')` works |
| Grok | `contenteditable` div | Same as Claude |
| ChatGPT | `textarea` | Standard textarea |
| Gemini | varies | Multiple selector fallback |

### The React Problem

React-controlled inputs don't respond to standard DOM manipulation. Setting `textarea.value` directly doesn't trigger React's state update. The solution:

```javascript
// Use the native setter to bypass React's synthetic event system
const nativeSetter = Object.getOwnPropertyDescriptor(
    HTMLTextAreaElement.prototype, 'value'
)?.set;
nativeSetter.call(ta, text);
ta.dispatchEvent(new Event('input', { bubbles: true }));
```

## Error Recovery

### Chrome Process Management

Chrome processes in WSL can be tricky — WSL `kill` may not reach Windows GUI processes. The recommended approach:

```bash
# PowerShell (reliable for Windows Chrome)
powershell.exe -Command "Stop-Process -Name chrome -Force"
```

### Tab Cleanup

Every `doctor.ask()` call opens a tab and closes it in a `finally` block, even if the query fails. This prevents tab accumulation during long agent sessions.

### Timeout Handling

If an AI takes too long (configurable per site, default 120-180s):
1. Take a debug screenshot
2. Extract whatever partial content is available
3. Return it with a note that it may be incomplete
