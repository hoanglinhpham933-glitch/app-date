import streamlit as st
import easyocr
import cv2
import numpy as np
from PIL import Image
import re
from datetime import datetime

st.set_page_config(page_title="AI Date Checking App", page_icon="🔍", layout="centered")

st.title("📱 App AI Tự Động Check Date & HDĐG")
st.write("Chụp ảnh nhãn sản phẩm và ảnh Tờ hướng dẫn đóng gói (HDĐG). AI sẽ tự động đọc chữ và đối chiếu chéo.")

# Khởi tạo EasyOCR Reader (Hỗ trợ Tiếng Anh và Tiếng Việt)
@st.cache_resource
def load_ocr():
    return easyocr.Reader(['vi', 'en'])

try:
    reader = load_ocr()
except Exception as e:
    st.error(f"Lỗi tải mô hình OCR: {e}")

def extract_dates_and_text(image):
    try:
        # Chuyển đổi ảnh sang dạng numpy array
        img = np.array(image.convert('RGB'))
        # Sử dụng EasyOCR để đọc văn bản
        results = reader.readtext(img)
        full_text = " ".join([res[1] for res in results])
        
        # Tìm kiếm các mẫu ngày tháng dạng DD/MM/YYYY, DD.MM.YYYY, DD-MM-YYYY hoặc YYYY/MM/DD
        date_patterns = [
            r'\b\d{2}[/.-]\d{2}[/.-]\d{4}\b', # DD/MM/YYYY
            r'\b\d{4}[/.-]\d{2}[/.-]\d{2}\b'  # YYYY/MM/DD
        ]
        
        found_dates = []
        for pattern in date_patterns:
            matches = re.findall(pattern, full_text)
            for match in matches:
                # Chuẩn hóa về dạng DD/MM/YYYY
                clean_date = match.replace('.', '/').replace('-', '/')
                found_dates.append(clean_date)
                
        return list(set(found_dates)), full_text
    except Exception as e:
        return [], f"Lỗi trích xuất: {str(e)}"

# --- GIAO DIỆN APP ---

st.subheader("1️⃣ Tải lên / Chụp ảnh Hướng dẫn đóng gói (HDĐG)")
hddg_file = st.file_uploader("Chọn ảnh Tờ Hướng dẫn đóng gói", type=['png', 'jpg', 'jpeg'], key="hddg")
hddg_dates = []
hddg_text = ""
if hddg_file:
    img_hddg = Image.open(hddg_file)
    st.image(img_hddg, caption="Ảnh hướng dẫn đóng gói", width=300)
    with st.spinner("AI đang quét chữ từ Hướng dẫn đóng gói..."):
        hddg_dates, hddg_text = extract_dates_and_text(img_hddg)
    if hddg_dates:
        st.success(f"Tìm thấy các Date trong HDĐG: {', '.join(hddg_dates)}")
    else:
        st.warning("Không tìm thấy ngày dạng DD/MM/YYYY trong HDĐG. Bạn có thể nhập thủ công bên dưới.")

hddg_manual = st.text_input("Nhập tay Date quy định trong HDĐG nếu AI quét thiếu (DD/MM/YYYY)")
final_hddg_date = hddg_manual if hddg_manual else (hddg_dates[0] if hddg_dates else None)

st.write("---")

st.subheader("2️⃣ Tải lên / Chụp ảnh Thực tế (Chai hoặc Thùng)")
prod_file = st.file_uploader("Chọn ảnh nhãn trên Chai / Thùng thực tế", type=['png', 'jpg', 'jpeg'], key="prod")
prod_dates = []
prod_text = ""
if prod_file:
    img_prod = Image.open(prod_file)
    st.image(img_prod, caption="Ảnh nhãn sản phẩm thực tế", width=300)
    with st.spinner("AI đang quét chữ từ nhãn thực tế..."):
        prod_dates, prod_text = extract_dates_and_text(img_prod)
    if prod_dates:
        st.success(f"Tìm thấy các Date thực tế: {', '.join(prod_dates)}")
    else:
        st.warning("Không tìm thấy ngày dạng DD/MM/YYYY trên sản phẩm thực tế.")

prod_manual = st.text_input("Nhập tay Date thực tế nếu AI quét thiếu (DD/MM/YYYY)")
final_prod_date = prod_manual if prod_manual else (prod_dates[0] if prod_dates else None)

# --- SO SÁNH ĐỐI CHIẾU ---
st.write("---")
if st.button("🤖 KÍCH HOẠT ĐỐI CHIẾU CHÉO (CHECK DATE)", use_container_width=True):
    if not final_hddg_date or not final_prod_date:
        st.error("Vui lòng cung cấp đủ thông tin ngày của cả hai bên để thực hiện đối chiếu!")
    else:
        try:
            # Chuẩn hóa về dạng chuẩn ngày tháng và loại bỏ khoảng trắng
            clean_hddg = final_hddg_date.strip()
            clean_prod = final_prod_date.strip()
            
            d_hddg = datetime.strptime(clean_hddg, "%d/%m/%Y")
            d_prod = datetime.strptime(clean_prod, "%d/%m/%Y")
            
            st.subheader("📊 Kết quả đối chiếu tự động:")
            st.info(f"• Date theo Hướng dẫn đóng gói: **{clean_hddg}**")
            st.info(f"• Date thực tế trên Chai/Thùng: **{clean_prod}**")
            
            if d_hddg == d_prod:
                st.success("✅ HOÀN TOÀN TRÙNG KHỚP! Sản phẩm đóng gói đúng quy định.")
            else:
                diff_days = abs((d_hddg - d_prod).days)
                st.error(f"❌ KHÔNG KHỚP! Date thực tế lệch {diff_days} ngày so với hướng dẫn.")
        except Exception as e:
            st.error(f"Có lỗi xảy ra khi xử lý định dạng ngày: {str(e)}. Hãy chắc chắn nhập đúng định dạng DD/MM/YYYY (ví dụ: 25/12/2024).")
