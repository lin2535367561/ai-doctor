"""AI Doctor - Core orchestration engine.

The Doctor enables AI agents to autonomously consult other AI services
when facing difficult problems. It opens a browser, navigates to a
target AI chat site, submits a question, waits for the response, and
extracts the answer — forming a key piece of multi-agent collaboration
and autonomous decision chains.

Usage:
    from src.doctor import Doctor
    from src.sites import ALL_SITES

    doctor = Doctor()
    answer = await doctor.ask(ALL_SITES["DeepSeek"], "How does quantum entanglement work?")
    await doctor.shutdown()
"""

import asyncio
from typing import Optional

from .browser import BrowserManager, CDPSession
from .sites.base import AISiteConfig
from .utils import safe_js_string, clean_response


class Doctor:
    """Orchestrates multi-AI consultation sessions.

    Manages the full lifecycle of asking an AI question through browser
    automation: connect to Chrome, open a tab, type the question, send it,
    wait for the response, extract the answer, and clean up.

    Attributes:
        browser: BrowserManager instance for Chrome CDP control
        screenshot_dir: Directory to save debug screenshots
    """

    def __init__(self, cdp_host: str = "localhost", cdp_port: int = 9222,
                 screenshot_dir: str = "/tmp"):
        self.browser = BrowserManager(cdp_host, cdp_port)
        self.screenshot_dir = screenshot_dir

    async def ask(self, site: AISiteConfig, question: str,
                  verbose: bool = True) -> str:
        """Ask a single AI a question and return its response.

        This is the main entry point for single-query consultations.

        Args:
            site: The AI site configuration to use
            question: The question to ask
            verbose: Print progress messages

        Returns:
            The AI's response as a string, or empty string on failure
        """
        if verbose:
            print(f"\n{'=' * 50}")
            print(f"🤖 Consulting {site.name}...")
            print(f"{'=' * 50}")

        target_id = None
        browser_session = None
        tab_session = None

        try:
            # 1. Open tab
            target_id = await self.browser.create_tab(site.url)
            if verbose:
                print(f"  ✅ Tab opened")

            # 2. Wait for page load
            if verbose:
                print(f"  ⏳ Waiting for page to load...")
            await asyncio.sleep(6)

            # 3. Connect to tab
            tab_session = await self.browser.connect_tab(target_id)

            # 4. Wait for page stability
            if verbose:
                print(f"  ⏳ Waiting for page to stabilize...")
            await self.browser.wait_page_stable(tab_session)

            # 5. Take debug screenshot
            await tab_session.screenshot(
                f"{self.screenshot_dir}/doctor_{site.name}_loaded.jpg"
            )

            # 6. Dismiss popups
            await self._dismiss_popups(tab_session)
            await asyncio.sleep(1)

            # 7. Input the question
            input_result = await self._input_question(
                tab_session, question, site
            )
            if verbose:
                print(f"  📝 Input: {input_result}")

            if "no-input" in str(input_result):
                if verbose:
                    print(f"  ❌ No input field found")
                await tab_session.screenshot(
                    f"{self.screenshot_dir}/doctor_{site.name}_no_input.jpg"
                )
                return ""

            # 8. Verify input
            await asyncio.sleep(0.5)
            verify_result = await self._verify_input(tab_session)
            if verbose:
                print(f"  🔍 Input verified: {verify_result}")

            await asyncio.sleep(site.post_input_delay)

            # 9. Send
            send_result = await tab_session.eval_js(site.send_js)
            if verbose:
                print(f"  📤 Send: {send_result}")

            if "no-send" in str(send_result):
                if verbose:
                    print(f"  ❌ No send button found")
                await tab_session.screenshot(
                    f"{self.screenshot_dir}/doctor_{site.name}_no_send.jpg"
                )
                return ""

            # 10. Verify send
            await asyncio.sleep(site.post_send_delay)
            verify_sent = await tab_session.eval_js(site.verify_sent_js)
            if verbose:
                print(f"  🔍 Send verified: {verify_sent}")

            # 11. Take post-send screenshot
            await tab_session.screenshot(
                f"{self.screenshot_dir}/doctor_{site.name}_sent.jpg"
            )

            # 12. Wait for response
            answer = await self._wait_for_response(
                tab_session, site, verbose
            )

            # 13. Clean up response
            answer = clean_response(answer, site.name)

            if verbose:
                print(f"  📄 Response: {len(answer)} chars")

            return answer

        except Exception as e:
            if verbose:
                print(f"  ❌ Error: {e}")
            return ""

        finally:
            # Always close the tab
            if target_id:
                await self.browser.close_tab(target_id)

    async def ask_multiple(self, sites: list[AISiteConfig], question: str,
                           verbose: bool = True) -> dict[str, str]:
        """Ask multiple AIs the same question sequentially.

        Args:
            sites: List of AI site configurations
            question: The question to ask each AI
            verbose: Print progress messages

        Returns:
            Dict mapping site name to response string
        """
        results = {}
        for site in sites:
            answer = await self.ask(site, question, verbose)
            results[site.name] = answer
            await asyncio.sleep(2)  # Brief pause between queries
        return results

    async def ask_parallel(self, sites: list[AISiteConfig], question: str,
                           verbose: bool = True) -> dict[str, str]:
        """Ask multiple AIs the same question in parallel.

        Opens multiple tabs simultaneously for faster total response time.
        Total time ≈ max(individual times) instead of sum.

        Args:
            sites: List of AI site configurations
            question: The question to ask each AI
            verbose: Print progress messages

        Returns:
            Dict mapping site name to response string
        """
        tasks = [
            self.ask(site, question, verbose) for site in sites
        ]
        answers = await asyncio.gather(*tasks, return_exceptions=True)

        results = {}
        for site, answer in zip(sites, answers):
            if isinstance(answer, Exception):
                results[site.name] = ""
            else:
                results[site.name] = answer
        return results

    async def _dismiss_popups(self, session: CDPSession) -> None:
        """Close cookie banners, welcome modals, and other popups."""
        await session.eval_js("""
            (function() {
                document.querySelectorAll('button').forEach(b => {
                    const text = (b.textContent || '').toLowerCase();
                    const aria = (b.getAttribute('aria-label') || '').toLowerCase();
                    if (text.includes('accept') || text.includes('dismiss') ||
                        text.includes('close') || text.includes('忽略') ||
                        text.includes('关闭') || text.includes('拒绝') ||
                        aria.includes('close') || aria.includes('dismiss')) {
                        b.click();
                    }
                });
                return 'done';
            })()
        """)

    async def _input_question(self, session: CDPSession, question: str,
                              site: AISiteConfig) -> str:
        """Type a question into the chat input field.

        Handles both contenteditable divs (Claude, Grok) and textareas
        (DeepSeek, ChatGPT). Uses safe_js_string to prevent injection.
        """
        safe_text = safe_js_string(question)
        js = f"""
        (function() {{
            const text = {safe_text};
            // Try contenteditable first (Claude, Grok)
            const ce = document.querySelector('[contenteditable="true"]');
            if (ce) {{
                ce.focus(); ce.click();
                document.execCommand('insertText', false, text);
                return 'typed-ce';
            }}
            // Try textarea (DeepSeek, ChatGPT)
            const ta = document.querySelector('textarea');
            if (ta) {{
                ta.focus(); ta.click();
                // React-compatible input method
                const nativeSetter = Object.getOwnPropertyDescriptor(
                    window.HTMLTextAreaElement.prototype, 'value'
                )?.set;
                if (nativeSetter) {{
                    nativeSetter.call(ta, text);
                }} else {{
                    document.execCommand('insertText', false, text);
                }}
                ta.dispatchEvent(new Event('input', {{bubbles: true}}));
                return 'typed-ta';
            }}
            return 'no-input';
        }})()
        """
        return await session.eval_js(js)

    async def _verify_input(self, session: CDPSession) -> str:
        """Verify that the input field contains text."""
        return await session.eval_js("""
            (function() {
                const ce = document.querySelector('[contenteditable="true"]');
                if (ce && ce.textContent.length > 0)
                    return 'verified:' + ce.textContent.length;
                const ta = document.querySelector('textarea');
                if (ta && ta.value.length > 0)
                    return 'verified:' + ta.value.length;
                return 'not-verified';
            })()
        """)

    async def _wait_for_response(self, session: CDPSession,
                                 site: AISiteConfig,
                                 verbose: bool = True) -> str:
        """Wait for AI to finish generating and extract the response.

        Uses dual detection: content stability + stop button visibility.
        The stop button disappearing is the most reliable signal that
        generation is complete. Content stability (same length for N
        consecutive checks) prevents premature extraction during
        streaming pauses.
        """
        timeout = site.wait_timeout
        interval = 2
        stable_threshold = 4
        min_wait = 8

        if verbose:
            print(f"  ⏳ Waiting for response (max {timeout}s)...")

        await asyncio.sleep(min_wait)

        prev_len = 0
        stable_count = 0
        elapsed = min_wait

        while elapsed < timeout:
            await asyncio.sleep(interval)
            elapsed += interval

            # Check if still generating (stop button)
            still_gen = await self._is_generating(session, site)
            msg_len = len(await session.eval_js(site.extract_js))

            if msg_len > 0 and msg_len == prev_len:
                stable_count += 1
                # If stop button gone + content stable = done quickly
                # If stop button present + content stable = might be pausing
                required = 2 if not still_gen else stable_threshold
                if stable_count >= required:
                    if verbose:
                        print(f"  ✅ Done ({elapsed}s, {msg_len} chars)")
                    answer = await session.eval_js(site.extract_js)
                    return answer
            else:
                stable_count = 0

            prev_len = msg_len
            if verbose and elapsed % 30 == 0:
                print(f"  ⏳ Still waiting... {elapsed}s/{timeout}s, {msg_len} chars")

        if verbose:
            print(f"  ⚠️ Timeout ({timeout}s), extracting partial response")

        # Take timeout screenshot for debugging
        await session.screenshot(
            f"{self.screenshot_dir}/doctor_{site.name}_timeout.jpg"
        )

        return await session.eval_js(site.extract_js)

    async def _is_generating(self, session: CDPSession,
                             site: AISiteConfig) -> bool:
        """Check if the AI is still generating (stop button visible)."""
        if not site.generating_selectors:
            return False
        selector = site.stop_button_selector
        result = await session.eval_js(f"""
            (function() {{
                const el = document.querySelector('{selector}');
                return el ? 'generating' : 'done';
            }})()
        """)
        return result == "generating"

    async def shutdown(self) -> None:
        """Clean up all browser resources."""
        # This is a no-op for the browser manager itself;
        # individual tabs are closed in the `finally` blocks.
        pass
