import os
import base64
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright

# --- CONFIGURATION ---
PSD_FILE = "Electric.psd" 
OUTER_HTML_URL = "http://127.0.0.1:8000/outer.html"

def to_b64(path: str) -> str:
    if not Path(path).exists():
        raise FileNotFoundError(f"Missing file: {path}")
    return base64.b64encode(Path(path).read_bytes()).decode("ascii")

async def inspect_layers():
    print(f"🕵️‍♂️ INSPECTING LAYERS IN: {PSD_FILE}...")
    psd_b64 = to_b64(PSD_FILE)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()
        
        try:
            await page.goto(OUTER_HTML_URL, wait_until="domcontentloaded", timeout=30000)
        except:
            print("❌ Could not load outer.html")
            await browser.close()
            return

        # 1. Get the Photopea Frame
        try:
            frame_element = await page.wait_for_selector("iframe[src*='photopea.com']", timeout=60000)
            pp_frame = await frame_element.content_frame()
            try:
                await pp_frame.wait_for_selector("button", timeout=5000)
                await pp_frame.click("button")
            except:
                pass
            await page.wait_for_timeout(3000)
            await page.evaluate("() => window.ppReady()")
        except Exception as e:
            print(f"❌ Error loading Photopea: {e}")
            await browser.close()
            return

        # 2. Open PSD
        print("📂 Opening PSD file...")
        await page.evaluate("(b64) => window.openPSDBase64(b64)", psd_b64)
        
        # 3. WAIT FOR DOCUMENT TO LOAD (The Fix)
        print("⏳ Waiting for Photopea to process the file...")
        
        # Loop until Photopea says it has a document open
        for i in range(10): # Try for 20 seconds
            is_ready = await pp_frame.evaluate("""() => {
                try {
                    return app.documents.length > 0;
                } catch(e) { return false; }
            }""")
            
            if is_ready:
                break
            print(f"   ... still loading ({i+1}/10)")
            await page.wait_for_timeout(2000)

        # 4. EXTRACT LAYER NAMES
        print("🔍 Reading layer names...")
        try:
            layer_names = await pp_frame.evaluate("""() => {
                var names = [];
                try {
                    var layers = app.activeDocument.layers;
                    for (var i = 0; i < layers.length; i++) {
                        names.push(layers[i].name);
                    }
                } catch(e) {
                    return ["ERROR: Could not read layers even after waiting."];
                }
                return names;
            }""")

            print("\n" + "="*40)
            print("     📜 REAL LAYER NAMES IN YOUR FILE")
            print("="*40)
            for name in layer_names:
                print(f" 👉 {name}")
            print("="*40 + "\n")
            
        except Exception as e:
            print(f"❌ Failed to read layers: {e}")

        await browser.close()

if __name__ == "__main__":
    asyncio.run(inspect_layers())
    