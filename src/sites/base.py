"""Base configuration for AI chat sites.

Each AI site (DeepSeek, Claude, etc.) has different DOM structures for
input fields, send buttons, and response containers. This module defines
the configuration interface that each site must implement.
"""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class AISiteConfig:
    """Configuration for a single AI chat website.

    Attributes:
        name: Display name of the AI service
        url: URL to open a new chat session
        wait_timeout: Max seconds to wait for a response
        send_js: JavaScript to click the send button
        extract_js: JavaScript to extract the AI's response text
        verify_sent_js: JavaScript to verify message was sent successfully
        generating_selectors: CSS selectors for the "stop generating" button
        input_selectors: CSS selectors for input fields (contenteditable, textarea)
        post_input_delay: Seconds to wait after input before sending
        post_send_delay: Seconds to wait after sending before checking response
    """

    name: str
    url: str
    wait_timeout: int = 120
    send_js: str = "return 'no-send'"
    extract_js: str = "return document.body.innerText"
    verify_sent_js: str = "return 'no-verify'"
    generating_selectors: list[str] = field(default_factory=list)
    input_selectors: list[str] = field(default_factory=list)
    post_input_delay: float = 1.0
    post_send_delay: float = 3.0

    @property
    def stop_button_selector(self) -> str:
        """CSS selector combining all generating indicators."""
        return ", ".join(self.generating_selectors) if self.generating_selectors else "none"
