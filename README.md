# ⚙️ IoT-Based Predictive Maintenance and Automated Protection System for DC Motor Brush Degradation

## 📌 Project Overview
This project is an Industrial IoT (IIoT) solution designed to estimate the health of a DC motor's carbon brushes in real-time. Because directly measuring physical brush length during motor operation is impractical, this system **indirectly infers brush degradation** by analyzing electrical and mechanical signatures (motor current, temperature, vibration, and RPM). 

The core controller (ESP32) processes sensor data locally for immediate safety actions (overcurrent tripping) and transmits telemetry to a cloud dashboard for remote monitoring. Currently, the system utilizes an **Isolation Forest** algorithm for anomaly detection. A roadmap is in place to integrate additional Machine Learning models for more precise Remaining Useful Life (RUL) prediction.

## ✨ Key Features
*   **Multi-Sensor Fusion:** Monitors Current (ACS712), Temperature (NTC 10k), Vibration (MPU6050), and Shaft Rotation (TCRT5000) to build a comprehensive health profile.
*   **Indirect Brush Wear Estimation:** Identifies abnormal electrical resistance and mechanical friction caused by worn brushes through trend analysis.
*   **Automated Safety Trip:** Automatically cuts power via a relay if the current exceeds a safe threshold (Default: 4.0A) to prevent catastrophic motor failure.
*   **Real-Time Telemetry:** Streams live sensor data over Wi-Fi using the MQTT protocol.
*   **Baseline Anomaly Detection:** Uses an Isolation Forest model to detect outliers in the sensor data, flagging early signs of degradation. *(More advanced models are in development).*
*   **Remote Control:** Allows users to turn the motor ON/OFF remotely via a web dashboard.

## 🛠️ Hardware Components
| Component | Description | Function |
| :--- | :--- | :--- |
| **ESP32 DevKit V1** | Microcontroller with Wi-Fi/BLE | Main Processing Unit |
| **RS775 DC Motor** | 12V High Torque Motor | Target Machine |
| **12V SMPS** | Power Supply | Powers the Motor |
| **Relay Module** | 5V, 10A (Songle) | Controls Motor ON/OFF & Safety Trips |
| **ACS712** | Hall-Effect Current Sensor | Monitors current draw (key indicator of brush resistance) |
| **MPU6050** | 6-Axis Accelerometer/Gyro | Monitors vibration (indicates mechanical friction) |
| **NTC 10k** | Thermistor | Monitors motor temperature (indicates electrical/mechanical strain) |
| **TCRT5000** | IR Reflectance Sensor | Counts shaft rotations (RPM drops as friction increases) |
| **Voltage Divider** | 0-25V to 0-5V Module | Monitors supply voltage |
| **Rocker Switch** | Manual Switch | Master power control for the motor |
| **Passive Components** | Resistors (10k, 20k), Capacitors (100µF, 0.1µF) | Filtering & Voltage Scaling |

## 🔌 Power Circuit Configuration

### High Current Path
> SMPS V+ ➔ Rocker Switch ➔ Relay COM ➔ Relay NO ➔ ACS712 (IP+) ➔ ACS712 (IP-) ➔ Motor(+) ➔ Motor(-) ➔ SMPS V-

*(Note: Ensure a common ground connection between the 12V SMPS, Relay Module, and ESP32 for accurate sensor readings).*

## 💻 Software & Libraries Used

### ESP32 (Arduino IDE)
*   `Wire.h` (For I2C communication with MPU6050)
*   `MPU6050.h` (For reading accelerometer/gyro data)
*   `PubSubClient.h` (For MQTT connectivity - optional)
*   `WiFi.h` (For internet connection)

### Data Analytics (Python)
*   `pandas`, `scikit-learn` (For ML model training and anomaly detection)
*   `paho-mqtt` (To subscribe to the ESP32 data feed)

## 🚀 Setup & Installation

1. **Hardware Assembly:** Follow the power path diagram to connect the high-current components. **Do not power the ESP32 from the 12V SMPS directly.**
2. **Flash the ESP32:**
   * Open the `main.ino` file in Arduino IDE.
   * Install the ESP32 board manager and required libraries.
   * Set `RELAY_ACTIVE_LOW = false` (or `true` depending on your relay).
   * Set `TRIP_CURRENT_A = 4.0`.
   * Upload the code to the ESP32.
3. **Serial Monitor Check:** 
   * Open the Serial Monitor at `115200` baud.
   * Verify that the ESP32 detects the MPU6050 at I2C address `0x68`.
   * Ensure the ACS712 reads approximately `1.65V` (0 Amps) when the motor is OFF.
4. **First Run:**
   * Plug in the SMPS and turn the rocker switch ON.
   * Trigger the relay via Serial command or Dashboard.
   * Observe the current, temp, and RPM readings.

## 🧠 How It Works (Algorithm)
1. **Data Acquisition:** The ESP32 continuously samples all sensors. 
2. **RPM Calculation:** A hardware interrupt counts TCRT5000 pulses to calculate the RPM.
3. **Signature Analysis:** The system maps analog values to real-world units (Amps, Celsius). As carbon brushes wear down, the contact resistance increases (raising current draw), friction increases (raising vibration and temperature), and efficiency drops (lowering RPM).
4. **Safety Trip:** If `Current > 4.0A`, the system immediately triggers the relay to **OFF** (Fault state) to protect the motor.
5. **Telemetry & ML Processing:** Data is published via MQTT to a broker every 1 second. A Python backend subscribes to this data. **Currently, an Isolation Forest model runs to detect anomalous patterns** (e.g., sudden spikes in vibration or current). 

## 🔮 Future Scope & Upcoming Updates
*   **Advanced ML Integration:** The current **Isolation Forest** model is an unsupervised baseline that identifies anomalies but lacks predictive precision. We are actively working on updating the system to include:
    *   **Random Forest / XGBoost:** To classify specific stages of brush wear (Healthy, Warning, Critical) using labeled time-series data.
    *   **LSTM (Long Short-Term Memory):** A deep learning approach to predict the exact Remaining Useful Life (RUL) of the brushes based on historical degradation trends.
*   **Web Dashboard Refinement:** Transitioning to a dedicated frontend for better visualization of live telemetry and ML predictions.

## ⚠️ Safety Warning
*   **High Current:** This project involves a 12V SMPS and a high-torque DC motor capable of drawing significant current. Ensure all high-current wires are rated for the load and properly insulated.
*   **Isolation:** Always power the ESP32 via a separate USB connection (or an isolated buck converter) to prevent electrical noise and brownouts during motor startup.
