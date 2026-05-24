"""Grok site configuration."""

from .base import AISiteConfig

GROK = AISiteConfig(
    name="Grok",
    url="https://grok.com/",
    wait_timeout=120,
    send_js="""
    (function() {
        // Dismiss popups first
        document.querySelectorAll('button').forEach(b => {
            const text = (b.textContent || '').toLowerCase();
            const aria = (b.getAttribute('aria-label') || '').toLowerCase();
            if (text.includes('dismiss') || text.includes('close') ||
                text.includes('忽略') || text.includes('关闭')) b.click();
        });
        // Find send button
        const btns = document.querySelectorAll('button');
        for (const b of btns) {
            const aria = (b.getAttribute('aria-label') || '').toLowerCase();
            if (aria.includes('submit') || aria.includes('send') ||
                aria.includes('提交') || aria.includes('发送')) {
                b.click(); return 'clicked-submit';
            }
        }
        return 'no-send';
    })()
    """,
    extract_js="""
    (function() {
        const text = document.body.innerText;
        return text.substring(Math.max(0, text.length - 3000));
    })()
    """,
    verify_sent_js="""
    (function() {
        if (window.location.href.includes('/chat/') &&
            !window.location.href.includes('/new')) return 'sent:url';
        const ce = document.querySelector('[contenteditable="true"]');
        if (ce && ce.textContent.length === 0) return 'sent:cleared';
        return 'not-sent';
    })()
    """,
    generating_selectors=[
        'button[aria-label*="stop" i]',
        'button[aria-label*="停止"]',
    ],
)
