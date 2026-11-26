# The main navigation logic for AVS consists of determining the best path for users to move through using a centroid 
# Based on binary masks of detected objects gotten from the live video feed a centroid is placed on the largest possible connected free space.  
# which is later used to control the vibration motors.

import cv2 
import numpy as np

def generate_binary_mask(frame, results):
    binary_mask = np.zeros(frame.shape[:2], dtype=np.uint8)  # black mask
    masks = results[0].masks
    if masks is not None and masks.data is not None:
        mask_np = masks.data.cpu().numpy().astype(bool)
            # resize to match frame size
            # with nearest neighbor interpolation due to computational restrianits
        mask_np_resized = np.logical_or.reduce(mask_np, axis=0).astype(np.uint8)  
        binary_mask = cv2.resize(mask_np_resized, (frame.shape[1], frame.shape[0]), interpolation=cv2.INTER_NEAREST)

        #uncomment if using other interpolation methods other than INTER_NEAREST
        # Ensure the mask is binary: 0 for free space, 1 for obstacles with a bool -> uint8 cast
    #binary_mask = (binary_mask > 0).astype(np.uint8)
    return binary_mask


def generate_centroid_on_mask(binary_mask):
    #try to find the centroid of the largest free space region in the binary mask
    
    # Convert to uint8 and invert: free space=1, obstacles=0
    mask_uint8 = (binary_mask * 255).astype(np.uint8)
    inverted_mask = cv2.bitwise_not(mask_uint8)
    
    # Find connected components
    num_labels, labels, stats, centroids = cv2.connectedComponentsWithStats(
        inverted_mask, connectivity=8
    )
    
    if num_labels < 2:  # Only background exists
        print("No free space regions detected")
        return cv2.cvtColor(mask_uint8, cv2.COLOR_GRAY2BGR)
    
    # Find largest region (skip background label 0)
    areas = stats[1:, cv2.CC_STAT_AREA] 
    max_label = 1 + np.argmax(areas)
    
    # Get centroid (x,y)
    cx, cy = centroids[max_label]
    cx_int, cy_int = int(round(cx)), int(round(cy))

    # Verify centroid is in free space and if not fall back to deepest interior point 
    if labels[cy_int, cx_int] != max_label:
        region_mask = (labels == max_label).astype(np.uint8)
        dist_transform = cv2.distanceTransform(region_mask, cv2.DIST_L2, 5)
        _, _, _, max_loc = cv2.minMaxLoc(dist_transform)
        cx_int, cy_int= max_loc
    
    # Create visualization
    overlay = cv2.cvtColor(mask_uint8, cv2.COLOR_GRAY2BGR)
    cv2.circle(overlay, (cx_int, cy_int), 5, (0, 0, 255), -1)
    
    # Add info text
    text = f"Centroid: ({cx_int}, {cy_int})"
    cv2.putText(overlay, text, (cx_int + 10, cy_int - 10),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
    cv2.putText(overlay, f"Regions: {num_labels-1}", (10, 30),
                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 0, 0), 2)
    
    return overlay, cx_int, cy_int 

