import streamlit as st
import tensorflow as tf
from PIL import Image
import numpy as np
import os

# Page configuration
st.set_page_config(
    page_title="Bottle Quality Inspector",
    page_icon="🧴",
    layout="wide"
)

# Custom CSS for a premium, industrial look
st.markdown("""
<style>
.main { background-color: #0e1117; color: #ffffff; }
.stButton>button {
    width: 100%; border-radius: 8px; height: 3.5em;
    background: linear-gradient(45deg, #1e3c72, #2a5298);
    color: white; font-weight: bold; border: none; transition: 0.3s;
}
.stButton>button:hover { transform: translateY(-2px); box-shadow: 0 5px 15px rgba(30, 60, 114, 0.4); }
.status-card { padding: 20px; border-radius: 12px; background-color: #1e2130; border: 1px solid #3d4156; margin-bottom: 20px; }
</style>
""", unsafe_allow_html=True)

st.title("🧴 Bottle Quality Control - AI Inspector")
st.markdown("Automated defect detection using high-precision CNN (MobileNetV2).")

# Load Model
@st.cache_resource
def load_model():
    model_path = 'models/bottle_defect_model.keras'
    if os.path.exists(model_path):
        return tf.keras.models.load_model(model_path)
    return None

model = load_model()

# Sidebar
with st.sidebar:
    st.header("System Intelligence")
    if model:
        st.success("Industrial AI Active")
    else:
        st.warning("Model weights not found. Please train the model.")
    st.divider()
    st.markdown("### Detection Capabilities")
    st.write("• ✅ Good Bottle")
    st.write("• 🔨 Dent/Label Damage")
    st.write("• ⚡ Surface Crack")
    st.write("• 🧴 Lid/Cap Issue")

# Main Interface
col1, col2 = st.columns([1, 1])

with col1:
    uploaded_file = st.file_uploader("Upload bottle image for inspection", type=["jpg", "jpeg", "png"])
    if uploaded_file:
        image = Image.open(uploaded_file)
        st.image(image, caption='Inspection Subject', use_container_width=True)

with col2:
    if uploaded_file and model:
        if st.button("Analyze Quality Status"):
            with st.spinner('Analyzing...'):
                # Preprocess
                img = image.convert('RGB').resize((224, 224))
                img_array = np.array(img) / 255.0
                img_array = np.expand_dims(img_array, axis=0)
                
                # Predict
                predictions = model.predict(img_array)[0]
                
                # Mapping (Matches training flow_from_directory alphabetical sort)
                # Assuming classes: Crack, Dent, Good, Lid_Issue
                classes = ["Crack", "Dent", "Good", "Lid_Issue"]
                status_data = {classes[i]: predictions[i] for i in range(len(classes))}
                
                st.subheader("📋 Quality Report")
                
                res_col1, res_col2 = st.columns(2)
                res_col3, res_col4 = st.columns(2)
                
                display_cols = [res_col1, res_col2, res_col3, res_col4]
                icons = {"Good": "✅", "Dent": "🔨", "Crack": "⚡", "Lid_Issue": "🧴"}
                
                highest_idx = np.argmax(predictions)
                
                for i, cls_name in enumerate(classes):
                    with display_cols[i % 4]:
                        conf = status_data[cls_name]
                        st.markdown(f"### {icons.get(cls_name, '🔹')} {cls_name}")
                        if i == highest_idx:
                            color = "#2e7d32" if cls_name == "Good" else "#ff4b4b"
                            st.markdown(f'<div style="background-color: {color}; color: white; padding: 10px; border-radius: 5px; text-align: center; font-weight: bold;">{conf:.1%} Match</div>', unsafe_allow_html=True)
                        else:
                            st.markdown(f'<div style="background-color: #3d4156; color: #aeb2c2; padding: 10px; border-radius: 5px; text-align: center;">{conf:.1%} Probable</div>', unsafe_allow_html=True)
                
                # Final Verdict
                st.divider()
                highest_class = classes[highest_idx]
                if highest_class == "Good":
                    st.success(f"✅ BOTTLE APPROVED: High confidence in quality ({status_data['Good']:.1%})")
                else:
                    st.error(f"🚨 BOTTLE REJECTED: {highest_class} detected with {status_data[highest_class]:.1%} confidence.")

    elif not model:
        st.warning("Please place the trained model in 'models/bottle_defect_model.keras' to use this feature.")
    else:
        st.info("Upload an image on the left to start inspection.")
