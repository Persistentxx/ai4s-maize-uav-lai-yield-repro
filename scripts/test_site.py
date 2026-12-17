#!/usr/bin/env python3
"""Browser-level smoke test over Chrome DevTools Protocol.

Usage:
  1. Start Chrome with --headless=new --remote-debugging-port=9231 ...
  2. python scripts/test_site.py http://127.0.0.1:9231 file:///.../index.html
"""

from __future__ import annotations

import json
import sys
import time

import requests
import websocket


class CDP:
    def __init__(self, websocket_url: str):
        self.ws = websocket.create_connection(websocket_url, timeout=10, suppress_origin=True)
        self.next_id = 1
        self.events: list[dict] = []

    def call(self, method: str, params: dict | None = None) -> dict:
        request_id = self.next_id
        self.next_id += 1
        self.ws.send(json.dumps({"id": request_id, "method": method, "params": params or {}}))
        while True:
            message = json.loads(self.ws.recv())
            if message.get("id") == request_id:
                if "error" in message:
                    raise RuntimeError(f"{method}: {message['error']}")
                return message.get("result", {})
            if "method" in message:
                self.events.append(message)

    def evaluate(self, expression: str):
        result = self.call(
            "Runtime.evaluate",
            {"expression": expression, "returnByValue": True, "awaitPromise": True},
        )
        if "exceptionDetails" in result:
            raise RuntimeError(result["exceptionDetails"])
        return result.get("result", {}).get("value")

    def close(self):
        self.ws.close()


def wait_for(cdp: CDP, expression: str, timeout: float = 8.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if cdp.evaluate(expression):
            return
        time.sleep(0.15)
    raise TimeoutError(expression)


def main() -> None:
    if len(sys.argv) != 3:
        raise SystemExit("Usage: test_site.py <cdp-http-url> <page-url>")
    sys.stdout.reconfigure(encoding="utf-8")
    cdp_url, page_url = sys.argv[1:]
    targets = requests.get(f"{cdp_url}/json", timeout=5).json()
    page = next(target for target in targets if target["type"] == "page")
    cdp = CDP(page["webSocketDebuggerUrl"])
    cdp.call("Runtime.enable")
    cdp.call("Page.enable")
    cdp.call("Log.enable")
    cdp.call(
        "Emulation.setDeviceMetricsOverride",
        {"width": 1440, "height": 1000, "deviceScaleFactor": 1, "mobile": False},
    )
    cdp.call("Page.navigate", {"url": page_url})
    wait_for(
        cdp,
        "document.querySelectorAll('.scatter-point').length===30 && document.querySelectorAll('.heatmap-cell').length===20",
    )

    desktop = cdp.evaluate(
        """({
          title: document.title,
          innerWidth: window.innerWidth,
          scrollWidth: document.documentElement.scrollWidth,
          scatterPoints: document.querySelectorAll('.scatter-point').length,
          heatmapCells: document.querySelectorAll('.heatmap-cell').length,
          tableRows: document.querySelectorAll('#table2-body tr').length,
          formulaItems: document.querySelectorAll('.formula-item').length,
          warningVisible: document.body.innerText.includes('数据包 assets/data.js 未加载')
        })"""
    )
    assert desktop["scatterPoints"] == 30
    assert desktop["heatmapCells"] == 20
    assert desktop["tableRows"] == 5
    assert desktop["formulaItems"] == 5
    assert not desktop["warningVisible"]
    assert desktop["scrollWidth"] <= desktop["innerWidth"]

    cdp.evaluate("document.querySelector('#scatter-tabs [data-index=\"NDVI\"]').click()")
    wait_for(cdp, "document.getElementById('active-index-title').textContent==='NDVI' && document.querySelectorAll('.scatter-point').length===30")
    assert cdp.evaluate("document.querySelector('#scatter-tabs [aria-selected=\"true\"]').dataset.index") == "NDVI"

    cdp.evaluate("document.querySelector('#heatmap-tabs [data-metric=\"RMSE\"]').click()")
    wait_for(cdp, "document.querySelector('#heatmap-tabs [aria-selected=\"true\"]').dataset.metric==='RMSE'")
    cdp.evaluate("document.querySelector('.heatmap-cell').click()")
    wait_for(cdp, "document.querySelector('#heatmap-detail .detail-value') !== null")

    cdp.call(
        "Emulation.setDeviceMetricsOverride",
        {
            "width": 320,
            "height": 800,
            "deviceScaleFactor": 1,
            "mobile": True,
            "screenWidth": 320,
            "screenHeight": 800,
        },
    )
    cdp.call("Page.reload")
    wait_for(cdp, "document.querySelectorAll('.scatter-point').length===30")
    time.sleep(0.3)
    mobile = cdp.evaluate(
        """({
          innerWidth: window.innerWidth,
          scrollWidth: document.documentElement.scrollWidth,
          clientWidth: document.documentElement.clientWidth,
          bodyScrollWidth: document.body.scrollWidth,
          bodyClientWidth: document.body.clientWidth,
          visualWidth: window.visualViewport ? window.visualViewport.width : null,
          heroWidth: Math.round(document.querySelector('.hero-grid').getBoundingClientRect().width),
          navToggleVisible: getComputedStyle(document.querySelector('.nav-toggle')).display !== 'none'
        })"""
    )
    assert mobile["navToggleVisible"]
    assert mobile["clientWidth"] == 320
    assert mobile["scrollWidth"] <= mobile["clientWidth"]
    assert mobile["heroWidth"] <= mobile["clientWidth"]

    exceptions = [
        event
        for event in cdp.events
        if event.get("method") == "Runtime.exceptionThrown"
    ]
    severe_logs = [
        event
        for event in cdp.events
        if event.get("method") == "Log.entryAdded"
        and event.get("params", {}).get("entry", {}).get("level") == "error"
    ]
    assert not exceptions, exceptions
    assert not severe_logs, severe_logs
    print(json.dumps({"desktop": desktop, "mobile": mobile, "interactions": "passed", "console_errors": 0}, ensure_ascii=False, indent=2))
    cdp.close()


if __name__ == "__main__":
    main()
