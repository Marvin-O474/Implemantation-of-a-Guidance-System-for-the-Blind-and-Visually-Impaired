# help visualize results

import cv2 

def display_results(frame, results, start_y=30, line_height=40,
                       font=cv2.FONT_HERSHEY_SIMPLEX, font_scale=0.7, thickness=2):
    for i, (text, color) in enumerate(results):
        y = start_y + i * line_height
        cv2.putText(frame, text, (10, y), font, font_scale, color, thickness)

