"""CDP (Chrome DevTools Protocol) browser control layer.

Provides low-level browser automation via WebSocket connections to Chrome's
remote debugging interface. This module handles:
- Chrome lifecycle (start/stop/connect)
- Tab management (create/close)
- JavaScript execution with timeout protection
- Screenshot capture
- Page state detection (loading/stable)
"""

import asyncio
import base64
import json
import urllib.request
from typing import Optional


class BrowserError(Exception):
    """Base exception for browser operations."""
    pass


class BrowserNotRunningError(BrowserError):
    """Chrome is not running or CDP is not accessible."""
    pass


class CDPSession:
    """Manages a WebSocket connection to a Chrome DevTools Protocol endpoint."""

    def __init__(self, ws, msg_id: int = 1):
        self.ws = ws
        self._msg_id = msg_id

    @property
    def next_id(self) -> int:
        v = self._msg_id
        self._msg_id += 1
        return v

    async def send(self, method: str, params: Optional[dict] = None,
                   timeout: float = 30) -> dict:
        """Send a CDP command and wait for its response.

        Args:
            method: CDP method name (e.g. "Runtime.evaluate")
            params: Optional parameters dict
            timeout: Max seconds to wait for response

        Returns:
            The CDP response dict

        Raises:
            asyncio.TimeoutError: If command doesn't respond in time
            RuntimeError: If CDP returns an error
        """
        msg_id = self.next_id
        cmd = {"id": msg_id, "method": method}
        if params:
            cmd["params"] = params

        await self.ws.send(json.dumps(cmd))

        deadline = asyncio.get_event_loop().time() + timeout
        while True:
            remaining = deadline - asyncio.get_event_loop().time()
            if remaining <= 0:
                raise asyncio.TimeoutError(
                    f"CDP command {method} timed out after {timeout}s"
                )
            try:
                raw = await asyncio.wait_for(
                    self.ws.recv(), timeout=min(remaining, 5.0)
                )
                resp = json.loads(raw)
                if resp.get("id") == msg_id:
                    if "error" in resp:
                        raise RuntimeError(
                            f"CDP error: {resp['error']}"
                        )
                    return resp
            except asyncio.TimeoutError:
                continue

    async def eval_js(self, expression: str) -> str:
        """Execute JavaScript and return the result value.

        Args:
            expression: JavaScript expression to evaluate

        Returns:
            The evaluated value as a string
        """
        resp = await self.send(
            "Runtime.evaluate",
            {"expression": expression, "returnByValue": True},
        )
        return resp.get("result", {}).get("result", {}).get("value", "")

    async def screenshot(self, path: str, quality: int = 70) -> bool:
        """Capture a JPEG screenshot.

        Args:
            path: File path to save the screenshot
            quality: JPEG quality (1-100)

        Returns:
            True if screenshot was saved successfully
        """
        resp = await self.send(
            "Page.captureScreenshot",
            {"format": "jpeg", "quality": quality},
        )
        if "result" in resp and "data" in resp["result"]:
            with open(path, "wb") as f:
                f.write(base64.b64decode(resp["result"]["data"]))
            return True
        return False


class BrowserManager:
    """Manages Chrome browser lifecycle and CDP connections.

    Connects to Chrome's remote debugging port (default 9222) to control
    browser tabs via the Chrome DevTools Protocol.
    """

    def __init__(self, cdp_host: str = "localhost", cdp_port: int = 9222):
        self.cdp_host = cdp_host
        self.cdp_port = cdp_port
        self._base_url = f"http://{cdp_host}:{cdp_port}"

    def is_running(self) -> bool:
        """Check if Chrome CDP is accessible."""
        try:
            urllib.request.urlopen(
                f"{self._base_url}/json/version", timeout=3
            )
            return True
        except Exception:
            return False

    def get_version(self) -> dict:
        """Get Chrome version info from CDP."""
        try:
            return json.loads(
                urllib.request.urlopen(
                    f"{self._base_url}/json/version", timeout=5
                ).read()
            )
        except Exception as e:
            raise BrowserNotRunningError(
                f"Cannot connect to Chrome CDP: {e}"
            )

    def get_tabs(self) -> list:
        """Get list of open browser tabs."""
        try:
            return json.loads(
                urllib.request.urlopen(
                    f"{self._base_url}/json", timeout=5
                ).read()
            )
        except Exception as e:
            raise BrowserNotRunningError(f"Cannot list tabs: {e}")

    async def connect_browser(self, retries: int = 10,
                              interval: float = 2) -> CDPSession:
        """Connect to the browser-level WebSocket endpoint.

        Used for creating/closing tabs.

        Args:
            retries: Number of connection attempts
            interval: Seconds between retries

        Returns:
            CDPSession connected to the browser endpoint

        Raises:
            BrowserNotRunningError: If connection fails after all retries
        """
        last_err = None
        for i in range(retries):
            try:
                version = self.get_version()
                ws_url = version.get("webSocketDebuggerUrl")
                if not ws_url:
                    raise ValueError("No webSocketDebuggerUrl in response")

                import websockets
                ws = await websockets.connect(ws_url)
                return CDPSession(ws)
            except Exception as e:
                last_err = e
                print(f"  ⏳ Waiting for Chrome... ({i + 1}/{retries})")
                await asyncio.sleep(interval)

        raise BrowserNotRunningError(
            f"Chrome not reachable after {retries} retries: {last_err}"
        )

    async def connect_tab(self, target_id: str) -> CDPSession:
        """Connect to a specific tab's WebSocket endpoint.

        Args:
            target_id: The Chrome target ID of the tab

        Returns:
            CDPSession connected to the tab

        Raises:
            BrowserNotRunningError: If tab cannot be found
        """
        tabs = self.get_tabs()
        ws_url = None
        for tab in tabs:
            if tab.get("id") == target_id:
                ws_url = tab.get("webSocketDebuggerUrl")
                break

        if not ws_url:
            raise BrowserNotRunningError(
                f"Tab {target_id} not found"
            )

        import websockets
        ws = await websockets.connect(ws_url)
        return CDPSession(ws)

    async def create_tab(self, url: str) -> str:
        """Open a new browser tab.

        Args:
            url: URL to navigate to

        Returns:
            The target ID of the new tab
        """
        session = await self.connect_browser()
        try:
            resp = await session.send(
                "Target.createTarget", {"url": url}
            )
            return resp["result"]["targetId"]
        finally:
            await session.ws.close()

    async def close_tab(self, target_id: str) -> None:
        """Close a browser tab.

        Args:
            target_id: The Chrome target ID of the tab to close
        """
        try:
            session = await self.connect_browser()
            try:
                await session.send(
                    "Target.closeTarget", {"targetId": target_id}
                )
            finally:
                await session.ws.close()
        except Exception:
            pass  # Tab may already be closed

    async def wait_page_stable(self, session: CDPSession,
                               timeout: int = 10) -> bool:
        """Wait for a page to finish loading (no spinners/skeletons).

        Args:
            session: CDPSession connected to the tab
            timeout: Max seconds to wait

        Returns:
            True if page became stable, False on timeout
        """
        for _ in range(timeout):
            await asyncio.sleep(1)
            result = await session.eval_js("""
                (function() {
                    const loaders = document.querySelectorAll(
                        '[class*="loading"], [class*="spinner"], [class*="skeleton"]'
                    );
                    return loaders.length > 0 ? 'loading' : 'stable';
                })()
            """)
            if result == "stable":
                return True
        return False
