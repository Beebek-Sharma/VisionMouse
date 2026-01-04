"""
Hand Gesture Mouse Control
Uses webcam + MediaPipe to track hand and control mouse cursor with index finger
"""

import cv2
import mediapipe as mp
import pyautogui
import numpy as np
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

# ============================================================================
# CONFIGURATION
# ============================================================================

# Camera settings
CAMERA_INDEX = 0  # Default webcam (try 1, 2 if this doesn't work)
FRAME_WIDTH = 640
FRAME_HEIGHT = 480

# Smoothing factor (0.0 = no smoothing, 0.9 = very smooth but laggy)
SMOOTHING = 0.5

# Screen dimensions
SCREEN_WIDTH, SCREEN_HEIGHT = pyautogui.size()

# Disable PyAutoGUI failsafe (moving mouse to corner won't raise exception)
pyautogui.FAILSAFE = False

# ============================================================================
# MEDIAPIPE SETUP
# ============================================================================

# Create hand landmarker using the new task-based API (MediaPipe 0.10+)
base_options = python.BaseOptions(model_asset_path='hand_landmarker.task')
options = vision.HandLandmarkerOptions(
    base_options=base_options,
    running_mode=vision.RunningMode.VIDEO,
    num_hands=1,
    min_hand_detection_confidence=0.7,
    min_hand_presence_confidence=0.7,
    min_tracking_confidence=0.7
)

landmarker = vision.HandLandmarker.create_from_options(options)

# ============================================================================
# CAMERA SETUP
# ============================================================================

cap = cv2.VideoCapture(CAMERA_INDEX)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)

# Check if camera opened successfully
if not cap.isOpened():
    print("Error: Could not open camera")
    exit()

# ============================================================================
# SMOOTHING VARIABLES
# ============================================================================

# Store previous smoothed coordinates
prev_x, prev_y = 0, 0
first_frame = True

# ============================================================================
# MAIN LOOP
# ============================================================================

print("Hand Mouse Control Started")
print("- Move your index finger to control the cursor")
print("- Press 'q' to quit")
print("-" * 50)

frame_count = 0

while True:
    # Read frame from camera
    success, frame = cap.read()
    if not success:
        print("Failed to read from camera")
        break
    
    # Flip frame horizontally for mirror effect (more intuitive)
    frame = cv2.flip(frame, 1)
    
    # Convert BGR (OpenCV format) to RGB (MediaPipe format)
    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    
    # Create MediaPipe Image
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
    
    # Process frame with MediaPipe
    # Use timestamp in milliseconds for video mode
    frame_count += 1
    timestamp_ms = int(frame_count * 33.33)  # Assuming ~30 FPS
    
    detection_result = landmarker.detect_for_video(mp_image, timestamp_ms)
    
    # Check if hand(s) detected
    if detection_result.hand_landmarks:
        # Get first hand (we're only tracking one)
        hand_landmarks = detection_result.hand_landmarks[0]
        
        # Draw hand landmarks on frame for visual feedback
        h, w, _ = frame.shape
        
        # Draw landmarks as circles
        for landmark in hand_landmarks:
            x = int(landmark.x * w)
            y = int(landmark.y * h)
            cv2.circle(frame, (x, y), 5, (0, 255, 0), -1)
        
        # Draw connections between landmarks
        # MediaPipe hand landmark connections
        connections = [
            (0, 1), (1, 2), (2, 3), (3, 4),  # Thumb
            (0, 5), (5, 6), (6, 7), (7, 8),  # Index
            (0, 9), (9, 10), (10, 11), (11, 12),  # Middle
            (0, 13), (13, 14), (14, 15), (15, 16),  # Ring
            (0, 17), (17, 18), (18, 19), (19, 20),  # Pinky
            (5, 9), (9, 13), (13, 17)  # Palm
        ]
        
        for connection in connections:
            start_idx, end_idx = connection
            start = hand_landmarks[start_idx]
            end = hand_landmarks[end_idx]
            start_point = (int(start.x * w), int(start.y * h))
            end_point = (int(end.x * w), int(end.y * h))
            cv2.line(frame, start_point, end_point, (255, 255, 255), 2)
        
        # Get index finger tip (landmark 8)
        index_finger_tip = hand_landmarks[8]
        
        # Extract normalized coordinates (0.0 to 1.0)
        # Note: x=0 is left, x=1 is right
        #       y=0 is top, y=1 is bottom
        norm_x = index_finger_tip.x
        norm_y = index_finger_tip.y
        
        # Convert normalized coordinates to screen coordinates
        screen_x = int(norm_x * SCREEN_WIDTH)
        screen_y = int(norm_y * SCREEN_HEIGHT)
        
        # Apply smoothing using exponential moving average
        if first_frame:
            # First detection: initialize smoothed coordinates
            smooth_x = screen_x
            smooth_y = screen_y
            first_frame = False
        else:
            # Smooth coordinates: blend previous and current positions
            smooth_x = int(prev_x * SMOOTHING + screen_x * (1 - SMOOTHING))
            smooth_y = int(prev_y * SMOOTHING + screen_y * (1 - SMOOTHING))
        
        # Move mouse to smoothed coordinates
        pyautogui.moveTo(smooth_x, smooth_y)
        
        # Update previous coordinates for next frame
        prev_x, prev_y = smooth_x, smooth_y
        
        # Display coordinates on frame
        cv2.putText(
            frame,
            f"Cursor: ({smooth_x}, {smooth_y})",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )
    else:
        # No hand detected
        cv2.putText(
            frame,
            "No hand detected",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 0, 255),
            2
        )
    
    # Display frame
    cv2.imshow("Hand Mouse Control", frame)
    
    # Check for 'q' key to quit
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# ============================================================================
# CLEANUP
# ============================================================================

cap.release()
cv2.destroyAllWindows()
landmarker.close()

print("Hand Mouse Control Stopped")
