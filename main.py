import cv2
import pyautogui
import time
import numpy as np
import threading
from collections import deque
import sys
from PyQt5.QtWidgets import QApplication
from PyQt5.QtCore import QTimer

from control_window import DoorDetectorControlWindow

class EmergencyAltTabDetector:
    def __init__(self, cooldown_period=3, door_edge_roi=None, sensitivity=30):

        self.cooldown_period = cooldown_period
        self.door_edge_roi = door_edge_roi
        self.sensitivity = sensitivity
        
        self.last_action_time = 0
        self.frame = None
        self.stopped = False
        self.lock = threading.Lock()
        
        # Background subtraction with noise-resistant settings
        self.bg_subtractor = cv2.createBackgroundSubtractorMOG2(
            detectShadows=False, 
            varThreshold=50,  # Increased to reduce noise sensitivity
            history=1000      # Longer history for stable background
        )
        
        # Motion history for debouncing
        self.motion_history = deque(maxlen=10)
        self.motion_values = deque(maxlen=10)
        self.stable_frames = 0
        self.baseline_noise = 0
        self.noise_samples = []
        
        # Performance optimizations
        self.frame_skip = 1
        self.frame_count = 0
        
        # Control window integration
        self.control_window = None
        self.debug_enabled = True

    #Connecting the control window for real-time updates
    def set_control_window(self, control_window):
        self.control_window = control_window
        if control_window:
            control_window.connect_detector(self)

    def start(self):
        self.thread = threading.Thread(target=self.run, daemon=True)
        self.thread.start()

    def stop(self):
        self.stopped = True

    def run(self):
        try:
            cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
            if not cap.isOpened():
                print("Error: Could not open webcam.")
                return
                
            # Capture settings
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            cap.set(cv2.CAP_PROP_FPS, 60)
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

            print("Door detector started. Alt-tab protection active!")
            
            while not self.stopped:
                try:
                    ret, frame = cap.read()
                    if not ret:
                        continue
                        
                    # Frame Skipping
                    self.frame_count += 1
                    if self.frame_count % self.frame_skip != 0:
                        continue

                    with self.lock:
                        self.frame = frame.copy()

                    if self.door_edge_roi:
                        x, y, w, h = self.door_edge_roi

                        x = max(0, min(x, frame.shape[1] - 10))
                        y = max(0, min(y, frame.shape[0] - 10))
                        w = max(10, min(w, frame.shape[1] - x))
                        h = max(10, min(h, frame.shape[0] - y))
                        roi_frame = frame[y:y+h, x:x+w]
                    else:
                        roi_frame = frame

                    # Detect door movement
                    door_opened = self.detect_door_opening(roi_frame)
                    
                    if door_opened:
                        self.trigger_alt_tab()
                        
                except Exception as e:
                    error_msg = f"❌ Error in detection loop: {str(e)}"
                    print(error_msg)
                    if self.control_window:
                        self.control_window.log_message(error_msg)
                    time.sleep(0.1)

            cap.release()
            
        except Exception as e:
            error_msg = f"❌ Fatal error in detector thread: {str(e)}"
            print(error_msg)
            if self.control_window:
                self.control_window.log_message(error_msg)

    def detect_door_opening(self, frame):
        # Detect door opening using multiple methods with noise filtering
        try:
            # Apply noise reduction
            frame_denoised = cv2.bilateralFilter(frame, 5, 50, 50)
            
            # Method 1: Background subtraction
            fg_mask = self.bg_subtractor.apply(frame_denoised)
            
            # Noise reduction on mask
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
            fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, kernel)
            fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_CLOSE, kernel)
            
            # Method 2: Edge detection for door frame
            gray = cv2.cvtColor(frame_denoised, cv2.COLOR_BGR2GRAY)
            edges = cv2.Canny(gray, 50, 150)
            
            # Calculate motion intensity
            motion_pixels = cv2.countNonZero(fg_mask)
            total_pixels = frame.shape[0] * frame.shape[1]
            motion_intensity = motion_pixels / total_pixels
            
            # Store motion values for noise analysis
            self.motion_values.append(motion_intensity)
            
            # Establish baseline noise level
            if len(self.noise_samples) < 30:  # Collect 30 samples for baseline
                self.noise_samples.append(motion_intensity)
                if len(self.noise_samples) == 30:
                    self.baseline_noise = np.mean(self.noise_samples) + 2 * np.std(self.noise_samples)
                    # Ensure baseline noise is never zero to avoid division issues
                    if self.baseline_noise == 0:
                        self.baseline_noise = 0.001  # Minimum threshold
                    message = f"📊 Baseline noise level established: {self.baseline_noise:.6f}"
                    print(message)
                    if self.control_window:
                        self.control_window.log_message(message)
                return False  # Don't trigger during calibration
            
            # Safety check for baseline noise
            if self.baseline_noise == 0:
                self.baseline_noise = 0.001  # Prevent division by zero
            
            # Adaptive threshold based on baseline noise and sensitivity
            # Sensitivity now acts as a multiplier: lower = more sensitive
            sensitivity_multiplier = max(0.1, self.sensitivity / 100)  # Minimum 0.1 to prevent zero threshold
            dynamic_threshold = self.baseline_noise * sensitivity_multiplier
            
            # Check for motion significantly above baseline
            has_significant_motion = motion_intensity > dynamic_threshold
            
            # Add to motion history for debouncing
            self.motion_history.append(has_significant_motion)
            
            # Detect sudden motion spike - need sustained motion
            if len(self.motion_history) >= 5:
                recent_motion_count = sum(list(self.motion_history)[-5:])
                sustained_motion = recent_motion_count >= 3  # Motion in 3 of last 5 frames
            else:
                sustained_motion = has_significant_motion
            
            # Additional check: significant motion change (sudden spike)
            if len(self.motion_values) >= 6:
                recent_avg = np.mean(list(self.motion_values)[-3:])
                previous_avg = np.mean(list(self.motion_values)[-6:-3])
                motion_spike = recent_avg > previous_avg * 2  # 2x increase
            elif len(self.motion_values) >= 3:
                recent_avg = np.mean(list(self.motion_values)[-3:])
                motion_spike = recent_avg > self.baseline_noise * 3  # Fallback comparison
            else:
                motion_spike = False
            
            # Vertical line detection (door edge)
            vertical_edges = self.detect_vertical_changes(edges)
            
            # Final decision:
            # Option 1: Strong sustained motion alone
            strong_motion = sustained_motion and motion_intensity > dynamic_threshold * 1.5
            
            # Option 2: Motion spike with some sustained activity  
            spike_detection = motion_spike and recent_motion_count >= 2 if len(self.motion_history) >= 5 else motion_spike
            
            # Option 3: Vertical edge changes (door frame)
            edge_detection = vertical_edges and has_significant_motion
            
            door_detected = strong_motion or spike_detection or edge_detection
            
            # Debug info, always show during calibration and when motion detected
            if self.debug_enabled and (len(self.noise_samples) <= 30 or motion_intensity > dynamic_threshold):
                debug_msg = f"Motion: {motion_intensity:.6f}, Threshold: {dynamic_threshold:.6f}, Sustained: {sustained_motion}, Spike: {motion_spike}, Vertical: {vertical_edges}"
                print(debug_msg)
                if self.control_window:
                    self.control_window.log_message(debug_msg)
            
            return door_detected
            
        except Exception as e:
            error_msg = f"❌ Error in door detection: {str(e)}"
            print(error_msg)
            if self.control_window:
                self.control_window.log_message(error_msg)
            return False  # Fail safe

    def detect_vertical_changes(self, edges):
        """
        Detect vertical line changes that indicate door movement
        """
        # Look for strong vertical lines
        kernel = np.array([[1], [1], [1], [1], [1]])  # Vertical kernel
        vertical_lines = cv2.filter2D(edges, -1, kernel)
        
        vertical_intensity = cv2.countNonZero(vertical_lines)
        frame_area = edges.shape[0] * edges.shape[1]
        
        return vertical_intensity / frame_area > 0.01  # Threshold for door edge

    def trigger_alt_tab(self):
        # Emergency alt-tab
        current_time = time.time()
        if current_time - self.last_action_time > self.cooldown_period:
            message = "🚨 DOOR DETECTED! Emergency Alt-Tab activated! 🚨"
            print(message)
            if self.control_window:
                self.control_window.log_message(message)
                
            try:
                pyautogui.hotkey('alt', 'tab')
                self.last_action_time = current_time
                
                # Optional: Add a brief pause to ensure the switch completes
                # time.sleep(0.1)
                
            except Exception as e:
                error_msg = f"Alt-tab failed: {e}"
                print(error_msg)
                if self.control_window:
                    self.control_window.log_message(error_msg)

    def get_frame(self):
        with self.lock:
            return self.frame.copy() if self.frame is not None else None

def main():
    print("🚀 Starting Emergency Alt-Tab Door Detector with Control Window...")
    
    app = QApplication(sys.argv)
    
    control_window = DoorDetectorControlWindow()
    
    initial_roi = tuple(control_window.current_settings['roi'])
    initial_sensitivity = control_window.current_settings['sensitivity']
    initial_cooldown = control_window.current_settings['cooldown']
    
    print(f"📁 Using saved settings: sensitivity={initial_sensitivity}, roi={initial_roi}, cooldown={initial_cooldown}")
    
    detector = EmergencyAltTabDetector(
        cooldown_period=initial_cooldown,
        door_edge_roi=initial_roi,
        sensitivity=initial_sensitivity
    )
    
    detector.set_control_window(control_window)
    control_window.show()
    
    detector.start()
    
    def update_opencv():
        try:
            frame = detector.get_frame()
            if frame is not None:
                # Visualize the detection area
                if detector.door_edge_roi:
                    x, y, w, h = detector.door_edge_roi
                    # Bounds checking (for eerrors mitigation)
                    x = max(0, min(x, frame.shape[1] - 10))
                    y = max(0, min(y, frame.shape[0] - 10))
                    w = max(10, min(w, frame.shape[1] - x))
                    h = max(10, min(h, frame.shape[0] - y))
                    
                    cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
                    cv2.putText(frame, 'Door Edge Zone', (x, y-10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

                # Status display
                status = "🛡️ PROTECTED - Alt-Tab Ready"
                cv2.putText(frame, status, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

                cv2.imshow('Emergency Alt-Tab Detector', frame)

            # Check for quit
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                detector.stop()
                cv2.destroyAllWindows()
                app.quit()
                
        except Exception as e:
            error_msg = f"❌ Error in OpenCV update: {str(e)}"
            print(error_msg)
            if control_window:
                control_window.log_message(error_msg)

    # Qt Timer to handle OpenCV updates
    opencv_timer = QTimer()
    opencv_timer.timeout.connect(update_opencv)
    opencv_timer.start(30)  # 30ms = ~33 FPS
    
    print("✨ Detector running! Use control window to adjust settings.")
    print("🎯 Press 'q' in video window to quit")
    
    try:
        sys.exit(app.exec_())
    except KeyboardInterrupt:
        print("\n🛑 Shutting down detector...")
    finally:
        detector.stop()
        cv2.destroyAllWindows()
        print("👋 Emergency Alt-Tab Detector stopped. Stay safe out there!")

if __name__ == "__main__":
    main()