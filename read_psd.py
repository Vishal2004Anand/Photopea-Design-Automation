from psd_tools import PSDImage

# --- CHANGE THIS TO YOUR FILE NAME ---
FILE_NAME = "MeduVadaMakerStand34.psd"

def print_layers(layers, indent=0):
    for layer in layers:
        # Print the layer name
        prefix = "   " * indent
        kind = "[G]" if layer.is_group() else "[L]"
        print(f"{prefix} {kind} {layer.name}")
        
        # If it is a group/folder, look inside it
        if layer.is_group():
            print_layers(layer, indent + 1)

try:
    print(f"🕵️‍♂️ READING FILE: {FILE_NAME}...")
    psd = PSDImage.open(FILE_NAME)
    
    print("\n" + "="*30)
    print(" 📜 ALL LAYERS FOUND")
    print("="*30)
    
    print_layers(psd)
    
    print("="*30 + "\n")

except FileNotFoundError:
    print(f"❌ ERROR: Could not find '{FILE_NAME}'")
except Exception as e:
    print(f"❌ ERROR: {e}")