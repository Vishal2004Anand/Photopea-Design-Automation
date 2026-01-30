import sys
import asyncio
import uvicorn
import warnings

# 1. Ignore the "Deprecation" warnings (Clean up the logs)
warnings.filterwarnings("ignore", category=DeprecationWarning)

# 2. FORCE WINDOWS TO USE "MODE A" (Proactor)
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

if __name__ == "__main__":
    print("🚀 Starting Server (Browser Support ENABLED)...")
    
    # ⚠️ CRITICAL CHANGE: reload=False
    # We MUST turn off reload. If reload=True, Windows spawns a new process 
    # that forgets the settings above, causing the crash.
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=False)