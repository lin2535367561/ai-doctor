"""Claude site configuration."""

from .base import AISiteConfig

CLAUDE = AISiteConfig(
    name="Claude",
    url="https://claude.ai/new",
    wait_timeout=180,
    send_js="""
    (function() {
        const btn = document.querySelector('button[aria-label="Send message"]');
        if (btn) { btn.click(); return 'clicked:Send message'; }
        return 'no-send';
    })()
    """,
    extract_js="""
    (function() {
        // First try prose container (most reliable)
        const proses = document.querySelectorAll(
            '[data-testid="conversation-turn-assistant"] .prose, div[class*="prose"]'
        );
        if (proses.length > 0) {
            const last = proses[proses.length - 1];
            if (last.textContent.length > 50) return last.textContent;
        }
        // Fallback: scroll internal container and extract
        const container = document.querySelector('.overflow-y-auto');
        if (container) {
            container.scrollTop = container.scrollHeight;
            return container.innerText;
        }
        return document.body.innerText;
    })()
    """,
    verify_sent_js="""
    (function() {
        if (window.location.href.includes('/chat/')) return 'sent:url';
        const ce = document.querySelector('[contenteditable="true"]');
        if (ce && ce.textContent.length === 0) return 'sent:cleared';
        return 'not-sent';
    })()
    """,
    generating_selectors=[
        'button[aria-label="Stop generating"]',
        'button[aria-label*="停止"]',
    ],
    post_input_delay=0.5,
)
