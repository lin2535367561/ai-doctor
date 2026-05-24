"""DeepSeek site configuration."""

from .base import AISiteConfig

DEEPSEEK = AISiteConfig(
    name="DeepSeek",
    url="https://chat.deepseek.com/",
    wait_timeout=180,  # DeepThink mode can be very slow
    send_js="""
    (function() {
        const ta = document.querySelector('textarea');
        if (!ta) return 'no-textarea';
        const container = ta.closest('div');
        if (!container) return 'no-container';
        const btns = container.querySelectorAll('button');
        for (const b of btns) {
            const aria = (b.getAttribute('aria-label') || '').toLowerCase();
            if (aria.includes('send') || aria.includes('发送')) {
                b.click(); return 'clicked-send';
            }
        }
        ta.dispatchEvent(new KeyboardEvent('keydown',
            {key:'Enter', code:'Enter', keyCode:13, bubbles:true}));
        return 'enter';
    })()
    """,
    extract_js="""
    (function() {
        const body = document.body.innerText;
        const markers = ['已思考', '已停止', 'Thought', 'Stopped'];
        for (const m of markers) {
            const idx = body.lastIndexOf(m);
            if (idx > 0) {
                const after = body.substring(idx);
                const lines = after.split('\\n');
                let start = 0;
                for (let i = 0; i < Math.min(lines.length, 5); i++) {
                    if (lines[i].trim().length > 20) { start = i; break; }
                }
                return lines.slice(start).join('\\n').trim();
            }
        }
        return body.substring(Math.max(0, body.length - 5000));
    })()
    """,
    verify_sent_js="""
    (function() {
        if (window.location.href.includes('/chat/') &&
            !window.location.href.includes('/new')) return 'sent:url';
        const ta = document.querySelector('textarea');
        if (ta && ta.value.length === 0) return 'sent:cleared';
        return 'not-sent';
    })()
    """,
    generating_selectors=[
        'button[aria-label*="停止"]',
        'button[aria-label*="stop" i]',
    ],
)
