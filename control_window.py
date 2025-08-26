import sys
import time
import json
import os
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, 
                            QSlider, QLabel, QSpinBox, QPushButton, QGroupBox,
                            QCheckBox, QTextEdit, QGridLayout)
from PyQt5.QtCore import Qt, QTimer, pyqtSignal
from PyQt5.QtGui import QFont

class DoorDetectorControlWindow(QWidget):
    settings_changed = pyqtSignal(dict)
    
    def __init__(self, detector=None):
        super().__init__()
        self.detector = detector
        self.settings_file = "detector_settings.json"
        
        self.load_settings()
        
        self.init_ui()
        self.setup_timer()

        self.apply_current_settings()
        
    def init_ui(self):
        self.setWindowTitle('🚨 Emergency Alt-Tab Controller')
        self.setGeometry(100, 100, 800, 900)
        self.setStyleSheet("""
            QWidget { background-color: #2b2b2b; color: #ffffff; }
            QGroupBox { 
                font-weight: bold; 
                border: 2px solid #555555;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px 0 5px; }
            QSlider::groove:horizontal { 
                border: 1px solid #999999; height: 8px; background: #555555; 
                margin: 2px 0; border-radius: 4px;
            }
            QSlider::handle:horizontal { 
                background: #00aa00; border: 1px solid #5c5c5c; 
                width: 18px; margin: -2px 0; border-radius: 9px;
            }
            QPushButton { 
                background-color: #4CAF50; color: white; 
                border: none; padding: 8px; border-radius: 4px; font-weight: bold;
            }
            QPushButton:hover { background-color: #45a049; }
            QPushButton:pressed { background-color: #3d8b40; }
            QSpinBox { background-color: #555555; border: 1px solid #777777; padding: 2px; }
        """)
        
        layout = QVBoxLayout()
        
        # Title
        title = QLabel("🚨 Emergency Alt-Tab Detector Control")
        title.setAlignment(Qt.AlignCenter)
        title.setFont(QFont("Arial", 14, QFont.Bold))
        layout.addWidget(title)
        
        # Sensitivity Control
        sens_group = QGroupBox("🎯 Detection Sensitivity")
        sens_layout = QVBoxLayout()
        
        self.sensitivity_slider = QSlider(Qt.Horizontal)
        self.sensitivity_slider.setMinimum(5)
        self.sensitivity_slider.setMaximum(200)
        self.sensitivity_slider.setValue(self.current_settings.get('sensitivity', 80))
        self.sensitivity_slider.valueChanged.connect(self.on_sensitivity_changed)
        
        self.sensitivity_label = QLabel("Sensitivity: 80 (Lower = More Sensitive)")
        sens_layout.addWidget(self.sensitivity_label)
        sens_layout.addWidget(self.sensitivity_slider)
        
        sens_group.setLayout(sens_layout)
        layout.addWidget(sens_group)
        
        # ROI Controls
        roi_group = QGroupBox("🎯 Detection Zone (ROI)")
        roi_layout = QGridLayout()
        
        # ROI X
        roi_layout.addWidget(QLabel("X Position:"), 0, 0)
        self.roi_x_spin = QSpinBox()
        self.roi_x_spin.setRange(0, 640)
        self.roi_x_spin.setValue(self.current_settings.get('roi', [180, 10, 40, 240])[0])
        self.roi_x_spin.valueChanged.connect(self.on_roi_changed)
        roi_layout.addWidget(self.roi_x_spin, 0, 1)
        
        # ROI Y  
        roi_layout.addWidget(QLabel("Y Position:"), 0, 2)
        self.roi_y_spin = QSpinBox()
        self.roi_y_spin.setRange(0, 480)
        self.roi_y_spin.setValue(self.current_settings.get('roi', [180, 10, 40, 240])[1])
        self.roi_y_spin.valueChanged.connect(self.on_roi_changed)
        roi_layout.addWidget(self.roi_y_spin, 0, 3)
        
        # ROI Width
        roi_layout.addWidget(QLabel("Width:"), 1, 0)
        self.roi_w_spin = QSpinBox()
        self.roi_w_spin.setRange(10, 300)
        self.roi_w_spin.setValue(self.current_settings.get('roi', [180, 10, 40, 240])[2])
        self.roi_w_spin.valueChanged.connect(self.on_roi_changed)
        roi_layout.addWidget(self.roi_w_spin, 1, 1)
        
        # ROI Height
        roi_layout.addWidget(QLabel("Height:"), 1, 2)
        self.roi_h_spin = QSpinBox()
        self.roi_h_spin.setRange(10, 400)
        self.roi_h_spin.setValue(self.current_settings.get('roi', [180, 10, 40, 240])[3])
        self.roi_h_spin.valueChanged.connect(self.on_roi_changed)
        roi_layout.addWidget(self.roi_h_spin, 1, 3)
        
        roi_group.setLayout(roi_layout)
        layout.addWidget(roi_group)
        
        # Advanced Settings
        adv_group = QGroupBox("⚙️ Advanced Settings")
        adv_layout = QVBoxLayout()
        
        # Cooldown
        cooldown_layout = QHBoxLayout()
        cooldown_layout.addWidget(QLabel("Cooldown (seconds):"))
        self.cooldown_spin = QSpinBox()
        self.cooldown_spin.setRange(1, 30)
        self.cooldown_spin.setValue(self.current_settings.get('cooldown', 3))
        self.cooldown_spin.valueChanged.connect(self.on_settings_changed)
        cooldown_layout.addWidget(self.cooldown_spin)
        adv_layout.addLayout(cooldown_layout)
        
        # Debug Mode
        self.debug_checkbox = QCheckBox("Enable Debug Output")
        self.debug_checkbox.setChecked(self.current_settings.get('debug', True))
        self.debug_checkbox.stateChanged.connect(self.on_settings_changed)
        adv_layout.addWidget(self.debug_checkbox)
        
        adv_group.setLayout(adv_layout)
        layout.addWidget(adv_group)
        
        # Control Buttons
        button_layout = QHBoxLayout()
        
        self.reset_button = QPushButton("🔄 Reset to Defaults")
        self.reset_button.clicked.connect(self.reset_to_defaults)
        button_layout.addWidget(self.reset_button)
        
        self.test_button = QPushButton("🧪 Test Alt-Tab")
        self.test_button.clicked.connect(self.test_alt_tab)
        button_layout.addWidget(self.test_button)
        
        layout.addLayout(button_layout)
        
        # Status Display
        status_group = QGroupBox("📊 Live Status")
        status_layout = QVBoxLayout()
        
        self.status_text = QTextEdit()
        self.status_text.setMaximumHeight(600)
        self.status_text.setReadOnly(True)
        status_layout.addWidget(self.status_text)
        
        status_group.setLayout(status_layout)
        layout.addWidget(status_group)
        
        self.setLayout(layout)
        
    def setup_timer(self):
        self.update_timer = QTimer()
        self.update_timer.timeout.connect(self.update_status)
        self.update_timer.start(500)  # Update every 500ms
        
    def load_settings(self):
        """Load settings from file"""
        default_settings = {
            'sensitivity': 80,
            'roi': [180, 10, 40, 240],
            'cooldown': 3,
            'debug': True
        }
        
        try:
            if os.path.exists(self.settings_file):
                with open(self.settings_file, 'r') as f:
                    loaded_settings = json.load(f)
                    # Merge with defaults to ensure all keys exist
                    self.current_settings = {**default_settings, **loaded_settings}
                    print(f"📁 Loaded settings: {self.current_settings}")
            else:
                self.current_settings = default_settings
                print("📁 Using default settings")
        except Exception as e:
            print(f"❌ Error loading settings: {e}")
            self.current_settings = default_settings
    
    def save_settings(self):
        """Save current settings to file"""
        try:
            settings_to_save = {
                'sensitivity': self.sensitivity_slider.value(),
                'roi': [self.roi_x_spin.value(), self.roi_y_spin.value(), self.roi_w_spin.value(), self.roi_h_spin.value()],
                'cooldown': self.cooldown_spin.value(),
                'debug': self.debug_checkbox.isChecked()
            }
            
            with open(self.settings_file, 'w') as f:
                json.dump(settings_to_save, f, indent=2)
            print(f"💾 Settings saved: {settings_to_save}")
            
        except Exception as e:
            print(f"❌ Error saving settings: {e}")
    
    def apply_current_settings(self):
        """Apply current settings to detector if connected"""
        if self.detector:
            self.detector.sensitivity = self.current_settings['sensitivity']
            self.detector.door_edge_roi = tuple(self.current_settings['roi'])
            self.detector.cooldown_period = self.current_settings['cooldown']
            self.detector.debug_enabled = self.current_settings['debug']
        
    def on_sensitivity_changed(self):
        value = self.sensitivity_slider.value()
        self.sensitivity_label.setText(f"Sensitivity: {value} (Lower = More Sensitive)")
        if self.detector:
            self.detector.sensitivity = value
        self.emit_settings()
        self.save_settings()
        
    def on_roi_changed(self):
        if self.detector:
            new_roi = (
                self.roi_x_spin.value(),
                self.roi_y_spin.value(), 
                self.roi_w_spin.value(),
                self.roi_h_spin.value()
            )
            self.detector.door_edge_roi = new_roi
        self.emit_settings()
        self.save_settings()
        
    def on_settings_changed(self):
        if self.detector:
            self.detector.cooldown_period = self.cooldown_spin.value()
            self.detector.debug_enabled = self.debug_checkbox.isChecked()
        self.emit_settings()
        self.save_settings()
        
    def emit_settings(self):
        settings = {
            'sensitivity': self.sensitivity_slider.value(),
            'roi': (self.roi_x_spin.value(), self.roi_y_spin.value(), self.roi_w_spin.value(), self.roi_h_spin.value()),
            'cooldown': self.cooldown_spin.value(),
            'debug': self.debug_checkbox.isChecked()
        }
        self.settings_changed.emit(settings)
        
    def reset_to_defaults(self):
        self.sensitivity_slider.setValue(80)
        self.roi_x_spin.setValue(180)
        self.roi_y_spin.setValue(10)
        self.roi_w_spin.setValue(40)
        self.roi_h_spin.setValue(240)
        self.cooldown_spin.setValue(3)
        self.debug_checkbox.setChecked(True)
        
    def test_alt_tab(self):
        if self.detector:
            self.detector.trigger_alt_tab()
        self.log_message("🧪 Manual Alt-Tab test triggered!")
        
    def update_status(self):
        if self.detector:
            current_roi = getattr(self.detector, 'door_edge_roi', 'Not set')
            baseline_noise = getattr(self.detector, 'baseline_noise', 0)
            last_action = getattr(self.detector, 'last_action_time', 0)
            
            time_since_last = time.time() - last_action if last_action > 0 else float('inf')
            
            status_info = f"""
🎯 Current ROI: {current_roi}
📊 Baseline Noise: {baseline_noise:.6f}
⏱️ Time Since Last Action: {time_since_last:.1f}s
🔄 Cooldown Ready: {'✅ Yes' if time_since_last > self.detector.cooldown_period else '❌ No'}
            """
            
            if self.status_text.toPlainText() != status_info.strip():
                self.status_text.clear()
                self.status_text.append(status_info.strip())
                
    def log_message(self, message):
        """Add a timestamped message to status display"""
        timestamp = time.strftime("%H:%M:%S")
        self.status_text.append(f"[{timestamp}] {message}")
        
    def connect_detector(self, detector):
        """Connect to detector instance and apply saved settings"""
        self.detector = detector
        
        if detector:
            self.apply_current_settings()
            print(f"🔗 Detector connected with settings: sensitivity={detector.sensitivity}, roi={detector.door_edge_roi}")
            
        # Update UI labels
        self.sensitivity_label.setText(f"Sensitivity: {self.sensitivity_slider.value()} (Lower = More Sensitive)")

def main():
    """Standalone test of the control window"""
    app = QApplication(sys.argv)
    
    # dummy detector for testing
    class DummyDetector:
        def __init__(self):
            self.sensitivity = 50
            self.door_edge_roi = (180, 10, 40, 240)
            self.cooldown_period = 3
            self.baseline_noise = 0.001234
            self.last_action_time = time.time() - 10
            
        def trigger_alt_tab(self):
            print("🚨 Test Alt-Tab triggered!")
    
    dummy_detector = DummyDetector()
    
    window = DoorDetectorControlWindow(dummy_detector)
    window.show()
    
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()