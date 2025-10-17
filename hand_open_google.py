import time
import argparse
import webbrowser
from collections import deque

import cv2
import mediapipe as mp


def run(camera_index=0, frames_needed=6, debounce_seconds=4, url="https://portofolio-delta-hazel.vercel.app/about.html",
        movement_buffer=12, movement_threshold=100):
    """
    Deteksi tangan + lambaian:
    - frames_needed: jumlah frame berturut-turut di mana tangan terlihat sebelum mulai memeriksa lambaian
    - movement_buffer: banyak posisi x terakhir yang disimpan untuk mengukur rentang gerak
    - movement_threshold: ambang piksel (horizontal) untuk dianggap lambaian
    """
    mp_hands = mp.solutions.hands
    mp_drawing = mp.solutions.drawing_utils

    cap = cv2.VideoCapture(camera_index)
    if not cap.isOpened():
        print(f"[!] Tidak dapat membuka kamera index={camera_index}")
        return

    last_open = 0.0
    consecutive = 0
    x_buffer = deque(maxlen=movement_buffer)

    with mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=1,
        min_detection_confidence=0.6,
        min_tracking_confidence=0.5,
    ) as hands:
        try:
            cv2.namedWindow("Hand Wave Detector - press q to quit", cv2.WINDOW_NORMAL)
            while True:
                ret, frame = cap.read()
                if not ret:
                    break

                h, w = frame.shape[:2]
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                results = hands.process(frame_rgb)

                hand_detected = bool(results.multi_hand_landmarks)
                if hand_detected:
                    consecutive += 1
                    # Ambil landmark wrist (0) dari tangan pertama
                    hand_lm = results.multi_hand_landmarks[0].landmark[0]
                    x_px = int(hand_lm.x * w)
                    x_buffer.append(x_px)
                else:
                    consecutive = 0
                    x_buffer.clear()

                wave_detected = False
                if consecutive >= frames_needed and len(x_buffer) >= 2:
                    x_range = max(x_buffer) - min(x_buffer)
                    if x_range >= movement_threshold:
                        wave_detected = True

                # Jika lambaian terdeteksi dan debounce terpenuhi -> buka URL
                if wave_detected and (time.time() - last_open) > debounce_seconds:
                    try:
                        webbrowser.open(url)
                        last_open = time.time()
                        print(f"[i] Membuka {url} (wave detected; range={max(x_buffer)-min(x_buffer)} px)")
                        # setelah trigger, clear buffer agar tidak memicu lagi segera
                        x_buffer.clear()
                        consecutive = 0
                    except Exception as e:
                        print(f"[!] Gagal membuka browser: {e}")

                # Gambar hasil deteksi di frame
                if results.multi_hand_landmarks:
                    for hlm in results.multi_hand_landmarks:
                        mp_drawing.draw_landmarks(frame, hlm, mp_hands.HAND_CONNECTIONS)

                # Overlay status
                status = (f"HAND: {'YES' if hand_detected else 'NO'}  |  CNT: {consecutive}  |  "
                          f"RANGE: { (max(x_buffer)-min(x_buffer)) if x_buffer else 0 } px  |  LAST_OPEN: {int(time.time()-last_open)}s")
                cv2.putText(frame, status, (10, 20), cv2.FONT_HERSHEY_SIMPLEX, 0.5,
                            (0, 255, 0) if hand_detected else (0, 0, 255), 2)

                cv2.imshow("Hand Wave Detector - press q to quit", frame)
                key = cv2.waitKey(10) & 0xFF
                if key in (ord('q'), ord('Q'), 27):
                    break
        except KeyboardInterrupt:
            print("[i] Interrupted by user (Ctrl+C)")
        finally:
            cap.release()
            cv2.destroyAllWindows()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Deteksi lambaian tangan via webcam; buka URL saat lambaian terdeteksi.")
    p.add_argument("--camera", type=int, default=0, help="Index kamera (default 0)")
    p.add_argument("--frames", type=int, default=6, help="Jumlah frame berturut-turut tangan terlihat sebelum mengecek lambaian (default 6)")
    p.add_argument("--debounce", type=float, default=4.0, help="Detik sebelum boleh trigger lagi (default 4s)")
    p.add_argument("--url", type=str, default="https://portofolio-delta-hazel.vercel.app/about.html", help="URL yang dibuka saat trigger")
    p.add_argument("--buffer", type=int, default=12, help="Banyak posisi x terakhir untuk mengukur gerak (default 12)")
    p.add_argument("--threshold", type=int, default=100, help="Ambang piksel horizontal untuk dianggap lambaian (default 100)")
    args = p.parse_args()

    run(camera_index=args.camera, frames_needed=args.frames, debounce_seconds=args.debounce,
        url=args.url, movement_buffer=args.buffer, movement_threshold=args.threshold)