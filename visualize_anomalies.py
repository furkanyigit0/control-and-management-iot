import sqlite3
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# Veritabanına bağlan
conn = sqlite3.connect("iot_data.db")
cursor = conn.cursor()

# Verileri bir DataFrame'e yükle
query = "SELECT timestamp, temperature, humidity FROM sensor_data"
data = pd.read_sql_query(query, conn)

# Veritabanı bağlantısını kapat
conn.close()

# Sıcaklık ve nem için ortalama ve standart sapma hesapla
temperature_mean = data["temperature"].mean()
temperature_std = data["temperature"].std()

humidity_mean = data["humidity"].mean()
humidity_std = data["humidity"].std()

# Anomali eşik değerleri (örneğin, 2 standart sapma)
threshold = 2

# Anomalileri tespit et
data["temperature_anomaly"] = np.abs(data["temperature"] - temperature_mean) > threshold * temperature_std
data["humidity_anomaly"] = np.abs(data["humidity"] - humidity_mean) > threshold * humidity_std

# Anomalileri göster
anomalies = data[data["temperature_anomaly"] | data["humidity_anomaly"]]
print("Tespit Edilen Anomaliler:")
print(anomalies)

# Sıcaklık verilerini görselleştir
plt.figure(figsize=(10, 5))
plt.plot(data["timestamp"], data["temperature"], label="Sıcaklık")
plt.scatter(anomalies["timestamp"], anomalies["temperature"], color="red", label="Anomaliler (Sıcaklık)")
plt.xlabel("Zaman")
plt.ylabel("Sıcaklık (°C)")
plt.title("Sıcaklık Verileri ve Anomaliler")
plt.legend()
plt.xticks(rotation=45)
plt.tight_layout()
plt.show()

# Nem verilerini görselleştir
plt.figure(figsize=(10, 5))
plt.plot(data["timestamp"], data["humidity"], label="Nem")
plt.scatter(anomalies["timestamp"], anomalies["humidity"], color="red", label="Anomaliler (Nem)")
plt.xlabel("Zaman")
plt.ylabel("Nem (%)")
plt.title("Nem Verileri ve Anomaliler")
plt.legend()
plt.xticks(rotation=45)
plt.tight_layout()
plt.show()