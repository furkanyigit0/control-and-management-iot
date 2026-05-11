from fastapi import FastAPI, Query
import sqlite3
from datetime import datetime
import random
import pandas as pd
import matplotlib.pyplot as plt
from fastapi.responses import FileResponse

app = FastAPI()

# Veritabanı bağlantısı
conn = sqlite3.connect("iot_data.db", check_same_thread=False)
cursor = conn.cursor()

# Sensör verisi tablosunu oluştur (eğer yoksa)
cursor.execute("""
CREATE TABLE IF NOT EXISTS sensor_data (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT,
    temperature REAL,
    humidity REAL
)
""")
conn.commit()

@app.get("/sensor")
def get_sensor_data():
    """Rastgele IoT verisi üretir ve veritabanına kaydeder."""
    temperature = round(random.uniform(20, 30), 2)  # 20-30 derece arası sıcaklık
    humidity = round(random.uniform(40, 60), 2)    # %40-60 arası nem
    timestamp = datetime.now().isoformat()

    # Veriyi veritabanına ekle
    cursor.execute("""
    INSERT INTO sensor_data (timestamp, temperature, humidity)
    VALUES (?, ?, ?)
    """, (timestamp, temperature, humidity))
    conn.commit()

    return {"timestamp": timestamp, "temperature": temperature, "humidity": humidity}

@app.get("/data")
def get_all_data():
    """Tüm sensör verilerini döndürür."""
    cursor.execute("SELECT * FROM sensor_data")
    data = cursor.fetchall()
    return {"data": data}

@app.get("/latest_data")
def get_latest_data():
    """En son eklenen veriyi getir."""
    cursor.execute("SELECT * FROM sensor_data ORDER BY timestamp DESC LIMIT 1")
    data = cursor.fetchone()
    if data:
        return {
            "id": data[0],
            "timestamp": data[1],
            "temperature": data[2],
            "humidity": data[3]
        }
    else:
        return {"message": "Veri bulunamadı."}

@app.get("/filter_data")
def filter_data(start_time: str = Query(None, description="Başlangıç zamanı (ISO formatında)"),
               end_time: str = Query(None, description="Bitiş zamanı (ISO formatında)")):
    """Belirli bir zaman aralığındaki verileri getir."""
    query = "SELECT * FROM sensor_data"
    params = []
    
    if start_time and end_time:
        query += " WHERE timestamp BETWEEN ? AND ?"
        params.extend([start_time, end_time])
    elif start_time:
        query += " WHERE timestamp >= ?"
        params.append(start_time)
    elif end_time:
        query += " WHERE timestamp <= ?"
        params.append(end_time)
    
    cursor.execute(query, params)
    data = cursor.fetchall()
    return {"data": data}

@app.delete("/delete_data/{data_id}")
def delete_data(data_id: int):
    """Belirli bir veriyi sil."""
    cursor.execute("DELETE FROM sensor_data WHERE id = ?", (data_id,))
    conn.commit()
    return {"message": f"ID {data_id} verisi silindi."}

@app.put("/update_data/{data_id}")
def update_data(data_id: int, temperature: float, humidity: float):
    """Belirli bir veriyi güncelle."""
    cursor.execute("""
    UPDATE sensor_data
    SET temperature = ?, humidity = ?
    WHERE id = ?
    """, (temperature, humidity, data_id))
    conn.commit()
    return {"message": f"ID {data_id} verisi güncellendi."}

@app.get("/detect_anomalies")
def detect_anomalies():
    """Veritabanındaki verileri analiz eder ve anomalileri tespit eder."""
    import pandas as pd
    from sklearn.ensemble import IsolationForest

    # Verileri bir DataFrame'e yükle
    query = "SELECT timestamp, temperature, humidity FROM sensor_data"
    data = pd.read_sql_query(query, conn)

    # Isolation Forest modelini eğit
    model = IsolationForest(contamination=0.05)  # %5 anomali varsayalım
    data["anomaly"] = model.fit_predict(data[["temperature", "humidity"]])

    # Anomalileri işaretle (Isolation Forest, anomali olanları -1 olarak işaretler)
    data["anomaly"] = data["anomaly"].apply(lambda x: 1 if x == -1 else 0)

    # Anomalileri JSON formatında döndür
    anomalies = data[data["anomaly"] == 1].to_dict(orient="records")
    return {"anomalies": anomalies}

@app.get("/plot_data")
def plot_data():
    """Sıcaklık ve nem verilerini grafik olarak gösterir ve tarayıcıda açar."""
    try:
        # Veritabanından verileri çek
        query = "SELECT timestamp, temperature, humidity FROM sensor_data"
        data = pd.read_sql_query(query, conn)

        # Grafik oluştur
        plt.figure(figsize=(10, 5))
        plt.plot(data["timestamp"], data["temperature"], label="Sıcaklık")
        plt.xlabel("Zaman")
        plt.ylabel("Sıcaklık (°C)")
        plt.title("Sıcaklık Verileri")
        plt.legend()
        plt.xticks(rotation=45)
        plt.tight_layout()

        # Grafiği kaydet
        plt.savefig("sensor_data_plot.png")
        plt.close()

        # Grafik dosyasını tarayıcıda göster
        return FileResponse("sensor_data_plot.png", media_type="image/png")
    except Exception as e:
        return {"error": str(e)}

@app.on_event("shutdown")
def shutdown_event():
    """Uygulama kapatıldığında veritabanı bağlantısını kapat."""
    conn.close()

# Uygulama başladığında bir anomali verisi ekle
if __name__ == "__main__":
    import sqlite3
    from datetime import datetime

    # Veritabanına bağlan
    conn = sqlite3.connect("iot_data.db")
    cursor = conn.cursor()

    # Anomali verisi oluştur
    anomaly_data = {
        "timestamp": datetime.now().isoformat(),
        "temperature": 50.0,  # Normal aralığın dışında bir sıcaklık (örneğin, 50°C)
        "humidity": 90.0       # Normal aralığın dışında bir nem (örneğin, %90)
    }

    # Veriyi veritabanına ekle
    cursor.execute("""
    INSERT INTO sensor_data (timestamp, temperature, humidity)
    VALUES (?, ?, ?)
    """, (anomaly_data["timestamp"], anomaly_data["temperature"], anomaly_data["humidity"]))

    # Değişiklikleri kaydet
    conn.commit()

    # Veritabanı bağlantısını kapat
    conn.close()

    print("Anomali verisi başarıyla eklendi!")

    # FastAPI uygulamasını başlat
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)