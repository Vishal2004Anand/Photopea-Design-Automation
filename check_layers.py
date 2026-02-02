import asyncio
from playwright.async_api import async_playwright

OUTER_HTML_URL = "http://127.0.0.1:8000/outer.html"

async def debug_connection():
    print("🕵️‍♂️ STARTING DEBUG SESSION...")
    
    async with async_playwright() as p:
        # headless=False so you can SEE the browser
        browser = await p.chromium.launch(headless=False)
        page = await browser.new_page()

        # --- ENABLE CONSOLE LOGGING ---
        # This prints browser errors to your Python terminal
        page.on("console", lambda msg: print(f"🔴 BROWSER LOG: {msg.text}"))
        page.on("pageerror", lambda exc: print(f"❌ BROWSER CRASH: {exc}"))

        try:
            print(f"🌍 Going to {OUTER_HTML_URL}...")
            await page.goto(OUTER_HTML_URL, timeout=30000)
            
            print("⏳ Waiting 10 seconds to see what happens...")
            await asyncio.sleep(10)

            # Check if Photopea loaded
            is_ready = await page.evaluate("typeof window.ppReady === 'function'")
            print(f"🧐 Is 'ppReady' function defined? {is_ready}")

            if is_ready:
                print("🚀 Trying Handshake...")
                await page.evaluate("window.ppReady()")
                print("✅ Handshake Success!")
            else:
                print("⚠️ 'ppReady' is MISSING. outer.html might have a syntax error.")

        except Exception as e:
            print(f"💥 PYTHON ERROR: {e}")
        
        print("\n🛑 KEEPING BROWSER OPEN. CHECK THE WINDOW FOR RED ERRORS!")
        print("Press CTRL+C in this terminal to stop.")
        
        # Keep running forever so you can inspect the browser
        await asyncio.Future() 

if __name__ == "__main__":
    asyncio.run(debug_connection())