from psd_tools import PSDImage

# Load your file
psd = PSDImage.open("Electric.psd")

print("-----------------------------")
print("ALL LAYERS IN YOUR FILE:")
print("-----------------------------")

def print_layers(layers):
    for layer in layers:
        if layer.is_group():
            print_layers(layer) # Dig inside folders
        else:
            print(f"Layer Name: '{layer.name}'")

print_layers(psd)
print("-----------------------------")