import base64
import asyncio
from pathlib import Path
import re
import requests
from playwright.async_api import async_playwright
from typing import Optional

PSD_PATH = "temp1.psd"
OUT_PATH = "output.png"

def to_b64(path: str) -> str:
    return base64.b64encode(Path(path).read_bytes()).decode("ascii")

def image_url_to_b64(url: str) -> Optional[str]:
    try:
        r = requests.get(url, timeout=10)
        r.raise_for_status()
        b64 = base64.b64encode(r.content).decode("ascii")
        return "__IMG_B64__" + b64
    except Exception as e:
        print("⚠️ Image fetch failed:", e)
        return None
    
replacements = {
    "pg_1_{heading_1}": "",
    "pg_1_{logo}": image_url_to_b64(
        "https://staticnew.locowiz.com/locomedia/logo/1725442542_1898581463.png"
    )
}

async def run():
    
    outer_url = "http://localhost:8000/outer.html?v=12345"
    psd_b64 = to_b64(PSD_PATH)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()
        page.on("console", lambda msg: print("PAGE:", msg.text))

        await page.goto(outer_url, wait_until="domcontentloaded")

        # 2️⃣ WAIT until Photopea iframe is injected (not just selector, but src)
        pp_iframe_element = await page.wait_for_selector(
            "iframe[src*='photopea.com']",
            timeout=60000
        )

        # 3️⃣ Get the iframe context
        pp_frame = await pp_iframe_element.content_frame()
        if not pp_frame:
            raise RuntimeError("Iframe found but content_frame() is None")

        print("✅ Photopea iframe detected")

        # 4️⃣ WAIT until the button exists INSIDE the iframe
        # (this is the button you showed)
        await pp_frame.wait_for_selector(
            "button",
            timeout=60000
        )

        print("✅ Button detected inside iframe")

        # 5️⃣ CLICK the button (no guessing, no JS calls)
        await pp_frame.click("button")

        print("✅ Start button clicked")

        await page.wait_for_timeout(5000)

        print("✅ Photopea editor ready")

        # Strong readiness handshake (echo token)
        await page.evaluate("() => window.ppReady()")

        # Open the PSD and get a confirmation string
        opened = await page.evaluate("(b64) => window.openPSDBase64(b64)", psd_b64)
        print("✅ PSD opened:", opened)

        try:
            await page.evaluate(
                "(data) => window.replaceLayersFromMap(data)",
                replacements
            )
            print("✅ Text replaced (if layer existed)")
        except Exception as e:
            print("⚠️ Text replace skipped:", e)

        print("✅ Text replaced — check Photopea UI")

        await page.wait_for_timeout(5000)

        png_b64 = await page.evaluate("() => window.exportPNG()")
        png_bytes = base64.b64decode(png_b64)

        # Optional sanity check: PNG signature
        assert png_bytes[:8] == b"\x89PNG\r\n\x1a\n", "Not a valid PNG payload"

        Path(OUT_PATH).write_bytes(png_bytes)
        print("✅ PNG exported:", OUT_PATH, "bytes:", len(png_bytes))

        # Keep it open so you can SEE it in the UI
        await page.wait_for_timeout(120000)

        await browser.close()

asyncio.run(run())
