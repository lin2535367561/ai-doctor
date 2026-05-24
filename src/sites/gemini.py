"""Gemini site configuration."""

from .base import AISiteConfig

GEMINI = AISiteConfig(
    name="Gemini",
    url="https://gemini.google.com/app",
    wait_timeout=180,
    send_js="""
    (function() {
        const selectors = [
            'button[aria-label="Send message"]',
            'button[aria-label="发送消息"]',
            'button[aria-label="Send"]',
            'button[aria-label="发送"]',
            'button.send-button',
        ];
        for (const sel of selectors) {
            const btn = document.querySelector(sel);
            if (btn && !btn.disabled) { btn.click(); return 'clicked:' + sel; }
        }
        return 'no-send';
    })()
    """,
    extract_js="""
    (function() {
        const msgs = document.querySelectorAll(
            '.model-response-text, .response-container'
        );
        let last = '';
        for (const m of msgs) {
            if (m.textContent.length > last.length) last = m.textContent;
        }
        if (last) return last;
        const ps = document.querySelectorAll('p');
        let text = '';
        for (const p of ps) text += p.textContent + '\\n';
        return text || 'no content';
    })()
    """,
    verify_sent_js="""
    (function() {
        const ce = document.querySelector('[contenteditable="true"]');
        if (ce && ce.textContent.length === 0) return 'sent:cleared';
        const ta = document.querySelector('textarea');
        if (ta && ta.value.length === 0) return 'sent:cleared';
        return 'not-sent';
    })()
    """,
    generating_selectors=[
        'button[aria-label*="停止"]',
        'button[aria-label*="Stop" i]',
    ],
)
