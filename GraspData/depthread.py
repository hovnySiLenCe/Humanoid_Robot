import numpy as np
from PIL import Image
import matplotlib.pyplot as plt

# Read the depth image
depth_img = np.array(Image.open('GraspData/depth-1.png'))

# Print original min and max
max_depth = np.max(depth_img)
min_depth = np.min(depth_img)
print(f"Original depth range: {min_depth} to {max_depth}")

# Filter out depths greater than 1000
filtered_depth = depth_img.copy()  # Create a copy
filtered_depth[filtered_depth > 10000] = 0  # Set values > 1000 to 0

# Display both images for comparison
plt.figure(figsize=(16, 8))

# Original image
plt.subplot(1, 2, 1)
plt.imshow(depth_img, cmap='jet')
plt.title('Original Depth Image')
plt.colorbar(label='Depth')

# Filtered image
plt.subplot(1, 2, 2)
plt.imshow(filtered_depth, cmap='jet')
plt.title('Filtered Depth Image (>1000 removed)')
plt.colorbar(label='Depth')

plt.tight_layout()
plt.show()