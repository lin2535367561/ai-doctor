# 🏥 AI Doctor

**When your AI agent gets stuck, it opens a browser and asks another AI for help.**

AI Doctor is a browser automation framework that enables **multi-agent collaboration** through real web interfaces. Instead of relying on API access (which many AI services don't provide), it controls a visible Chrome browser via the Chrome DevTools Protocol (CDP), types questions into chat interfaces, and extracts responses — just like a human would.

This powers **autonomous decision chains** where an AI agent can:
1. Attempt a problem independently
2. Detect when it's stuck
3. Autonomously open a browser to consult another AI
4. Incorporate the advice into its reasoning
5. Continue solving with fresh perspective

---

## The Problem

AI agents are powerful but fallible. When they get stuck:

- **No built-in escape hatch** — they keep retrying the same approach
- **No easy cross-model consultation** — most AI services don't have public APIs, or the APIs are gated behind paid plans
- **No way to get a second opinion** — each model has different training data and reasoning patterns
- **Human intervention required** — the user must manually open a browser, copy the question, paste it, wait, and relay the answer back

AI Doctor eliminates the human bottleneck. The agent handles the entire consultation autonomously.

---

## How It Works

```
┌─────────────────────────────────────────────────────┐
│                  AUTONOMOUS DECISION CHAIN           │
│                                                     │
│  ┌──────────┐     ┌──────────┐     ┌──────────┐   │
│  │ Agent    │     │ Doctor   │     │ Target   │   │
│  │ (stuck)  │────▶│ Engine   │────▶│ AI Chat  │   │
│  └──────────┘     └────┬─────┘     └────┬─────┘   │
│       ▲                │                │          │
│       │                ▼                ▼          │
│       │         ┌──────────┐     ┌──────────┐     │
│       └─────────│ Response │◀────│ Extract  │     │
│                 │ Analysis │     │ & Clean  │     │
│                 └──────────┘     └──────────┘     │
└─────────────────────────────────────────────────────┘
```

### Step by Step

1. **Trigger** — The agent detects it's stuck (e.g., repeated debug failures, uncertain about an approach)
2. **Browser Launch** — Doctor connects to Chrome via CDP (remote debugging port 9222)
3. **Tab Creation** — Opens the target AI's chat interface in a new tab
4. **Question Input** — Types the question using site-specific selectors (handles both `contenteditable` divs and `textarea` elements, including React-compatible input methods)
5. **Send Verification** — Confirms the message was sent (URL change, input cleared, etc.)
6. **Response Detection** — Dual detection: monitors the "stop generating" button AND content stability (same length for N consecutive checks)
7. **Extraction** — Pulls the response using site-specific DOM selectors, with fallback chains
8. **Cleanup** — Closes the tab, returns the response to the calling agent

### Supported AI Services

| Service | Input Method | Response Detection | Notes |
|---------|-------------|-------------------|-------|
| **DeepSeek** | textarea + Enter key | Content markers (`已思考`, `已停止`) | Supports DeepThink mode |
| **Claude** | contenteditable + Send button | `.prose` container | Handles "Show more" collapse |
| **Grok** | contenteditable + submit button | `body.innerText` tail | Auto-dismisses X/SuperGrok popups |
| **ChatGPT** | textarea + send button | `[data-message-author-role]` | Works with conversation threads |
| **Gemini** | Multi-selector cascade | `.model-response-text` | Priority-based selector fallback |

---

## Quick Start

### Prerequisites

- Python 3.10+
- `websockets` library (`pip install websockets`)
- Google Chrome with remote debugging enabled

### 1. Start Chrome with Remote Debugging

```bash
# Linux / macOS
google-chrome --remote-debugging-port=9222

# Windows
chrome.exe --remote-debugging-port=9222 --user-data-dir=C:\your\profile

# Or specify a persistent profile directory to keep login sessions
chrome.exe --remote-debugging-port=9222 \
    --user-data-dir=/path/to/your/chrome-profile \
    --lang=zh-CN
```

> **Important:** You must be logged into the AI services you want to consult. The browser profile persists login state across sessions.

### 2. Verify CDP Connection

```bash
curl http://localhost:9222/json/version
# Should return Chrome version info with webSocketDebuggerUrl
```

### 3. Run AI Doctor

```python
import asyncio
from src.doctor import Doctor
from src.sites import ALL_SITES

async def main():
    doctor = Doctor()

    # Ask a single AI
    answer = await doctor.ask(
        ALL_SITES["DeepSeek"],
        "How does quantum entanglement work?"
    )
    print(answer)

    # Ask all AIs sequentially
    results = await doctor.ask_multiple(
        list(ALL_SITES.values()),
        "What are the trade-offs between SQL and NoSQL databases?"
    )
    for name, response in results.items():
        print(f"{name}: {len(response)} chars")

    # Ask all AIs in parallel (faster!)
    results = await doctor.ask_parallel(
        [ALL_SITES["DeepSeek"], ALL_SITES["Claude"]],
        "Explain the CAP theorem"
    )

asyncio.run(main())
```

### 4. Use in Your Agent

```python
from src.doctor import Doctor
from src.sites import ALL_SITES

class MyAgent:
    def __init__(self):
        self.doctor = Doctor()
        self.stuck_count = 0

    async def solve(self, problem):
        # Try solving independently
        solution = await self._try_solve(problem)
        if solution:
            return solution

        # Autonomous consultation when stuck
        self.stuck_count += 1
        if self.stuck_count >= 3:
            advice = await self.doctor.ask(
                ALL_SITES["DeepSeek"],
                f"I'm stuck on: {problem}. Can you suggest an approach?"
            )
            if advice:
                return await self._try_solve_with_advice(problem, advice)

        return "Unable to solve"
```

---

## Project Structure

```
ai-doctor/
├── README.md              # This file
├── LICENSE                 # MIT License
├── config/
│   └── sites.yaml         # Site configuration (URLs, timeouts)
├── src/
│   ├── __init__.py
│   ├── doctor.py          # Core orchestration engine
│   ├── browser.py         # CDP browser control layer
│   ├── utils.py           # Helper functions (JS escaping, text cleaning)
│   └── sites/
│       ├── __init__.py    # Site registry
│       ├── base.py        # AISiteConfig dataclass
│       ├── deepseek.py    # DeepSeek selectors & config
│       ├── claude.py      # Claude selectors & config
│       ├── grok.py        # Grok selectors & config
│       ├── chatgpt.py     # ChatGPT selectors & config
│       └── gemini.py      # Gemini selectors & config
├── examples/
│   ├── basic_usage.py     # Simple single/multi-query example
│   └── agent_consultation.py  # Agent self-dispatch pattern
└── docs/
    └── architecture.md    # Detailed architecture docs
```

---

## Architecture

### Layer Design

```
┌─────────────────────────────────────────────────┐
│  Application Layer                               │
│  ┌─────────────┐  ┌─────────────┐              │
│  │   Doctor     │  │  Your Agent │              │
│  │  (Orchestrator) │  │             │              │
│  └──────┬──────┘  └─────────────┘              │
├─────────┼───────────────────────────────────────┤
│  Site Layer (per-AI configuration)              │
│  ┌──────┴──────────────────────────────────────┐│
│  │ DeepSeek │ Claude │ Grok │ ChatGPT │ Gemini ││
│  │  send_js │extract_js│verify_js│selectors│    ││
│  └─────────────────────────────────────────────┘│
├─────────────────────────────────────────────────┤
│  Browser Layer (CDP)                            │
│  ┌─────────────────────────────────────────────┐│
│  │  BrowserManager │  CDPSession │  Tab Mgmt   ││
│  └─────────────────────────────────────────────┘│
└─────────────────────────────────────────────────┘
```

### Key Design Decisions

**Why CDP (not Playwright/Puppeteer)?**
- Zero dependencies beyond `websockets` — no Node.js required
- Connects to the user's existing Chrome instance (preserves login state)
- Works with headed mode (user can see and interact with the browser)
- Lower CPU/memory overhead than launching a separate browser process

**Why browser automation (not API calls)?**
- Most AI services don't have free public APIs
- Browser-based access includes features not available via API (e.g., DeepThink mode, extended context)
- Login state is managed naturally through Chrome profiles
- No API key management or rate limit tracking needed

**Why site-specific selectors?**
- Each AI service has a unique DOM structure
- Generic selectors break when sites update their UI
- Per-site configs make maintenance and updates surgical
- Fallback chains handle partial breakage gracefully

---

## Extending with New AI Sites

Add a new site by creating a config file in `src/sites/`:

```python
# src/sites/newsite.py
from .base import AISiteConfig

NEW_SITE = AISiteConfig(
    name="NewAI",
    url="https://newai.com/chat",
    wait_timeout=120,
    send_js="""
    (function() {
        const btn = document.querySelector('button.send');
        if (btn) { btn.click(); return 'clicked'; }
        return 'no-send';
    })()
    """,
    extract_js="""
    (function() {
        const msgs = document.querySelectorAll('.assistant-message');
        return msgs[msgs.length - 1]?.textContent || 'no content';
    })()
    """,
    verify_sent_js="return window.location.href.includes('/chat/') ? 'sent:url' : 'not-sent'",
    generating_selectors=['button[aria-label="Stop"]'],
)
```

Then register it in `src/sites/__init__.py`:

```python
from .newsite import NEW_SITE
ALL_SITES["NewAI"] = NEW_SITE
```

---

## Troubleshooting

### Chrome won't connect
```bash
# Verify Chrome is running with debugging enabled
curl http://localhost:9222/json/version

# If not, restart Chrome with --remote-debugging-port=9222
```

### "No input field found"
The site's DOM structure may have changed. Open DevTools, inspect the chat input, and update the selectors in the site config.

### Response extraction returns empty
- Check if you're logged into the AI service
- The site may have updated its DOM — update the `extract_js` selector
- Take a screenshot: `doctor.ask()` saves debug screenshots to `/tmp/`

### DeepSeek "server busy"
DeepSeek frequently rate-limits. The recommended approach: try again after 15-30 seconds, or consult a different AI service.

---

## License

MIT License — see [LICENSE](LICENSE) for details.
