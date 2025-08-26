# Emergency Alt-Tab

Emergency Alt-Tab is a **Python privacy tool** that detects when your door opens (via webcam motion detection) and instantly performs an **Alt+Tab** to hide your screen.

It’s lightweight, customizable, and gives you **real-time control** over sensitivity, detection zones, and behavior.

---

## ✨ Features

-   🚪 **Door Detection** → Automatically alt-tabs when motion is detected in the chosen region.
-   🎥 **Camera Feed Window** → Live preview with detection overlay.
-   🎛 **Controller Window** → Adjust settings in real time:
    -   **Detection Sensitivity** (default: 80)
    -   **Detection Zone (ROI)** selection
    -   **Advanced Settings**
        -   Cooldown after each Alt+Tab
        -   Debug output (checkbox)
    -   **Buttons** → Reset to default, Test Alt+Tab
    -   **Live Status** → Info and debug messages about current state
-   ⚡ Runs quietly in the background for peace of mind.

---

## 🛠️ Planned Enhancements

-   🔄 Choose **from which window** and **to which window** the program should switch.
-   🚫 Do not switch if you already alt-tabbed **from**/**to** the chosen window.

---

## 📂 Folder Structure

```yaml
.
├── main.py                 # Entry point - launches camera feed & controller
├── control_window.py       # Controller window logic (PyQt5)
├── detector_settings.json  # Persistent settings (sensitivity, ROI, etc.)
├── requirements.txt        # Python dependencies
```

---

## 🚀 Installation

1. Clone this repository:

    ```bash
    git clone https://github.com/Bartifle/door_tab.git
    cd emergency-alt-tab
    ```

2. (Recommended) Create and activate a virtual environment:

-   On Linux/macOS:

    ```bash
    python -m venv venv
    source venv/bin/activate
    ```

-   On Windows:

    ```bash
    python -m venv venv
    venv\Scripts\activate
    ```

3. Install dependencies:

    ```bash
    pip install -r requirements.txt
    ```

---

## ▶️ Usage

Run the app:

```bash
python main.py
```

-   The **Camera Feed window** shows live detection.
-   The **Controller window** lets you tweak sensitivity, ROI, cooldown, and more in real time.

### Default Behavior

-   **Detection Sensitivity** starts at **80**.
-   **ROI** can be adjusted from the controller.
-   **Advanced**:
    -   **Cooldown** prevents rapid re-triggering after each Alt+Tab.
    -   **Debug output** can be toggled via checkbox.
-   **Buttons**:
    -   **Reset to default** restores default settings.
    -   **Test Alt+Tab** immediately triggers a switch to verify setup.
-   **Live Status** displays current mode, last trigger time, and debug info.

---

## ⚙️ Requirements

See `requirements.txt`:

    opencv-python
    pyautogui
    numpy
    PyQt5

> Note: Alt+Tab behavior may vary by OS and desktop environment. PyAutoGUI requires appropriate permissions on macOS (Accessibility).

---

## 💾 Configuration

Runtime settings are saved to `detector_settings.json` so your sensitivity, ROI, cooldown, and debug preferences persist between sessions.

---

## 📜 License

MIT License – free to use, modify, and share.
