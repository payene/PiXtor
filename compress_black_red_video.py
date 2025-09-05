import numpy as np
import matplotlib.pyplot as plt
from PIL import Image
from collections import defaultdict

# Génération de 10 frames synthétiques (100x100 pixels)
# Chaque frame contient un carré rouge qui se déplace légèrement

frame_count = 10
frame_size = (100, 100)
frames = []

for i in range(frame_count):
    frame = np.zeros((frame_size[0], frame_size[1], 3), dtype=np.uint8)
    top_left = (10 + i, 10 + i)
    bottom_right = (30 + i, 30 + i)
    frame[top_left[0]:bottom_right[0], top_left[1]:bottom_right[1]] = [255, 0, 0]
    frames.append(frame)

# Visualiser la première et la dernière frame
fig, axes = plt.subplots(1, 2, figsize=(8, 4))
axes[0].imshow(frames[0])
axes[0].set_title("Frame 0")
axes[1].imshow(frames[-1])
axes[1].set_title("Frame 9")
for ax in axes:
    ax.axis("off")
plt.tight_layout()
plt.show()

# Création de la table de pixels P et génération des signatures

pixel_table = {}
pixel_to_id = {}
id_to_pixel = {}
next_id = 0
signatures = []

for frame in frames:
    frame_signature = []
    for row in frame:
        for pixel in row:
            key = tuple(pixel)
            if key not in pixel_to_id:
                pixel_to_id[key] = next_id
                id_to_pixel[next_id] = key
                next_id += 1
            frame_signature.append(pixel_to_id[key])
    signatures.append(frame_signature)

# Résumé du résultat
unique_pixels = len(pixel_to_id)
total_pixels = frame_count * frame_size[0] * frame_size[1]

unique_pixels, total_pixels, round(unique_pixels / total_pixels * 100, 2)
