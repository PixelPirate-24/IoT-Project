#include <WiFi.h>
#include <PubSubClient.h>
#include <Wire.h>

#define TEMP_SENSOR 1 

// ===================== USER SETTINGS =====================
const char* WIFI_SSID = "74.71°N_237.02°E";        
const char* WIFI_PASS = "9727758198";
const char* MQTT_HOST = "10.208.36.94";          
const int   MQTT_PORT = 1883;

const int PIN_ACS = 34;        
const int PIN_VOLT = 35;       
const int PIN_RPM = 27;        
const int PIN_NTC = 36;        
const int PIN_RELAY = 23;      
const int PIN_SDA = 21, PIN_SCL = 22;                       

// Calibration
const float ACS_DIV_GAIN = 1.5f;        
const float ACS_SENS_V_PER_A = 0.185f;  
const float VOLT_RATIO = 5.0f;          
const float PULSES_PER_REV = 1.0f;      
const bool  RELAY_ACTIVE_LOW = false;   

// NTC Settings (FIXED FOR YOUR 10K RESISTOR AND 10K NTC)
const float NTC_R_FIXED = 22000.0f;    // 10k resistor on breadboard
const float NTC_R0 = 10000.0f;         // 10k NTC thermistor baseline
const float NTC_T0_C = 25.0f;
const float NTC_BETA = 3950.0f;        
const float NTC_VSUP = 3.3f;           

// Protection limits
const float TRIP_CURRENT_A = 8.0f;     // Trips if current > 8A
const float TRIP_TEMP_C = 150.0f;      // Set high so it doesn't false trip
const unsigned long TRIP_GRACE_MS = 3000;    
// =========================================================

WiFiClient wifiClient;
PubSubClient mqtt(wifiClient);

volatile uint32_t pulseCount = 0;
volatile uint32_t lastPulseUs = 0;
bool relayOn = false;
unsigned long relayOnAt = 0;
int overCount = 0;
float acsZeroV = 2.5f;
float lastTemp = 25.0f;
bool mpuOk = false;
unsigned long nextTickMs = 0, lastRpmMs = 0, lastMqttTry = 0;
const uint8_t MPU_ADDR = 0x68;
const unsigned long CURRENT_WINDOW_MS = 200;

void IRAM_ATTR onPulse() {
  uint32_t now = micros();
  if (now - lastPulseUs > 2000) {   
    pulseCount++;
    lastPulseUs = now;
  }
}

void publishStatus(const char* s) {
  if (!mqtt.connected()) return;
  char buf[96];
  snprintf(buf, sizeof(buf), "{\"status\":\"%s\",\"relay\":%d}", s, relayOn ? 1 : 0);
  mqtt.publish("motor/status", buf);
}

void setRelay(bool on) {
  bool level = on ? !RELAY_ACTIVE_LOW : RELAY_ACTIVE_LOW;
  digitalWrite(PIN_RELAY, level ? HIGH : LOW);
  relayOn = on;
  if (on) relayOnAt = millis();
  overCount = 0;
  publishStatus(on ? "relay_on" : "relay_off");
}

// ---------------- MPU6050 ----------------
void mpuInit() {
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(0x6B); Wire.write(0);          
  mpuOk = (Wire.endTransmission() == 0);
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(0x1A); Wire.write(3);          
  Wire.endTransmission();
}

bool mpuReadMag(float &mag) {
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(0x3B);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom((int)MPU_ADDR, 6) != 6) return false;
  int16_t ax = Wire.read() << 8; ax |= Wire.read();
  int16_t ay = Wire.read() << 8; ay |= Wire.read();
  int16_t az = Wire.read() << 8; az |= Wire.read();
  float fx = ax / 16384.0f, fy = ay / 16384.0f, fz = az / 16384.0f;   
  mag = sqrtf(fx * fx + fy * fy + fz * fz);
  return true;
}

// ---------------- Current ----------------
void sampleCurrent(float &cMean, float &cStd, float &cHf) {
  double sum = 0, sumsq = 0, sumd = 0;
  uint32_t n = 0;
  float prev = 0; bool havePrev = false;
  unsigned long t0 = millis();
  
  while (millis() - t0 < CURRENT_WINDOW_MS) {
    float vpin = analogReadMilliVolts(PIN_ACS) / 1000.0f;
    
    // Reads positive current
    float i = -((vpin * ACS_DIV_GAIN - acsZeroV) / ACS_SENS_V_PER_A);
    
    sum += i; sumsq += (double)i * i;
    if (havePrev) { double d = i - prev; sumd += d * d; }
    prev = i; havePrev = true; n++;
    delay(1); 
  }
  
  if (n < 2) { cMean = cStd = cHf = 0; return; }
  double mean = sum / n;
  double var = sumsq / n - mean * mean;
  cMean = (float)mean;
  cStd = (float)sqrt(var > 0 ? var : 0);
  cHf = (float)sqrt(sumd / (n - 1));          
}

// ---------------- Vibration ----------------
float sampleVib() {
  if (!mpuOk) return 0.0f;
  double vsum = 0, vsumsq = 0;
  uint32_t vn = 0;
  for (int k = 0; k < 20; k++) {
    float m;
    if (mpuReadMag(m)) { 
      vsum += m; vsumsq += (double)m * m; vn++; 
    }
    delay(2); 
  }
  if (vn > 1) {
    double vm = vsum / vn;
    double vv = vsumsq / vn - vm * vm;
    return (float)sqrt(vv > 0 ? vv : 0);       
  }
  return 0.0f;
}

// ---------------- Voltage, Temperature, RPM ----------------
float readVoltage() {
  uint32_t acc = 0;
  for (int i = 0; i < 32; i++) acc += analogReadMilliVolts(PIN_VOLT);
  return (acc / 32.0f) / 1000.0f * VOLT_RATIO;
}

float readTemp() {
  uint32_t acc = 0;
  for (int i = 0; i < 32; i++) acc += analogReadMilliVolts(PIN_NTC);
  float v = (acc / 32.0f) / 1000.0f;
  if (v > 0.02f && v < NTC_VSUP - 0.02f) {
    float rntc = NTC_R_FIXED * v / (NTC_VSUP - v);                                   
    float tK = 1.0f / (1.0f / (NTC_T0_C + 273.15f) + logf(rntc / NTC_R0) / NTC_BETA); 
    float t = tK - 273.15f;
    // Safety cap: if wiring is wrong, don't report crazy temps
    if (t > 0 && t < 100) lastTemp = t;
  }
  return lastTemp;
}

// float readRpm(unsigned long dtMs) {
//   noInterrupts();
//   uint32_t n = pulseCount; pulseCount = 0;
//   interrupts();
//   return dtMs > 0 ? n * 60000.0f / (dtMs * PULSES_PER_REV) : 0;
// }

// ---------------- Network ----------------
void onMsg(char* topic, byte* payload, unsigned int len) {
  String s;
  for (unsigned int i = 0; i < len; i++) s += (char)payload[i];
  s.trim(); s.toLowerCase();
  if (String(topic) == "motor/cmd") {
    if (s == "on") setRelay(true);
    else if (s == "off") setRelay(false);
  }
}

void ensureConnections() {
  if (WiFi.status() != WL_CONNECTED) return;          
  if (!mqtt.connected() && millis() - lastMqttTry > 5000) {
    lastMqttTry = millis();
    if (mqtt.connect("esp32-motor")) {
      mqtt.subscribe("motor/cmd");
      publishStatus("online");
    }
  }
}

void handleSerial() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == 'o') setRelay(true);
    if (c == 'f') setRelay(false);
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_RELAY, OUTPUT);
  setRelay(false);                                    
  
  analogSetAttenuation(ADC_11db);
  
  pinMode(PIN_RPM, INPUT);
  attachInterrupt(digitalPinToInterrupt(PIN_RPM), onPulse, RISING);
  
  Wire.begin(PIN_SDA, PIN_SCL);
  Wire.setClock(400000);
  Wire.setTimeOut(100); 
  
  mpuInit();
  if (!mpuOk) Serial.println("CRITICAL ERROR: MPU6050 not found! Check wires.");
  else Serial.println("MPU6050 OK.");

  double acc = 0;
  for (int i = 0; i < 500; i++) { acc += analogReadMilliVolts(PIN_ACS) / 1000.0 * ACS_DIV_GAIN; delay(2); }
  acsZeroV = (float)(acc / 500.0);
  Serial.printf("ACS712 zero-current voltage: %.3f V\n", acsZeroV);

  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  wifiClient.setTimeout(2);                           
  mqtt.setServer(MQTT_HOST, MQTT_PORT);
  mqtt.setCallback(onMsg);
  mqtt.setBufferSize(512);
  lastRpmMs = millis();
  nextTickMs = millis() + 1000;
}

void loop() {
  handleSerial();
  ensureConnections();
  mqtt.loop();
  
  unsigned long now = millis();
  if (now < nextTickMs) return;                       
  nextTickMs = now + 1000;

  float cMean, cStd, cHf, vRms;
  sampleCurrent(cMean, cStd, cHf);
  vRms = sampleVib();
  
  float volt = readVoltage();
  float temp = readTemp();
  unsigned long t = millis();
  float rpm = readRpm(t - lastRpmMs);
  lastRpmMs = t;

  // Protection trip: ONLY CURRENT NOW (Temp disabled to stop false trips)
  if (relayOn && millis() - relayOnAt > TRIP_GRACE_MS) {
    if (fabsf(cMean) > TRIP_CURRENT_A) { // Removed || temp > TRIP_TEMP_C
      if (++overCount >= 2) { setRelay(false); publishStatus("tripped"); Serial.println("TRIPPED"); }
    } else overCount = 0;
  }

  char payload[256];
  snprintf(payload, sizeof(payload),
    "{\"current_mean\":%.3f,\"current_std\":%.4f,\"current_hf\":%.4f,\"vib_rms\":%.4f,"
    "\"temp_c\":%.2f,\"volt\":%.2f}",
    cMean, cStd, cHf, vRms, temp, volt);
    
  Serial.println(payload);
  if (mqtt.connected()) mqtt.publish("motor/features", payload);
}