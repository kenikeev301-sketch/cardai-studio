import streamlit as st
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import io
import os
import urllib.request
import cv2
import numpy as np

# === НАСТРОЙКИ МОНЕТИЗАЦИИ ===
CODE_DAY = "WB8492X" # Секретный код из поста за 99 ₽
CODE_MONTH = "OZON7741K" # Секретный код из поста за 299 ₽
PAY_LINK_DAY = "https://boosty.to/cardai_studio/purchase/4194587?ssource=DIRECT&share=subscription_link # Сюда вставишь ссылку на уровень 99 ₽"
PAY_LINK_MONTH = "https://boosty.to/cardai_studio/purchase/4194592?ssource=DIRECT&share=subscription_link # Сюда вставишь ссылку на уровень 299 ₽"

st.set_page_config(page_title="CardAI — Генератор карточек WB/Ozon", page_icon="✨", layout="wide")

st.markdown("""
<style>
    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(15px); }
        to { opacity: 1; transform: translateY(0); }
    }
    @keyframes gradientText {
        0% { background-position: 0% 50%; }
        50% { background-position: 100% 50%; }
        100% { background-position: 0% 50%; }
    }
    .main .block-container { animation: fadeIn 0.7s ease-out; padding-top: 2rem; }
    .hero-box {
        background: linear-gradient(135deg, rgba(124, 58, 237, 0.12), rgba(59, 130, 246, 0.12));
        border: 1px solid rgba(124, 58, 237, 0.25);
        border-radius: 20px; padding: 25px 30px; margin-bottom: 25px; backdrop-filter: blur(10px);
    }
    .hero-title {
        font-size: 2.4rem; font-weight: 800;
        background: linear-gradient(90deg, #7C3AED, #EC4899, #3B82F6);
        background-size: 200% auto; -webkit-background-clip: text; -webkit-text-fill-color: transparent;
        animation: gradientText 4s ease infinite; margin-bottom: 5px;
    }
    .hero-subtitle { font-size: 1.05rem; opacity: 0.85; }
    [data-testid="stFileUploader"] {
        background: linear-gradient(145deg, rgba(124, 58, 237, 0.04), rgba(59, 130, 246, 0.04));
        border: 2px dashed rgba(124, 58, 237, 0.45); border-radius: 20px; padding: 20px; transition: all 0.3s ease;
    }
    [data-testid="stFileUploader"]:hover {
        border-color: #7C3AED; transform: translateY(-2px); box-shadow: 0 8px 25px rgba(124, 58, 237, 0.15);
    }
    .stButton > button, .stDownloadButton > button {
        background: linear-gradient(90deg, #7C3AED, #6D28D9); color: white; border: none;
        border-radius: 14px; padding: 0.75rem 1.8rem; font-size: 1.05rem; font-weight: 700;
        transition: all 0.3s ease; box-shadow: 0 4px 15px rgba(124, 58, 237, 0.35);
    }
    .stButton > button:hover, .stDownloadButton > button:hover {
        transform: translateY(-3px) scale(1.015); box-shadow: 0 8px 25px rgba(124, 58, 237, 0.55); color: white;
    }
    [data-testid="stImage"] img {
        border-radius: 16px; box-shadow: 0 10px 30px rgba(0,0,0,0.12); animation: fadeIn 0.6s ease-out;
    }
    .pro-badge {
        background: linear-gradient(90deg, #10B981, #059669); color: white;
        padding: 8px 14px; border-radius: 10px; font-weight: 700; text-align: center; margin-bottom: 10px;
    }
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero-box">
    <div class="hero-title">✨ CardAI Studio</div>
    <div class="hero-subtitle">Сделай продающую карточку для WB и Ozon за 5 секунд. Бесплатный предпросмотр — без регистрации!</div>
</div>
""", unsafe_allow_html=True)

# === БОКОВАЯ ПАНЕЛЬ: ТАРИФЫ И НАСТРОЙКИ ===
st.sidebar.header("💎 Тарифы без водяного знака")
user_code = st.sidebar.text_input("Введи код доступа:", type="password", placeholder="Введи полученный код")
clean_code = user_code.strip().upper()

is_pro = clean_code in [CODE_DAY, CODE_MONTH]

if clean_code == CODE_DAY:
    st.sidebar.markdown('<div class="pro-badge">✅ Тариф «1 день» активирован!</div>', unsafe_allow_html=True)
elif clean_code == CODE_MONTH:
    st.sidebar.markdown('<div class="pro-badge">👑 Тариф «Месяц PRO» активирован!</div>', unsafe_allow_html=True)
else:
    st.sidebar.info("Бесплатно картинка создаётся с водяным знаком **ДЕМО**. Выбери тариф ниже, чтобы получить код доступа:")
    st.sidebar.link_button("⚡ Доступ на 1 день — 99 ₽", PAY_LINK_DAY, use_container_width=True)
    st.sidebar.link_button("👑 Безлимит на месяц — 299 ₽", PAY_LINK_MONTH, use_container_width=True)

st.sidebar.markdown("---")
st.sidebar.header("🎨 Настройки карточки")
bg_color = st.sidebar.color_picker("Цвет фона", "#EEF2FF")
accent_color = st.sidebar.color_picker("Цвет стикера", "#7C3AED")
badge_text = st.sidebar.text_input("Текст стикера", "ХИТ ПРОДАЖ")
title_text = st.sidebar.text_input("Название товара", "Игровая мышь Pro RGB")
feature_1 = st.sidebar.text_input("Плюс 1", "✔ Сенсор 26 000 DPI")
feature_2 = st.sidebar.text_input("Плюс 2", "✔ Настраиваемая подсветка")
feature_3 = st.sidebar.text_input("Плюс 3", "✔ Ультралёгкий корпус 58 г")

uploaded_file = st.file_uploader("📸 Перетащи сюда фото товара или нажми кнопку выбора (JPG, PNG)", type=["jpg", "jpeg", "png"])

@st.cache_resource
def load_u2net_model():
    model_dir = os.path.expanduser("~/.u2net")
    os.makedirs(model_dir, exist_ok=True)
    model_path = os.path.join(model_dir, "u2net.onnx")
    if not os.path.exists(model_path):
        url = "https://huggingface.co/tomjackson2023/rembg/resolve/main/u2net.onnx"
        urllib.request.urlretrieve(url, model_path)
    return cv2.dnn.readNetFromONNX(model_path)

def remove_bg_fast(pil_img):
    net = load_u2net_model()
    img = np.array(pil_img.convert("RGB"))
    blob = cv2.dnn.blobFromImage(img, 1/255.0, (320, 320), (0.485*255, 0.456*255, 0.406*255), swapRB=False)
    net.setInput(blob)
    mask = net.forward()[0][0]
    mask = (mask - mask.min()) / (mask.max() - mask.min() + 1e-8)
    mask = cv2.resize(mask, (img.shape[1], img.shape[0]))
    rgba = np.dstack((img, (mask * 255).astype(np.uint8)))
    return Image.fromarray(rgba)

def add_watermark(card_img):
    watermark = Image.new("RGBA", card_img.size, (0, 0, 0, 0))
    txt_layer = Image.new("RGBA", (1400, 1400), (0, 0, 0, 0))
    draw = ImageDraw.Draw(txt_layer)
    
    try:
        font_wm = ImageFont.truetype("arialbd.ttf", 52)
    except IOError:
        font_wm = ImageFont.load_default()
        
    for y in range(100, 1300, 220):
        for x in range(50, 1300, 480):
            draw.text((x, y), "ДЕМО • CARDAI", fill=(15, 23, 42, 65), font=font_wm)
            
    rotated = txt_layer.rotate(30, expand=False)
    offset_x = (card_img.width - rotated.width) // 2
    offset_y = (card_img.height - rotated.height) // 2
    watermark.paste(rotated, (offset_x, offset_y))
    
    combined = Image.alpha_composite(card_img.convert("RGBA"), watermark)
    return combined.convert("RGB")

def create_card(input_image):
    no_bg = remove_bg_fast(input_image)
    width, height = 900, 1200
    card = Image.new("RGBA", (width, height), bg_color)

    circle_layer = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    circle_draw = ImageDraw.Draw(circle_layer)
    circle_draw.ellipse([(100, 160), (800, 860)], fill=(255, 255, 255, 140))
    card = Image.alpha_composite(card, circle_layer)
    draw = ImageDraw.Draw(card)

    try:
        font_title = ImageFont.truetype("arialbd.ttf", 54)
        font_badge = ImageFont.truetype("arialbd.ttf", 32)
        font_feat = ImageFont.truetype("arial.ttf", 38)
    except IOError:
        font_title = ImageFont.load_default()
        font_badge = ImageFont.load_default()
        font_feat = ImageFont.load_default()

    if badge_text:
        draw.rounded_rectangle([(60, 50), (380, 115)], radius=22, fill=accent_color)
        draw.text((88, 65), badge_text.upper(), fill="white", font=font_badge)

    no_bg.thumbnail((700, 620), Image.Resampling.LANCZOS)
    img_w, img_h = no_bg.size
    pos_x = (width - img_w) // 2
    pos_y = 170 + (620 - img_h) // 2

    shadow = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    shadow_draw = ImageDraw.Draw(shadow)
    shadow_y = pos_y + img_h - 25
    shadow_draw.ellipse([(pos_x + 60, shadow_y), (pos_x + img_w - 60, shadow_y + 45)], fill=(15, 23, 42, 75))
    shadow = shadow.filter(ImageFilter.GaussianBlur(18))
    card = Image.alpha_composite(card, shadow)
    draw = ImageDraw.Draw(card)

    card.paste(no_bg, (pos_x, pos_y), no_bg)

    draw.rounded_rectangle([(45, 825), (855, 1155)], radius=30, fill=(255, 255, 255, 235))
    draw.text((80, 855), title_text, fill="#0F172A", font=font_title)

    y_offset = 945
    for feat in [feature_1, feature_2, feature_3]:
        if feat:
            draw.text((80, y_offset), feat, fill="#334155", font=font_feat)
            y_offset += 58

    return card.convert("RGB")

if uploaded_file is not None:
    image = Image.open(uploaded_file)
    st.markdown("<br>", unsafe_allow_html=True)
    process_btn = st.button("🚀 Обработать фото и создать карточку", use_container_width=True)
    st.markdown("<br>", unsafe_allow_html=True)

    if process_btn:
        with st.spinner("✨ Нейросеть вырезает фон и собирает карточку..."):
            st.session_state["clean_card"] = create_card(image)
            st.balloons()

    col1, col2 = st.columns(2, gap="large")
    with col1:
        st.markdown("### 📷 Исходное фото")
        st.image(image, use_container_width=True)
    with col2:
        st.markdown("### ✨ Готовая карточка")
        if "clean_card" in st.session_state:
            clean_card = st.session_state["clean_card"]
            display_card = clean_card if is_pro else add_watermark(clean_card)
            st.image(display_card, use_container_width=True)
            
            buf = io.BytesIO()
            display_card.save(buf, format="JPEG", quality=95)
            
            if is_pro:
                st.download_button(
                    label="⬇️ Скачать чистую карточку в HD (JPG)",
                    data=buf.getvalue(),
                    file_name="wb_ozon_pro_card.jpg",
                    mime="image/jpeg",
                    use_container_width=True
                )
            else:
                st.warning("🔒 Чтобы убрать водяной знак **ДЕМО**, оплати тариф в меню слева и введи полученный код доступа.")
                st.download_button