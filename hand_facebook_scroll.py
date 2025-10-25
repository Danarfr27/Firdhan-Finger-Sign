"""
hand_facebook_scroll.py

Uses MediaPipe + OpenCV to detect a raised hand. When a hand is detected above a vertical threshold,
the script opens Facebook in the default browser (once). While the hand remains visible:
- 1 finger (index) up -> scroll down the page
- 2 fingers (index + middle) up -> scroll up the page

Scroll behavior is sent to the OS using pyautogui.scroll (so it mimics a mouse wheel).

Assumptions:
- "Speed 0.5" maps to a scroll step of 50 (adjustable via SCROLL_SPEED multiplier).
- The script uses the first detected hand only.

Run: python hand_facebook_scroll.py

Press 'q' to quit.
"""

import time
import webbrowser

import cv2
import mediapipe as mp
import pyautogui


# --- Configuration ---
FACEBOOK_URL = "https://www.facebook.com/"
# How aggressively to scroll per detection step. 0.5 from the request is mapped to 50.
SPEED_FACTOR = 1.5
BASE_SCROLL = 100  # base scroll units; final = int(BASE_SCROLL * SPEED_FACTOR)
SCROLL_AMOUNT = max(1, int(BASE_SCROLL * SPEED_FACTOR))

# Previously the app only treated the hand as "active" when the wrist was
# inside a middle vertical band. That requirement has been removed so gestures
# are active whenever a hand is detected in the camera.

# Minimum delay between successive scroll events (seconds)
SCROLL_DELAY = 0.12


def fingers_up(landmarks):
    """Return (index_up, middle_up) booleans based on landmark positions.

    This function is intentionally minimal — it only determines index and middle finger states
    since the app only needs to distinguish 1 vs 2 fingers.
    """
    # landmark indices for tips & pip joints
    INDEX_TIP = 8
    INDEX_PIP = 6
    MIDDLE_TIP = 12
    MIDDLE_PIP = 10

    index_up = landmarks[INDEX_TIP].y < landmarks[INDEX_PIP].y
    middle_up = landmarks[MIDDLE_TIP].y < landmarks[MIDDLE_PIP].y
    return index_up, middle_up


def main():
    pyautogui.FAILSAFE = False

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Error: Could not open webcam.")
        return

    mp_hands = mp.solutions.hands
    mp_drawing = mp.solutions.drawing_utils

    opened_facebook = False
    last_scroll_time = 0

    with mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.6, min_tracking_confidence=0.6) as hands:
        print("Starting camera. Raise your hand to open Facebook. Use 1 finger to scroll down, 2 fingers to scroll up.")
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            h, w, _ = frame.shape
            # flip for natural interaction
            frame = cv2.flip(frame, 1)
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            results = hands.process(rgb)

            status_text = "No hand"

            if results.multi_hand_landmarks:
                hand_landmarks = results.multi_hand_landmarks[0]
                # Draw landmarks for feedback
                mp_drawing.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)

                # Any detected hand is now considered active for gestures.
                status_text = "Hand detected - active"
                # Open Facebook once on first hand detection (if desired)
                if not opened_facebook:
                    print("Hand detected - opening Facebook...")
                    webbrowser.open(FACEBOOK_URL)
                    opened_facebook = True

                # finger state detection (index, middle)
                index_up, middle_up = fingers_up(hand_landmarks.landmark)
                now = time.time()
                # decide scroll direction
                if index_up and not middle_up:
                    status_text = "1 finger: scroll down"
                    if now - last_scroll_time >= SCROLL_DELAY:
                        # negative -> scroll down
                        pyautogui.scroll(-SCROLL_AMOUNT)
                        last_scroll_time = now
                elif index_up and middle_up:
                    status_text = "2 fingers: scroll up"
                    if now - last_scroll_time >= SCROLL_DELAY:
                        pyautogui.scroll(SCROLL_AMOUNT)
                        last_scroll_time = now
                else:
                    status_text = "Hand raised - no scroll gesture"
            else:
                opened_facebook = opened_facebook  # no change; user may lower hand to stop

            # Draw status
            cv2.putText(frame, f"Status: {status_text}", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
            cv2.putText(frame, f"Scroll amount: {SCROLL_AMOUNT}", (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 0), 1)

            cv2.imshow("Hand Facebook Scroll", frame)

            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break

    cap.release()
    cv2.destroyAllWindows()


if __name__ == '__main__':
    main()
