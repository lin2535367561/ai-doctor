"""ChatGPT site configuration."""

from .base import AISiteConfig

CHATGPT = AISiteConfig(
    name="ChatGPT",
    url="https://chatgpt.com/",
    wait_timeout=120,
    send_js="""
    (function() {
        const btn = document.querySelector('button[data-testid="send-button"]');
        if (btn) { btn.click(); return 'clicked-send'; }
        const ta = document.querySelector('textarea');
        if (ta) {
            ta.dispatchEvent(new KeyboardEvent('keydown',
                {key:'Enter', code:'Enter', keyCode:13, bubbles:true}));
            return 'enter';
        }
        return 'no-send';
    })()
    """,
    extract_js="""
    (function() {
        const msgs = document.querySelectorAll(
            '[data-message-author-role="assistant"]'
        );
        let last = '';
        for (const m of msgs) {
            if (m.textContent.length > last.length) last = m.textContent;
        }
        return last || 'no content';
    })()
    """,
    verify_sent_js="""
    (function() {
        if (window.location.href.includes('/c/')) return 'sent:url';
        const ta = document.querySelector('textarea');
        if (ta && ta.value.length === 0) return 'sent:cleared';
        return 'not-sent';
    })()
    """,
    generating_selectors=[
        'button[data-testid="stop-button"]',
        'button[aria-label="Stop generating"]',
    ],
)
