import paho.mqtt.client as mqtt
import sqlite3
from datetime import datetime
import json

# MQTT Broker bilgileri
MQTT_BROKER = "test.mosquitto.org"  # Ücretsiz MQTT Broker
MQTT_PORT = 1883
MQTT_TOPIC = "iot/sensor"

# SQLite veritabanı bağlantısı
conn = sqlite3.connect("iot_data.db", check_same_thread=False)
cursor = conn.cursor()

def on_connect(client, userdata, flags, rc):
    """MQTT broker'a bağlandığında çalışır."""
    print("Bağlandı! Kod:", rc)
    client.subscribe(MQTT_TOPIC)

def on_message(client, userdata, msg):
    """MQTT'den mesaj alındığında çalışır."""
    print(f"Gelen Veri: {msg.topic} - {msg.payload.decode()}")

    # Gelen veriyi işle (JSON formatında olduğunu varsayalım)
    try:
        data = json.loads(msg.payload.decode())
        timestamp = datetime.now().isoformat()
        temperature = data.get("temperature")
        humidity = data.get("humidity")

        # Veriyi veritabanına ekle
        if temperature is not None and humidity is not None:
            cursor.execute("""
            INSERT INTO sensor_data (timestamp, temperature, humidity)
            VALUES (?, ?, ?)
            """, (timestamp, temperature, humidity))
            conn.commit()
            print("Veri başarıyla veritabanına kaydedildi.")
        else:
            print("Hata: Geçersiz sıcaklık veya nem değeri.")
    except json.JSONDecodeError:
        print("Hata: Geçersiz JSON formatı")
    except Exception as e:
        print(f"Hata: {e}")

# MQTT istemcisini oluştur
client = mqtt.Client()
client.on_connect = on_connect
client.on_message = on_message

# Broker'a bağlan
client.connect(MQTT_BROKER, MQTT_PORT, 60)

# Arka planda dinlemeye başla
client.loop_start()

# Uygulama kapatıldığında veritabanı bağlantısını kapat
def shutdown():
    conn.close()
    print("Veritabanı bağlantısı kapatıldı.")

# Uygulama kapatıldığında shutdown fonksiyonunu çağır
import atexit
atexit.register(shutdown)