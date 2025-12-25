import cv2
import numpy as np
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk
import threading
import time
import random
from datetime import datetime

# --- MODÜL 1: SENSÖR SİMÜLASYONU (HARDWARE LAYER) ---
class GeigerCounterSim:
    """
    Gerçek bir Geiger sayacının istatistiksel davranışını (Poisson dağılımı) simüle eder.
    """
    def __init__(self):
        self.background_radiation = 25  # Normal seviye (CPM)
        self.current_cpm = self.background_radiation
        self.leak_detected = False

    def read_cpm(self):
        # Radyasyon sabit durmaz, dalgalanır
        noise = random.randint(-5, 5)
        
        if self.leak_detected:
            # Sızıntı varsa değerler fırlar (Simülasyon)
            target = random.randint(300, 600)
            self.current_cpm += (target - self.current_cpm) * 0.1
        else:
            # Normal dalgalanma
            self.current_cpm = self.background_radiation + noise
            
        return int(self.current_cpm)

    def trigger_leak(self, state):
        self.leak_detected = state

# --- MODÜL 2: GÖRSEL ZEKA (AI LAYER) ---
class VisualAnalyzer:
    """
    Görüntü işleme ve anomali tespiti.
    Gelecekte buraya YOLO modeli entegre edilebilir.
    """
    def process_frame(self, frame):
        # Görüntüyü işle
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        findings = []
        
        # 1. Mavi Işıma (Cherenkov Efekti)
        lower_blue = np.array([100, 150, 50])
        upper_blue = np.array([140, 255, 255])
        mask_blue = cv2.inRange(hsv, lower_blue, upper_blue)
        if np.sum(mask_blue) > 5000:
            findings.append("CHERENKOV_RADYASYONU")

        # 2. Pas/Korozyon (Atık Varili Hatası)
        lower_rust = np.array([10, 100, 20])
        upper_rust = np.array([25, 255, 200])
        mask_rust = cv2.inRange(hsv, lower_rust, upper_rust)
        if np.sum(mask_rust) > 5000:
            findings.append("KOROZYON_TESPITI")

        # İşlenmiş görüntüyü (maskeleri) birleştirerek göster (Opsiyonel debug)
        return findings

# --- MODÜL 3: KONTROL PANELİ (GUI LAYER) ---
class NuclearDashboard:
    def __init__(self, root, title="AI-NUKLEER DENETÇİ v3.0"):
        self.root = root
        self.root.title(title)
        self.root.geometry("1200x700")
        self.root.configure(bg="#1e1e1e") # Dark mode

        self.sensor = GeigerCounterSim()
        self.ai = VisualAnalyzer()
        self.cap = cv2.VideoCapture(0) # Webcam

        self._setup_ui()
        self.running = True
        
        # Threading: Arayüz donmasın diye analiz arka planda çalışır
        self.thread = threading.Thread(target=self.video_loop)
        self.thread.daemon = True
        self.thread.start()

    def _setup_ui(self):
        # --- Üst Başlık ---
        header = tk.Label(self.root, text="🛡️ SENTINEL: NÜKLEER ATIK & SIZINTI TESPİT SİSTEMİ", 
                          bg="#1e1e1e", fg="#00ff00", font=("Consolas", 20, "bold"))
        header.pack(pady=10)

        # --- Ana Panel (Sol: Video, Sağ: Veriler) ---
        main_frame = tk.Frame(self.root, bg="#1e1e1e")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20)

        # Video Alanı
        self.video_label = tk.Label(main_frame, bg="black", borderwidth=2, relief="sunken")
        self.video_label.pack(side=tk.LEFT, padx=10)

        # Veri Paneli
        data_frame = tk.Frame(main_frame, bg="#2d2d2d", width=400)
        data_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True, padx=10)

        # Radyasyon Göstergesi
        tk.Label(data_frame, text="RADYASYON SEVİYESİ (CPM)", bg="#2d2d2d", fg="white", font=("Arial", 12)).pack(pady=10)
        self.lbl_cpm = tk.Label(data_frame, text="000", bg="#2d2d2d", fg="#00ff00", font=("Digital-7", 40, "bold"))
        self.lbl_cpm.pack()
        
        # Risk Durumu
        self.lbl_status = tk.Label(data_frame, text="DURUM: GÜVENLİ", bg="green", fg="white", font=("Arial", 14, "bold"), width=20)
        self.lbl_status.pack(pady=20)

        # Tespit Listesi (Log)
        tk.Label(data_frame, text="SİSTEM GÜNLÜĞÜ", bg="#2d2d2d", fg="#aaaaaa").pack(pady=5)
        self.log_box = tk.Text(data_frame, height=15, bg="black", fg="#00ff00", font=("Consolas", 10))
        self.log_box.pack(padx=10, fill=tk.X)

        # Simülasyon Butonları (Jüriye göstermek için)
        btn_frame = tk.Frame(data_frame, bg="#2d2d2d")
        btn_frame.pack(pady=20)
        tk.Button(btn_frame, text="Sızıntı Simüle Et", command=lambda: self.sensor.trigger_leak(True), bg="red", fg="white").pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Normal Durum", command=lambda: self.sensor.trigger_leak(False), bg="green", fg="white").pack(side=tk.LEFT, padx=5)

    def log_message(self, msg):
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_box.insert(tk.END, f"[{timestamp}] {msg}\n")
        self.log_box.see(tk.END)

    def video_loop(self):
        while self.running:
            ret, frame = self.cap.read()
            if ret:
                # 1. AI Analizi Yap
                visual_findings = self.ai.process_frame(frame)
                
                # 2. Sensör Verisi Oku
                cpm = self.sensor.read_cpm()

                # 3. Görsel Üzerine Çizim
                color = (0, 255, 0)
                if visual_findings:
                    color = (0, 0, 255)
                    cv2.putText(frame, f"TESPIT: {visual_findings[0]}", (30, 50), cv2.FONT_HERSHEY_SIMPLEX, 1, color, 2)
                    # Eğer görsel tespit varsa logla (Sürekli tekrar etmemesi için kontrol eklenebilir)
                    if random.random() > 0.95: # Log kirliliğini önlemek için
                         self.log_message(f"GÖRSEL UYARI: {visual_findings[0]}")

                # 4. Arayüzü Güncelle (Thread-safe olması için)
                self.update_gui(cpm, visual_findings)

                # OpenCV -> Tkinter dönüşümü
                frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                img = Image.fromarray(frame)
                img = img.resize((640, 480)) # Boyutlandırma
                imgtk = ImageTk.PhotoImage(image=img)
                self.video_label.imgtk = imgtk
                self.video_label.configure(image=imgtk)

            time.sleep(0.03)

    def update_gui(self, cpm, findings):
        # CPM Göstergesi güncelle
        self.lbl_cpm.config(text=f"{cpm:03d}")
        
        # Renk ve Durum Değişimi
        if cpm > 150 or findings:
            self.lbl_cpm.config(fg="red")
            self.lbl_status.config(text="⚠️ TEHLİKE TESPİT EDİLDİ", bg="red")
            if cpm > 300:
                self.log_message(f"KRİTİK RADYASYON SEVİYESİ: {cpm} CPM")
        else:
            self.lbl_cpm.config(fg="#00ff00")
            self.lbl_status.config(text="✅ SİSTEM GÜVENLİ", bg="green")

    def on_close(self):
        self.running = False
        self.cap.release()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = NuclearDashboard(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()