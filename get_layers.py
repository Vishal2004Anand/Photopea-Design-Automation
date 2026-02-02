import asyncio
import base64
from pathlib import Path
from playwright.async_api import async_playwright

# --- CONFIGURATION ---
PSD_FILE = "Medu Vada Maker Stand 34.psd"
LOCAL_URL = "http://127.0.0.1:8000/outer.html"

def get_b64(path):
    if not Path(path).exists():
        print(f"❌ ERROR: File not found: {path}")
        return None
    return base64.b64encode(Path(path).read_bytes()).decode("ascii")

async def main():
    print(f"🕵️‍♂️ STARTING LAYER CHECK FOR: {PSD_FILE}")

    # 1. Read File
    psd_data = get_b64(PSD_FILE)
    if not psd_data: return

    async with async_playwright() as p:
        print("   -> Launching Browser...")
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()

        # --- ENABLE CONSOLE LOGGING (Crucial for debugging) ---
        page.on("console", lambda msg: print(f"   [BROWSER LOG]: {msg.text}"))
        page.on("pageerror", lambda exc: print(f"   [BROWSER ERROR]: {exc}"))

        # 2. Open the Loader Page
        print(f"🌍 Going to {LOCAL_URL}...")
        try:
            await page.goto(LOCAL_URL, timeout=30000)
        except:
            print("❌ ERROR: Could not load outer.html. Is your server running? (python -m http.server 8000)")
            await browser.close()
            return

        # 3. ROBUST CONNECT LOOP
        connected = False
        print("⏳ Waiting for Photopea to load (This can take 20s)...")
        
        # We give it one long try instead of many short ones
        try:
            # First, just wait for the function to exist
            await page.wait_for_function("typeof window.ppReady === 'function'", timeout=30000)
            
            # Now try the handshake with a long timeout
            print("🤝 Sending Handshake...")
            await page.evaluate("window.ppReady()", timeout=30000)
            
            print("✅ CONNECTION SUCCESSFUL!")
            connected = True
        except Exception as e:
            print(f"❌ HANDSHAKE FAILED: {e}")

        if not connected:
            print("🛑 STOPPING: Photopea failed to connect.")
            print("   (Check the [BROWSER LOG] above for details)")
            await browser.close()
            return

        # 4. Send the PSD
        print("📂 Sending PSD file...")
        await page.evaluate(f'window.openPSDBase64("{psd_data}")')

        # 5. Extract Layers
        print("🔍 Scanning for layers...")
        layers = None
        for i in range(30):
            layers = await page.evaluate("""
                (function() {
                    try {
                        if(!app || !app.activeDocument) return null;
                        var list = [];
                        function w(ls) {
                            for(var i=0; i<ls.length; i++) {
                                list.push(ls[i].name);
                                if(ls[i].typename == 'LayerSet') w(ls[i].layers);
                            }
                        }
                        w(app.activeDocument.layers);
                        return list;
                    } catch(e) { return null; }
                })()
            """)
            if layers:
                break
            print(f"   ... parsing file ({i}/30)")
            await asyncio.sleep(1)

        if layers:
            print("\n" + "="*40)
            print("     📜  LAYER NAMES FOUND")
            print("="*40)
            for l in layers:
                print(f'"{l}"')
            print("="*40 + "\n")
        else:
            print("❌ ERROR: File opened, but layers could not be read.")

        await browser.close()

if __name__ == "__main__":
    asyncio.run(main())