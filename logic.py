import os
import base64
import boto3
import requests  # <--- NEW IMPORT
from pathlib import Path
from playwright.async_api import async_playwright
from dotenv import load_dotenv
import re

def clean_psd_text(text):
    text = str(text)

    # remove common invisible unicode garbage
    text = text.replace('\u00A0', ' ')   # non-breaking space
    text = text.replace('\u200B', '')    # zero-width space
    text = text.replace('\uFEFF', '')    # BOM

    # collapse multiple spaces
    text = re.sub(r'\s+', ' ', text)

    return text.strip()

load_dotenv()

# --- CONFIGURATION ---
AWS_ACCESS_KEY = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
AWS_REGION = os.getenv("AWS_DEFAULT_REGION")
AWS_BUCKET = os.getenv("AWS_BUCKET")

# --- HELPER: UPLOAD TO S3 ---
def upload_to_s3(file_path: str, file_name: str):
    print(f"☁️ Uploading {file_name} to S3...")
    try:
        s3 = boto3.client(
            's3',
            aws_access_key_id=AWS_ACCESS_KEY,
            aws_secret_access_key=AWS_SECRET_KEY,
            region_name=AWS_REGION
        )
        s3.upload_file(file_path, AWS_BUCKET, file_name, ExtraArgs={'ACL': 'public-read'})
        file_url = f"https://{AWS_BUCKET}.s3.{AWS_REGION}.amazonaws.com/{file_name}"
        print(f"✅ Upload Success! URL: {file_url}")
        return file_url
    except Exception as e:
        print(f"❌ S3 Upload Failed: {e}")
        return None

# --- HELPER: Base64 ---
def to_b64(path: str) -> str:
    if not Path(path).exists(): 
        raise FileNotFoundError(f"Missing file: {path}")
    return base64.b64encode(Path(path).read_bytes()).decode("ascii")

# --- HELPER: DOWNLOAD URL TO BASE64 (NEW) ---
def download_url_to_b64(url: str) -> str:
    try:
        print(f"📥 Downloading image from URL: {url}")
        response = requests.get(url, timeout=15)
        response.raise_for_status()
        # Convert raw bytes to base64 string
        return base64.b64encode(response.content).decode('ascii')
    except Exception as e:
        print(f"❌ Failed to download image: {e}")
        return None

# --- MAIN AUTOMATION LOGIC ---
async def process_psd_with_photopea(file_path: str, text_replacements: dict, image_replacements: dict = None):
    print(f"--- STARTING PHOTOPEA AUTOMATION FOR: {file_path} ---")
    
    outer_url = "http://127.0.0.1:8000/outer.html"
    psd_b64 = to_b64(file_path)
    
    # --- Filename Logic ---
    clean_name = os.path.basename(file_path).replace("temp_", "")
    file_name_without_ext = os.path.splitext(clean_name)[0]
    output_filename = f"processed_{file_name_without_ext}.png"
    output_path = os.path.abspath(output_filename)

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=False) 
        page = await browser.new_page()
        
        try:
            await page.goto(outer_url, wait_until="domcontentloaded", timeout=30000)
        except:
            await browser.close()
            return None, "Could not load outer.html"

        # 1. Load Photopea
        try:
            frame_element = await page.wait_for_selector("iframe[src*='photopea.com']", timeout=60000)
            pp_frame = await frame_element.content_frame()
            try:
                await pp_frame.wait_for_selector("button", timeout=5000)
                await pp_frame.click("button")
            except:
                pass
            await page.wait_for_timeout(2000)
            await page.evaluate("() => window.ppReady()")
        except Exception as e:
            await browser.close()
            return None, f"Photopea load error: {e}"

        # 2. Open PSD
        await page.evaluate("(b64) => window.openPSDBase64(b64)", psd_b64)
        
        # 3. Apply Text Replacements
        # 3. Apply Text Replacements
        if text_replacements:
            for layer_name, new_text in text_replacements.items():
                clean_text = clean_psd_text(new_text)

                print(f"Replacing Text: {layer_name} -> '{clean_text}'")

                await page.evaluate(
                    "([name, txt]) => window.replaceTextLayer(name, txt)",
                    [layer_name, clean_text]
                )

        # 4. Apply Image Replacements (UPDATED LOGIC)
        if image_replacements:
            for layer_name, image_source in image_replacements.items():
                print(f"Replacing Image on layer: {layer_name}")
                
                final_b64 = None
                
                # Check if it is a URL
                if str(image_source).startswith("http"):
                    # Python downloads it first to avoid CORS issues
                    final_b64 = download_url_to_b64(image_source)
                else:
                    # Assume it is already Base64
                    final_b64 = image_source
                
                if final_b64:
                    # Send the Clean Base64 to the browser
                    await page.evaluate(f"""() => window.replaceSmartObject('{layer_name}', '{final_b64}')""")
                    await page.wait_for_timeout(2000) # Give it time to load
                else:
                    print(f"⚠️ Skipping layer {layer_name} because image download failed.")

        # 5. Save
        await page.wait_for_timeout(1000)
        png_b64 = await page.evaluate("() => window.exportPNG()")
        Path(output_path).write_bytes(base64.b64decode(png_b64))
        
        await browser.close()

    # --- Upload to S3 ---
    s3_url = upload_to_s3(output_path, output_filename)
    
    if s3_url:
        if os.path.exists(output_path):
            os.remove(output_path)
        return s3_url, None
    else:
        return None, "Failed to upload to S3"