from fastapi import FastAPI, UploadFile, File, Form
from typing import Optional
import json
import os
# Import your new logic function
from logic import process_psd_with_photopea

app = FastAPI()
# -----------------------------
from fastapi.responses import FileResponse  # <--- Make sure to import this

# Add this route to your app
@app.get("/outer.html")
async def serve_html():
    return FileResponse("outer.html")
@app.post("/update-psd")
async def update_psd(
    file: UploadFile = File(...),
    replacements: str = Form(...),       # Handles Text JSON
    images: Optional[str] = Form(None)   # NEW: Handles Image JSON
):
    # 1. Save the file temporarily
    temp_filename = f"temp_{file.filename}"
    with open(temp_filename, "wb") as buffer:
        buffer.write(await file.read())

    # 2. Parse the JSON inputs
    try:
        text_data = json.loads(replacements)
    except:
        text_data = {}

    image_data = {}
    if images:
        try:
            image_data = json.loads(images)
        except:
            image_data = {}

    # 3. Call the logic with BOTH text and images
    url, error = await process_psd_with_photopea(temp_filename, text_data, image_data)

    # 4. Clean up input file
    if os.path.exists(temp_filename):
        os.remove(temp_filename)

    if error:
        return {"error": error}
    return {"url": url}