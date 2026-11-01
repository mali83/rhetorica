import streamlit as st
import cv2
import google.generativeai as genai
import tempfile
import os
import re
from PIL import Image
from fpdf import FPDF
from streamlit_extras.metric_cards import style_metric_cards
from streamlit_extras.stylable_container import stylable_container

# --- 1. הגדרות דף ---
st.set_page_config(page_title="Rhetor-Ai-Ca Dashboard", layout="wide")

# --- 2. ניהול שפה ---
if 'lang' not in st.session_state:
    st.session_state.lang = 'Hebrew'

translations = {
    'Hebrew': {
        'title': 'Rhetor-Ai-Ca - דשבורד ניתוח רטורי',
        'status': 'ממתין להעלאת קובץ וידאו...',
        'context_lbl': 'הקשר הנאום:',
        'age_lbl': 'שכבת גיל:',
        'upload_lbl': 'העלאת וידאו:',
        'btn_analyze': '🚀 התחל ניתוח מעמיק',
        'btn_pdf': '📄 הורד דו"ח PDF',
        'contexts': ["נאום מול קהל", "כללי", "ראיון עבודה", "שיחה חברית", "שיחת מכירה"],
        'ages': ["כיתות ד-ח", "כיתות ט-יב", "מבוגרים"],
        'results_header': 'תוצאות ניתוח מומחה'
    },
    'English': {
        'title': 'Rhetor-Ai-Ca - Rhetorical Analysis Dashboard',
        'status': 'Waiting for video upload...',
        'context_lbl': 'Speech Context:',
        'age_lbl': 'Age Group:',
        'upload_lbl': 'Upload Video:',
        'btn_analyze': '🚀 Start Deep Analysis',
        'btn_pdf': '📄 Download PDF Report',
        'contexts': ["Public Speaking", "General", "Job Interview", "Social Talk", "Sales Pitch"],
        'ages': ["Grades 4-8", "Grades 9-12", "Adults"],
        'results_header': 'Expert Analysis Results'
    }
}
curr = translations[st.session_state.lang]

# --- 3. פונקציות לוגיקה ---
def get_analysis(image, context, age, lang):
    try:
        genai.configure(api_key=st.secrets["GEMINI_API_KEY"])
        model = genai.GenerativeModel('gemini-1.5-flash')
        prompt = f"Analyze speaker. Context: {context}, Age: {age}, Lang: {lang}. Format: SCORE: [0-100] | ANALYSIS: [Feedback]"
        response = model.generate_content([prompt, image])
        return response.text
    except Exception as e:
        return f"Error: {str(e)}"

def create_pdf(text):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    # ניקוי תווים למניעת קריסה (זמני עד שנוסיף פונט עברי)
    safe_text = text.encode('ascii', 'ignore').decode('ascii')
    pdf.multi_cell(0, 10, txt=safe_text)
    return bytes(pdf.output())

# --- 4. ממשק המשתמש ---
if st.sidebar.button("עברית / English"):
    st.session_state.lang = 'English' if st.session_state.lang == 'Hebrew' else 'Hebrew'
    st.rerun()

st.title(curr['title'])
st.markdown(f"### {curr['status']}")

# יצירת הממשק העליון
with st.container():
    st.markdown('<div style="background-color: #f0f2f6; padding: 20px; border-radius: 10px; border: 1px solid #ddd;">', unsafe_allow_html=True)
    col1, col2, col3 = st.columns(3)
    with col1:
        sel_context = st.selectbox(curr['context_lbl'], curr['contexts'])
    with col2:
        sel_age = st.selectbox(curr['age_lbl'], curr['ages'])
    with col3:
        # הגדרת המשתנה video_file - כאן הוא נוצר לראשונה
        video_file = st.file_uploader(curr['upload_lbl'], type=['mp4', 'mov', 'mpeg4'])
    st.markdown('</div>', unsafe_allow_html=True)

# --- 5. הרצה ותצוגה ---
# בדיקה אם המשתמש העלה קובץ
if video_file is not None:
    v_col, r_col = st.columns([1.2, 1])
    with v_col:
        st.video(video_file)

    if st.button(curr['btn_analyze']):
        with st.spinner("מנתח שכבות רטוריות..."):
            with tempfile.NamedTemporaryFile(delete=False, suffix='.mp4') as tfile:
                tfile.write(video_file.read())
                video_path = tfile.name

            cap = cv2.VideoCapture(video_path)
            success, frame = cap.read()
            if success:
                img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                cap.release()
                os.remove(video_path)

                # כאן נוצר המשתנה analysis_result רק אחרי הלחיצה על הכפתור
                analysis_result = get_analysis(img, sel_context, sel_age, st.session_state.lang)

                with r_col:
                    st.subheader(curr['results_header'])
                    if "Error" in analysis_result:
                        st.error(f"⚠️ {analysis_result}")
                    else:
                        st.success("Analysis Complete")

                        # חילוץ הציון והצגתו בכרטיס (Metric Card)
                        score_match = re.search(r"SCORE:\s*(\d+)", analysis_result)
                        score = score_match.group(1) if score_match else "N/A"
                        clean_text = re.sub(r"SCORE:\s*\d+\s*\|\s*ANALYSIS:", "", analysis_result).strip()

                        st.metric(label="ציון רטורי כללי", value=f"{score}/100")
                        style_metric_cards(background_color="#ffffff", border_left_color="#359EFF")

                        # תיבת ניתוח מעוצבת
                        with stylable_container(
                            key="res_box",
                            css_styles="{border: 1px solid #ddd; padding: 20px; border-radius: 10px; background-color: #f9f9f9;}"
                        ):
                            st.markdown(clean_text)

                        # כפתור PDF
                        pdf_bytes = create_pdf(analysis_result)
                        st.download_button(curr['btn_pdf'], data=pdf_bytes, file_name="Rhetorica_Report.pdf")
            else:
                st.error("לא ניתן לקרוא את קובץ הווידאו. נסי להעלות שוב.")