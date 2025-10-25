import time
import argparse
import webbrowser
from collections import deque

import cv2
import mediapipe as mp
import pyautogui
from ctypes import POINTER, cast
try:
    from comtypes import CLSCTX_ALL
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume, ISimpleAudioVolume
    PYCW_AVAILABLE = True
except Exception:
    PYCW_AVAILABLE = False


def unmute_browser_sessions(target_names=None, level=0.7):
    """Unmute and set volume for known browser processes (per-app).

    target_names: list of process names to target, e.g. ['chrome.exe', 'msedge.exe']
    Returns True if at least one session was modified.
    """
    if not PYCW_AVAILABLE:
        return False

    if target_names is None:
        target_names = ['chrome.exe', 'msedge.exe', 'firefox.exe', 'brave.exe']

    sessions = AudioUtilities.GetAllSessions()
    modified = False
    for session in sessions:
        proc = session.Process
        try:
            if proc and proc.name().lower() in target_names:
                volume = session._ctl.QueryInterface(ISimpleAudioVolume)
                # unmute
                try:
                    volume.SetMute(0, None)
                except Exception:
                    pass
                # set volume scalar if available
                try:
                    volume.SetMasterVolume(level, None)
                except Exception:
                    pass
                modified = True
        except Exception:
            # some sessions may not have Process info or other quirks
            continue

    return modified


def run(camera_index=0, frames_needed=5, debounce_seconds=1.0, url="https://www.tiktok.com/",
        scroll_amount=500, movement_buffer=6):
    """
    Deteksi jumlah jari terangkat (index & middle) dan lakukan scroll pada TikTok.

    - frames_needed: jumlah frame berturut-turut gesture harus terlihat sebelum trigger
    - debounce_seconds: jeda minimal (detik) antara aksi scroll berikutnya
    - scroll_amount: jumlah scroll (pyautogui.scroll). Positive => up, Negative => down
    """
    mp_hands = mp.solutions.hands
    mp_drawing = mp.solutions.drawing_utils

    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        print(f"[!] Tidak dapat membuka kamera index={camera_index}")
        return

    last_action = 0.0
    consec = 0
    gesture_buffer = deque(maxlen=movement_buffer)

    with mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=1,
        min_detection_confidence=0.6,
        min_tracking_confidence=0.5,
    ) as hands:
        try:
            cv2.namedWindow("Hand TikTok Control - press q to quit", cv2.WINDOW_NORMAL)
            opened = False
            while True:
                ret, frame = cap.read()
                if not ret:
                    break

                h, w = frame.shape[:2]
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                results = hands.process(frame_rgb)

                finger_count = 0
                hand_detected = False

                if results.multi_hand_landmarks and results.multi_handedness:
                    hand_detected = True
                    consec += 1
                    lm = results.multi_hand_landmarks[0].landmark

                    # More robust per-finger detection with small threshold and pinky fallback
                    # Use landmarks: tip vs pip/mcp for each finger
                    thr = 0.02  # tolerance in normalized coordinates
                    index_up = (lm[8].y < lm[6].y - thr) or (lm[8].y < lm[5].y)
                    middle_up = (lm[12].y < lm[10].y - thr) or (lm[12].y < lm[9].y)
                    ring_up = (lm[16].y < lm[14].y - thr) or (lm[16].y < lm[13].y)
                    pinky_up = (lm[20].y < lm[18].y - thr) or (lm[20].y < lm[17].y)

                    # Determine finger count with pinky fallback for the 3rd finger
                    if index_up and middle_up and (ring_up or pinky_up):
                        finger_count = 3
                    elif index_up and middle_up:
                        finger_count = 2
                    elif index_up:
                        finger_count = 1
                    else:
                        finger_count = 0

                    # append and also expose per-finger info via overlay
                    gesture_buffer.append(finger_count)
                    per_finger_debug = f"I:{int(index_up)} M:{int(middle_up)} R:{int(ring_up)} P:{int(pinky_up)}"
                else:
                    consec = 0
                    gesture_buffer.clear()

                # Hitung mode gesture yang paling sering ada di buffer
                mode_gesture = 0
                if gesture_buffer:
                    mode_gesture = max(set(gesture_buffer), key=gesture_buffer.count)

                triggered = False
                action = None
                if consec >= frames_needed and (time.time() - last_action) > debounce_seconds:
                    if mode_gesture == 1:
                        # scroll down (negative)
                        try:
                            webbrowser.open(url, new=2) if not opened else None
                            pyautogui.scroll(-abs(scroll_amount))
                            last_action = time.time()
                            triggered = True
                            action = "SCROLL DOWN"
                            opened = True
                        except Exception as e:
                            print(f"[!] Gagal scroll down: {e}")
                    elif mode_gesture == 2:
                        # scroll up (positive)
                        try:
                            webbrowser.open(url, new=2) if not opened else None
                            pyautogui.scroll(abs(scroll_amount))
                            last_action = time.time()
                            triggered = True
                            action = "SCROLL UP"
                            opened = True
                        except Exception as e:
                            print(f"[!] Gagal scroll up: {e}")
                    #elif mode_gesture == 3:
                        # three fingers: unmute / set system volume (attempt via pycaw)
                        try:
                            if not opened:
                                webbrowser.open(url, new=2)
                                opened = True

                            print('[i] Gesture=3 detected -> setting/unmuting system/browser volume')
                            modified = False
                            # Try per-app (browser) sessions first
                            try:
                                modified = unmute_browser_sessions()
                            except Exception:
                                modified = False

                            if not modified and PYCW_AVAILABLE:
                                # fallback to master device volume
                                try:
                                    devices = AudioUtilities.GetSpeakers()
                                    interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
                                    volume = cast(interface, POINTER(IAudioEndpointVolume))
                                    try:
                                        volume.SetMute(0, None)
                                    except Exception:
                                        pass
                                    try:
                                        volume.SetMasterVolumeLevelScalar(0.7, None)
                                    except Exception:
                                        pass
                                    modified = True
                                except Exception:
                                    modified = False

                            if not modified:
                                # ultimate fallback: try pressing volume up key
                                try:
                                    pyautogui.press('volumeup')
                                except Exception:
                                    pass

                            triggered = True
                            action = "UNMUTE/SET VOLUME"
                        except Exception as e:
                            print(f"[!] Gagal set volume: {e}")

                # Gambar hand landmarks
                if results.multi_hand_landmarks:
                    for hlm in results.multi_hand_landmarks:
                        mp_drawing.draw_landmarks(frame, hlm, mp_hands.HAND_CONNECTIONS)

                try:
                    debug_f = per_finger_debug
                except Exception:
                    debug_f = ''

                status = (f"HAND: {'YES' if hand_detected else 'NO'}  |  FINGERS:{mode_gesture}  |  CNT:{consec}  |  "
                          f"{debug_f}  |  ACTION:{action if action else '-'}")
                cv2.putText(frame, status, (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                            (0, 255, 0) if hand_detected else (0, 0, 255), 2)

                cv2.imshow("Hand TikTok Control - press q to quit", frame)
                key = cv2.waitKey(10) & 0xFF
                if key in (ord('q'), ord('Q'), 27):
                    break
        except KeyboardInterrupt:
            print("[i] Interrupted by user (Ctrl+C)")
        finally:
            cap.release()
            cv2.destroyAllWindows()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Kontrol scrolling TikTok via webcam (1 finger => down, 2 fingers => up)")
    p.add_argument("--camera", type=int, default=0, help="Index kamera (default 0)")
    p.add_argument("--frames", type=int, default=5, help="Jumlah frame berturut-turut gesture harus terlihat (default 5)")
    p.add_argument("--debounce", type=float, default=1.0, help="Detik sebelum boleh trigger lagi (default 1s)")
    p.add_argument("--url", type=str, default="https://www.tiktok.com/", help="URL TikTok (default https://www.tiktok.com/)")
    p.add_argument("--scroll", type=int, default=500, help="Jumlah scroll (default 500)")
    args = p.parse_args()

    run(camera_index=args.camera, frames_needed=args.frames, debounce_seconds=args.debounce,
        url=args.url, scroll_amount=args.scroll)
