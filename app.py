import streamlit as st
import pandas as pd
import qrcode
import cv2
import numpy as np
from io import BytesIO
import json
from datetime import datetime
import uuid
import hmac
import hashlib

# --- CONFIG & SESSION STATE ---
st.set_page_config(page_title="Absensi Event", page_icon="📝", layout="centered")

SECRET_KEY = "sekkha_secure_123"  # HARUS SAMA dengan generate_qr.py

# Load Member Data
@st.cache_data
def load_members():
    try:
        with open('data.json', 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return []

if 'valid_members' not in st.session_state:
    st.session_state.valid_members = load_members()

if 'events' not in st.session_state:
    st.session_state.events = [
        # Contoh data awal
        {
            'id': str(uuid.uuid4()),
            'name': 'Rapat Contoh',
            'date': '2025-01-01',
            'attendance': []
        }
    ]

# Navigation State
if 'page' not in st.session_state:
    st.session_state.page = 'home'
if 'active_event_id' not in st.session_state:
    st.session_state.active_event_id = None

# --- UTILS ---
def get_member_signature(member_data):
    """Hitung signature untuk member tertentu"""
    expected_payload = f"{member_data.get('nim')}:{member_data.get('name')}"
    return hmac.new(
        SECRET_KEY.encode(),
        expected_payload.encode(),
        hashlib.sha256
    ).hexdigest()

def find_member_by_signature(scanned_sig):
    """Cari member berdasarkan signature"""
    for member in st.session_state.valid_members:
        expected_sig = get_member_signature(member)
        if hmac.compare_digest(scanned_sig, expected_sig):
            return member
    return None

def decode_qr(image_file):
    """Decode QR code from uploaded image file using OpenCV"""
    # Convert uploaded file to numpy array
    file_bytes = np.asarray(bytearray(image_file.read()), dtype=np.uint8)
    img = cv2.imdecode(file_bytes, cv2.IMREAD_COLOR)
    
    # Initialize QR Detector
    detector = cv2.QRCodeDetector()
    data, bbox, _ = detector.detectAndDecode(img)
    
    return data if data else None

def go_to_home():
    st.session_state.page = 'home'
    st.session_state.active_event_id = None
    st.rerun()

def go_to_attendance(event_id):
    st.session_state.page = 'attendance'
    st.session_state.active_event_id = event_id
    st.rerun()


# --- MAIN UI ---

# PAGE: HOME (List & Create)
if st.session_state.page == 'home':
    st.title("📝 Dashboard Event")
    
    # 1. Create Event Section
    with st.expander("➕ Buat Event Baru", expanded=False):
        with st.form("new_event"):
            new_event_name = st.text_input("Nama Event")
            new_event_date = st.date_input("Tanggal")
            if st.form_submit_button("Simpan Event", type="primary"):
                if new_event_name:
                    event = {
                        "id": str(uuid.uuid4()),
                        "name": new_event_name,
                        "date": str(new_event_date),
                        "attendance": []
                    }
                    st.session_state.events.append(event)
                    st.success("Event berhasil dibuat!")
                    st.rerun()
                else:
                    st.error("Nama event harus diisi.")

    st.divider()

    # 2. Event List
    st.subheader("Daftar Event")
    if st.session_state.events:
        for idx, event in enumerate(st.session_state.events):
            # Card-like layout
            c1, c2, c3 = st.columns([4, 2, 2])
            with c1:
                st.write(f"### {event['name']}")
                st.caption(f"📅 {event['date']} | 👥 Hadir: {len(event['attendance'])}")
            with c2:
                if st.button("📸 Ambil Absensi", key=f"btn_att_{event['id']}", type="primary", use_container_width=True):
                    go_to_attendance(event['id'])
            with c3:
                if st.button("🗑️ Hapus", key=f"btn_del_{event['id']}", type="secondary", use_container_width=True):
                    st.session_state.events.pop(idx)
                    st.rerun()
            st.divider()
    else:
        st.info("Belum ada event. Silakan buat event baru diatas.")

# PAGE: ATTENDANCE (Scan & List)
elif st.session_state.page == 'attendance':
    # Get Active Event
    event_id = st.session_state.active_event_id
    active_event = next((e for e in st.session_state.events if e['id'] == event_id), None)
    
    if not active_event:
        st.error("Event tidak ditemukan!")
        if st.button("Kembali"): go_to_home()
    else:
        # Header
        c_back, c_title = st.columns([1, 5])
        with c_back:
            if st.button("⬅️ Kembali"): go_to_home()
        with c_title:
            st.title(f"{active_event['name']}")
            st.caption(f"📅 {active_event['date']}")

        # Content
        col_scan, col_list = st.columns([1, 2])
        
        with col_scan:
            st.container(border=True)
            st.subheader("📷 Scan QR")
            
            # Camera Input
            img_file_buffer = st.camera_input("Ambil Foto QR")
            
            # File Uploader (Backup)
            uploaded_file = st.file_uploader("Atau Upload Foto", type=['png', 'jpg', 'jpeg'], label_visibility="collapsed")
            
            # Determine input source
            image_source = img_file_buffer if img_file_buffer else uploaded_file
            
            if image_source is not None:
                with st.spinner("Decoding..."):
                    decoded_string = decode_qr(image_source)
                
                if decoded_string:
                    # VALIDATION LOGIC (Lookup Hash)
                    found_member = find_member_by_signature(decoded_string)
                    
                    if found_member:
                        st.success(f"✅ VERIFIED: {found_member['name']}")
                        
                        # Add Logic
                        current_nims = [p.get('nim') for p in active_event['attendance']]
                        member_nim = found_member['nim']
                        
                        if member_nim not in current_nims:
                            record = {
                                "name": found_member['name'],
                                "nim": found_member['nim'],
                                "time": datetime.now().strftime("%H:%M:%S")
                            }
                            active_event['attendance'].append(record)
                            st.toast(f"✅ {record['name']} Masuk!")
                        else:
                            st.warning("⚠️ Sudah absen.")
                    else:
                         st.error("⛔ DATA UNKNOWN: QR Code tidak dikenali / Palsu!")
                else:
                    st.error("❌ QR tidak terbaca.")

        with col_list:
            st.subheader(f"Daftar Hadir ({len(active_event['attendance'])})")
            
            if active_event['attendance']:
                for i, person in enumerate(active_event['attendance']):
                    # Row Layout
                    with st.container(border=True):
                        c1, c2, c3 = st.columns([4, 3, 1])
                        with c1: st.write(f"**{person.get('name')}**")
                        with c2: st.caption(f"{person.get('nim')} @ {person.get('time')}")
                        with c3: 
                            if st.button("❌", key=f"rem_{i}"):
                                active_event['attendance'].pop(i)
                                st.rerun()
            else:
                st.info("Belum ada data absensi.")
