import json
import hmac
import hashlib
import qrcode
import os

# --- KONFIGURASI ---
SECRET_KEY = "sekkha_secure_123"  # Kunci rahasia (HARUS SAMA dengan di app.py)
DATA_FILE = "data.json"
OUTPUT_DIR = "qr_codes"

def sign_data(data_dict):
    """Membuat signature HMAC-SHA256 dari data"""
    # Urutkan keys agar konsisten
    data_string = f"{data_dict['nim']}:{data_dict['name']}"
    signature = hmac.new(
        SECRET_KEY.encode(),
        data_string.encode(),
        hashlib.sha256
    ).hexdigest()
    return signature

def main():
    # 1. Load Data
    if not os.path.exists(DATA_FILE):
        print(f"Error: {DATA_FILE} tidak ditemukan!")
        return

    with open(DATA_FILE, 'r') as f:
        members = json.load(f)

    # 2. Buat Folder Output
    if not os.path.exists(OUTPUT_DIR):
        os.makedirs(OUTPUT_DIR)

    print(f"Generating QR Codes untuk {len(members)} anggota...")

    # 3. Generate QR
    for member in members:
        # Buat payload HANYA signature (Privacy Mode)
        signature = sign_data(member)
        
        # Buat Image
        qr = qrcode.QRCode(version=1, box_size=10, border=4)
        qr.add_data(signature) # HANYA STRING SIGNATURE
        qr.make(fit=True)
        
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Simpan
        filename = f"{OUTPUT_DIR}/qr_{member['nim']}_{member['name'].replace(' ', '_')}.png"
        img.save(filename)
        print(f"✅ Created: {filename} (Hash: {signature[:8]}...)")

if __name__ == "__main__":
    main()
