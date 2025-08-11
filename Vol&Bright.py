import cv2
import mediapipe as mp
import numpy as np
import screen_brightness_control as sbc
from ctypes import cast, POINTER
from comtypes import CLSCTX_ALL
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
import time

# Setup MediaPipe
mp_hands = mp.solutions.hands
hands = mp_hands.Hands(max_num_hands=1, min_detection_confidence=0.7)

# Setup webcam
cap = cv2.VideoCapture(0)

# Setup audio interface (Windows)
devices = AudioUtilities.GetSpeakers()
interface = devices.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
volume = cast(interface, POINTER(IAudioEndpointVolume))
vol_min, vol_max = volume.GetVolumeRange()[:2]

# Initialize brightness and volume
current_brightness = sbc.get_brightness()[0]
current_volume = volume.GetMasterVolumeLevel()

def fingers_up(hand_landmarks):
    finger_tips = [4, 8, 12, 16, 20]
    finger_pips = [3, 6, 10, 14, 18]
    fingers = []
    
    # Thumb: tip x < pip x means thumb is open (for webcam flip)
    if hand_landmarks.landmark[finger_tips[0]].x < hand_landmarks.landmark[finger_pips[0]].x:
        fingers.append(1)
    else:
        fingers.append(0)
    
    # Other fingers: tip y < pip y means finger is open
    for tip, pip in zip(finger_tips[1:], finger_pips[1:]):
        if hand_landmarks.landmark[tip].y < hand_landmarks.landmark[pip].y:
            fingers.append(1)
        else:
            fingers.append(0)
    return fingers  # [thumb, index, middle, ring, pinky]

def volume_up():
    global current_volume
    current_volume = min(current_volume + 1.0, vol_max)
    volume.SetMasterVolumeLevel(current_volume, None)
    print(f"Volume Up: {current_volume:.2f}")

def volume_down():
    global current_volume
    current_volume = max(current_volume - 1.0, vol_min)
    volume.SetMasterVolumeLevel(current_volume, None)
    print(f"Volume Down: {current_volume:.2f}")

def brightness_up():
    global current_brightness
    current_brightness = min(current_brightness + 2, 100)
    sbc.set_brightness(current_brightness)
    print(f"Brightness Up: {current_brightness}%")

def brightness_down():
    global current_brightness
    current_brightness = max(current_brightness - 2, 0)
    sbc.set_brightness(current_brightness)
    print(f"Brightness Down: {current_brightness}%")

last_action_time = 0
action_delay = 0.5  # seconds delay between actions

while True:
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.flip(frame, 1)
    img_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    result = hands.process(img_rgb)

    cv2.putText(frame, "Gesture Control: Vol Up/Down & Bright Up/Down", (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,0), 2)

    if result.multi_hand_landmarks:
        hand = result.multi_hand_landmarks[0]
        fingers = fingers_up(hand)
        now = time.time()

        thumb, index, middle, ring, pinky = fingers

        # Volume Up: all fingers open
        if fingers == [1,1,1,1,1]:
            if now - last_action_time > action_delay:
                volume_up()
                last_action_time = now
                cv2.putText(frame, "Volume Up", (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,255,0), 3)

        # Volume Down: all fingers closed
        elif fingers == [0,0,0,0,0]:
            if now - last_action_time > action_delay:
                volume_down()
                last_action_time = now
                cv2.putText(frame, "Volume Down", (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 3)

        # Brightness Up: index and middle finger up, others down
        elif fingers == [0,1,1,0,0]:
            if now - last_action_time > action_delay:
                brightness_up()
                last_action_time = now
                cv2.putText(frame, "Brightness Up", (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 1, (255,255,0), 3)

        # Brightness Down: only index finger up
        elif fingers == [0,1,0,0,0]:
            if now - last_action_time > action_delay:
                brightness_down()
                last_action_time = now
                cv2.putText(frame, "Brightness Down", (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 1, (255,0,0), 3)

        mp.solutions.drawing_utils.draw_landmarks(frame, hand, mp_hands.HAND_CONNECTIONS)

    else:
        cv2.putText(frame, "Show hand gestures", (10, 70), cv2.FONT_HERSHEY_SIMPLEX, 1, (0,0,255), 3)

    cv2.imshow("Gesture Volume & Brightness Control", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
