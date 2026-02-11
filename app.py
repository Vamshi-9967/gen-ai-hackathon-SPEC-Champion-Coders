"""
Main application file for MediSimplifyAI.
"""

import streamlit as st
from utils.text_extractor import extract_values
from utils.medical_parser import analyze_values, generate_questions, calculate_risk, calculate_overall_risk, calculate_confidence, get_parameter_group, get_status_ranges
from utils.genai_engine import explain_parameter
from utils.normal_ranges import NORMAL_RANGES
from utils.database import init_db, add_user, verify_user, get_user
import PyPDF2
import io

# Initialize database
init_db()

# Set page config
st.set_page_config(page_title="MediSimplify AI", page_icon="🩺", layout="wide")

# Session state for login
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
if 'username' not in st.session_state:
    st.session_state.username = None
if 'filter_option' not in st.session_state:
    st.session_state.filter_option = "All"
if 'current_page' not in st.session_state:
    st.session_state.current_page = "Home"
if 'analysis_results' not in st.session_state:
    st.session_state.analysis_results = None
if 'take_care_plan' not in st.session_state:
    st.session_state.take_care_plan = None

# Translation dictionaries for UI strings
ui_translations = {
    "English": {
        "app_title": "MediSimplify AI",
        "subtitle": "Your supportive health assistant for understanding medical reports",
        "login": "Please log in to access the medical report analyzer.",
        "login_subheader": "🔐 Login",
        "signup_subheader": "📝 Sign Up",
        "signup_text": "**Create a new account.**",
        "username": "Username",
        "email": "Email",
        "password": "Password",
        "confirm_password": "Confirm Password",
        "login_button": "Login",
        "signup_button": "Sign Up",
        "back_to_login": "Back to Login",
        "logout": "Logout",
        "privacy_indicator": "🔐 Your report is not stored",
        "disclaimer_title": "⚠️ Important Safety Notice:",
        "disclaimer_text": "This tool is for educational purposes only and does not provide medical advice, diagnosis, or treatment. Always consult with a qualified healthcare professional for interpretation of your medical results and personalized guidance.",
        "language_label": "🌐 Language",
        "doctor_mode": "👨‍⚕️ Doctor Mode",
        "phase1_title": "📋 Phase 1: Upload Your Medical Report",
        "phase1_desc": "Choose how you'd like to share your report with us. We're here to help you understand it better.",
        "input_radio": "Choose input method:",
        "paste_text": "📝 Paste Text",
        "upload_pdf": "📎 Upload PDF",
        "text_area_placeholder": "Example:\nHemoglobin: 14.2 g/dL\nGlucose: 95 mg/dL\nCholesterol: 180 mg/dL\n\nWe're here to help you understand what these numbers mean.",
        "text_area_help": "Copy and paste the text from your medical report. Make sure to include parameter names and their values.",
        "pdf_help": "Select a single PDF file containing your medical report. Maximum file size: 10MB.",
        "explain_level": "Explanation Level:",
        "analyze_button": "🔍 Analyze My Report",
        "phase3_title": "📊 Detailed Parameter Analysis",
        "phase3_desc": "Review each parameter with its status, confidence, and explanations.",
        "show_parameters": "Show Parameters:",
        "all": "All",
        "only_abnormal": "Only Abnormal",
        "normal_only": "Normal Only",
        "summary_title": "📊 Overall Health Summary",
        "parameters_analyzed": "Parameters Analyzed",
        "normal": "Normal",
        "abnormal": "Abnormal",
        "overall_risk": "Overall Risk",
        "take_care_title": "🌱 Your Take-Care Plan",
        "take_care_desc": "Educational guidance to help you understand your results and prepare for your healthcare consultation.",
        "download_button": "📄 Download Take-Care Plan",
        "footer": "MediSimplify AI - Empowering patients with knowledge, not diagnosis.\nBuilt with care for your health and peace of mind.",
        "warning": "⚠️ We couldn't find any medical parameters in your report. Please check the format (e.g., 'Hemoglobin: 11.2 g/dL') or try uploading a different file."
    },
    "Spanish": {
        "app_title": "MediSimplify AI",
        "subtitle": "Tu asistente de salud de apoyo para entender informes médicos",
        "login": "Por favor, inicia sesión para acceder al analizador de informes médicos.",
        "login_subheader": "🔐 Iniciar Sesión",
        "signup_subheader": "📝 Registrarse",
        "signup_text": "**Crear una nueva cuenta.**",
        "username": "Nombre de usuario",
        "email": "Correo electrónico",
        "password": "Contraseña",
        "confirm_password": "Confirmar Contraseña",
        "login_button": "Iniciar Sesión",
        "signup_button": "Registrarse",
        "back_to_login": "Volver al Inicio de Sesión",
        "logout": "Cerrar Sesión",
        "privacy_indicator": "🔐 Tu informe no se almacena",
        "disclaimer_title": "⚠️ Aviso de Seguridad Importante:",
        "disclaimer_text": "Esta herramienta es solo para fines educativos y no proporciona consejos médicos, diagnóstico o tratamiento. Siempre consulta con un profesional de la salud calificado para la interpretación de tus resultados médicos y orientación personalizada.",
        "language_label": "🌐 Idioma",
        "doctor_mode": "👨‍⚕️ Modo Doctor",
        "phase1_title": "📋 Fase 1: Sube Tu Informe Médico",
        "phase1_desc": "Elige cómo quieres compartir tu informe con nosotros. Estamos aquí para ayudarte a entenderlo mejor.",
        "input_radio": "Elige método de entrada:",
        "paste_text": "📝 Pegar Texto",
        "upload_pdf": "📎 Subir PDF",
        "text_area_placeholder": "Ejemplo:\nHemoglobina: 14.2 g/dL\nGlucosa: 95 mg/dL\nColesterol: 180 mg/dL\n\nEstamos aquí para ayudarte a entender qué significan estos números.",
        "text_area_help": "Copia y pega el texto de tu informe médico. Asegúrate de incluir nombres de parámetros y sus valores.",
        "pdf_help": "Selecciona un solo archivo PDF que contenga tu informe médico. Tamaño máximo del archivo: 10MB.",
        "explain_level": "Nivel de Explicación:",
        "analyze_button": "🔍 Analizar Mi Informe",
        "phase3_title": "📊 Análisis Detallado de Parámetros",
        "phase3_desc": "Revisa cada parámetro con su estado, confianza y explicaciones.",
        "show_parameters": "Mostrar Parámetros:",
        "all": "Todos",
        "only_abnormal": "Solo Anormales",
        "normal_only": "Solo Normales",
        "summary_title": "📊 Resumen General de Salud",
        "parameters_analyzed": "Parámetros Analizados",
        "normal": "Normal",
        "abnormal": "Anormal",
        "overall_risk": "Riesgo General",
        "take_care_title": "🌱 Tu Plan de Cuidado",
        "take_care_desc": "Orientación educativa para ayudarte a entender tus resultados y prepararte para tu consulta médica.",
        "download_button": "📄 Descargar Plan de Cuidado",
        "footer": "MediSimplify AI - Empoderando a los pacientes con conocimiento, no diagnóstico.\nConstruido con cuidado para tu salud y tranquilidad.",
        "warning": "⚠️ No pudimos encontrar ningún parámetro médico en tu informe. Por favor, verifica el formato (ej. 'Hemoglobina: 11.2 g/dL') o intenta subir un archivo diferente."
    },
    "Hindi": {
        "app_title": "मेडी सिंप्लिफाई AI",
        "subtitle": "चिकित्सा रिपोर्टों को समझने के लिए आपका सहायक स्वास्थ्य सहायक",
        "login": "चिकित्सा रिपोर्ट विश्लेषक तक पहुंचने के लिए कृपया लॉग इन करें।",
        "login_subheader": "🔐 लॉग इन",
        "signup_subheader": "📝 साइन अप",
        "signup_text": "**एक नया खाता बनाएं।**",
        "username": "उपयोगकर्ता नाम",
        "email": "ईमेल",
        "password": "पासवर्ड",
        "confirm_password": "पासवर्ड की पुष्टि करें",
        "login_button": "लॉग इन",
        "signup_button": "साइन अप",
        "back_to_login": "लॉग इन पर वापस जाएं",
        "logout": "लॉग आउट",
        "privacy_indicator": "🔐 आपकी रिपोर्ट संग्रहीत नहीं है",
        "disclaimer_title": "⚠️ महत्वपूर्ण सुरक्षा नोटिस:",
        "disclaimer_text": "यह उपकरण केवल शैक्षिक उद्देश्यों के लिए है और चिकित्सा सलाह, निदान या उपचार प्रदान नहीं करता। अपने चिकित्सा परिणामों की व्याख्या और व्यक्तिगत मार्गदर्शन के लिए हमेशा एक योग्य स्वास्थ्य पेशेवर से परामर्श करें।",
        "language_label": "🌐 भाषा",
        "doctor_mode": "👨‍⚕️ डॉक्टर मोड",
        "phase1_title": "📋 चरण 1: अपनी चिकित्सा रिपोर्ट अपलोड करें",
        "phase1_desc": "हमारे साथ अपनी रिपोर्ट साझा करने का तरीका चुनें। हम इसे बेहतर ढंग से समझने में आपकी मदद करने के लिए यहां हैं।",
        "input_radio": "इनपुट विधि चुनें:",
        "paste_text": "📝 टेक्स्ट पेस्ट करें",
        "upload_pdf": "📎 PDF अपलोड करें",
        "text_area_placeholder": "उदाहरण:\nहीमोग्लोबिन: 14.2 g/dL\nग्लूकोज: 95 mg/dL\nकोलेस्ट्रॉल: 180 mg/dL\n\nहम इन नंबरों का क्या मतलब है यह समझने में आपकी मदद करने के लिए यहां हैं।",
        "text_area_help": "अपनी चिकित्सा रिपोर्ट का टेक्स्ट कॉपी और पेस्ट करें। पैरामीटर नाम और उनके मूल्य शामिल करना सुनिश्चित करें।",
        "pdf_help": "अपनी चिकित्सा रिपोर्ट वाला एकल PDF फ़ाइल चुनें। अधिकतम फ़ाइल आकार: 10MB।",
        "explain_level": "स्पष्टीकरण स्तर:",
        "analyze_button": "🔍 मेरी रिपोर्ट का विश्लेषण करें",
        "phase3_title": "📊 पैरामीटर का विस्तृत विश्लेषण",
        "phase3_desc": "प्रत्येक पैरामीटर को उसकी स्थिति, विश्वास और स्पष्टीकरण के साथ समीक्षा करें।",
        "show_parameters": "पैरामीटर दिखाएं:",
        "all": "सभी",
        "only_abnormal": "केवल असामान्य",
        "normal_only": "केवल सामान्य",
        "summary_title": "📊 समग्र स्वास्थ्य सारांश",
        "parameters_analyzed": "विश्लेषित पैरामीटर",
        "normal": "सामान्य",
        "abnormal": "असामान्य",
        "overall_risk": "समग्र जोखिम",
        "take_care_title": "🌱 आपका टेक-केयर प्लान",
        "take_care_desc": "आपके परिणामों को समझने और अपनी स्वास्थ्य परामर्श के लिए तैयार करने में मदद करने के लिए शैक्षिक मार्गदर्शन।",
        "download_button": "📄 टेक-केयर प्लान डाउनलोड करें",
        "footer": "मेडी सिंप्लिफाई AI - निदान नहीं, ज्ञान के साथ रोगियों को सशक्त बनाना।\nआपके स्वास्थ्य और मानसिक शांति के लिए देखभाल के साथ निर्मित।",
        "warning": "⚠️ हम आपकी रिपोर्ट में कोई चिकित्सा पैरामीटर नहीं ढूंढ सके। कृपया प्रारूप जांचें (उदा. 'हीमोग्लोबिन: 11.2 g/dL') या एक अलग फ़ाइल अपलोड करने का प्रयास करें।"
    },
    "Telugu": {
        "app_title": "మెడీ సింప్లిఫై AI",
        "subtitle": "వైద్య నివేదికలను అర్థం చేసుకోవడానికి మీ సహాయక ఆరోగ్య సహాయకుడు",
        "login": "వైద్య నివేదిక విశ్లేషకుడికి ప్రాప్యత చేయడానికి దయచేసి లాగిన్ చేయండి.",
        "login_subheader": "🔐 లాగిన్",
        "signup_subheader": "📝 సైన్ అప్",
        "signup_text": "**కొత్త ఖాతా సృష్టించండి.**",
        "username": "వినియోగదారు పేరు",
        "email": "ఇమెయిల్",
        "password": "పాస్‌వర్డ్",
        "confirm_password": "పాస్‌వర్డ్ నిర్ధారించండి",
        "login_button": "లాగిన్",
        "signup_button": "సైన్ అప్",
        "back_to_login": "లాగిన్‌కు తిరిగి వెళ్ళు",
        "logout": "లాగ్ అవుట్",
        "privacy_indicator": "🔐 మీ నివేదిక నిల్వ చేయబడలేదు",
        "disclaimer_title": "⚠️ ముఖ్యమైన భద్రతా నోటీసు:",
        "disclaimer_text": "ఈ సాధనం కేవలం విద్యా ఉద్దేశ్యాల కోసం మరియు వైద్య సలహా, నిర్ణయం లేదా చికిత్స అందించదు. మీ వైద్య ఫలితాల వివరణ మరియు వ్యక్తిగత మార్గదర్శకత్వం కోసం ఎల్లప్పుడూ అర్హతైన ఆరోగ్య వృత్తిపరుడితో సంప్రదించండి.",
        "language_label": "🌐 భాష",
        "doctor_mode": "👨‍⚕️ వైద్య మోడ్",
        "phase1_title": "📋 దశ 1: మీ వైద్య నివేదికను అప్‌లోడ్ చేయండి",
        "phase1_desc": "మాతో మీ నివేదికను పంచుకోవడానికి మీరు ఎలా ఇష్టపడతారో ఎంచుకోండి. దీన్ని మెరుగ్గా అర్థం చేసుకోవడంలో మేము మీకు సహాయం చేయడానికి ఇక్కడ ఉన్నాము.",
        "input_radio": "ఇన్‌పుట్ పద్ధతి ఎంచుకోండి:",
        "paste_text": "📝 టెక్స్ట్ పేస్ట్ చేయండి",
        "upload_pdf": "📎 PDF అప్‌లోడ్ చేయండి",
        "text_area_placeholder": "ఉదాహరణ:\nహీమోగ్లోబిన్: 14.2 g/dL\nగ్లూకోజ్: 95 mg/dL\nకొలెస్ట్రాల్: 180 mg/dL\n\nఈ సంఖ్యలకు ఏమి అర్థం అని అర్థం చేసుకోవడంలో మేము మీకు సహాయం చేయడానికి ఇక్కడ ఉన్నాము.",
        "text_area_help": "మీ వైద్య నివేదిక నుండి టెక్స్ట్ కాపీ చేసి పేస్ట్ చేయండి. పారామీటర్ పేర్లు మరియు వాటి విలువలను చేర్చడం నిర్ధారించండి.",
        "pdf_help": "మీ వైద్య నివేదిక కలిగిన ఒకే PDF ఫైల్ ఎంచుకోండి. గరిష్ట ఫైల్ పరిమాణం: 10MB.",
        "explain_level": "వివరణ స్థాయి:",
        "analyze_button": "🔍 నా నివేదికను విశ్లేషించండి",
        "phase3_title": "📊 పారామీటర్ వివరమైన విశ్లేషణ",
        "phase3_desc": "ప్రతి పారామీటర్‌ను దాని స్థితి, నమ్మకం మరియు వివరణలతో సమీక్షించండి.",
        "show_parameters": "పారామీటర్‌లను చూపించు:",
        "all": "అన్నీ",
        "only_abnormal": "కేవలం అసాధారణ",
        "normal_only": "కేవలం సాధారణ",
        "summary_title": "📊 మొత్తం ఆరోగ్య సారాంశం",
        "parameters_analyzed": "విశ్లేషించిన పారామీటర్‌లు",
        "normal": "సాధారణ",
        "abnormal": "అసాధారణ",
        "overall_risk": "మొత్తం రిస్క్",
        "take_care_title": "🌱 మీ టేక్-కేర్ ప్లాన్",
        "take_care_desc": "మీ ఫలితాలను అర్థం చేసుకోవడంలో మరియు మీ ఆరోగ్య సంప్రదింపు కోసం సిద్ధం చేసుకోవడంలో సహాయం చేయడానికి విద్యా మార్గదర్శకత్వం.",
        "download_button": "📄 టేక్-కేర్ ప్లాన్ డౌన్‌లోడ్ చేయండి",
        "footer": "మెడీ సింప్లిఫై AI - నిర్ణయం కాకుండా, జ్ఞానంతో రోగులను శక్తివంతం చేయడం.\nమీ ఆరోగ్యం మరియు మానసిక శాంతి కోసం శ్రద్ధతో నిర్మించబడింది.",
        "warning": "⚠️ మీ నివేదికలో ఎటువంటి వైద్య పారామీటర్‌లను మేము కనుగొనలేకపోయాము. దయచేసి ఫార్మాట్ తనిఖీ చేయండి (ఉదా. 'హీమోగ్లోబిన్: 11.2 g/dL') లేదా వేరే ఫైల్ అప్‌లోడ్ చేయడానికి ప్రయత్నించండి."
    }
}

def get_ui_text(key, language):
    return ui_translations.get(language, ui_translations["English"]).get(key, key)

# Dynamic CSS generation based on language
def generate_css(language):
    # Language-specific color schemes aligned with healthcare theme
    # Primary: Soft blue, Accent: Green (normal/success), Warning: Yellow (borderline), Danger: Red (high-risk/alert)
    color_schemes = {
        "English": {
            "primary": "#4f46e5",  # Soft blue primary
            "secondary": "#6366f1",
            "accent": "#059669",  # Green for normal
            "warning": "#d97706",  # Yellow for warning
            "danger": "#dc2626"   # Red for danger
        },
        "Spanish": {
            "primary": "#4f46e5",
            "secondary": "#6366f1",
            "accent": "#059669",
            "warning": "#d97706",
            "danger": "#dc2626"
        },
        "Hindi": {
            "primary": "#4f46e5",
            "secondary": "#6366f1",
            "accent": "#059669",
            "warning": "#d97706",
            "danger": "#dc2626"
        },
        "Telugu": {
            "primary": "#4f46e5",
            "secondary": "#6366f1",
            "accent": "#059669",
            "warning": "#d97706",
            "danger": "#dc2626"
        }
    }

    colors = color_schemes.get(language, color_schemes["English"])

    css = f"""
<style>
    /* Global Styles: Centering, Light Theme, Inter Font */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

    * {{
        font-family: 'Inter', sans-serif;
        box-sizing: border-box;
    }}

    body {{
        background-color: #ffffff; /* Light theme */
        color: #1f2937; /* High contrast text */
        line-height: 1.6;
    }}

    .main {{
        max-width: 800px; /* Narrower width for better centering */
        margin: 0 auto;
        padding: 0 1rem;
    }}

    /* Header Styling */
    .main-header {{
        font-size: 2.5rem;
        font-weight: 700;
        color: {colors['primary']};
        text-align: center;
        margin-bottom: 0.5rem;
        border-bottom: 1px solid #e5e7eb; /* Thin bottom border */
        padding-bottom: 0.5rem;
    }}

    .subtitle {{
        font-size: 1.1rem;
        color: #6b7280; /* Muted color */
        text-align: center;
        margin-bottom: 2rem;
        font-weight: 400;
    }}

    /* Layout & Structure: Spacing, Rounded Corners, Subtle Shadows */
    .step-container {{
        background: linear-gradient(135deg, #f8fafc 0%, #e2e8f0 100%);
        padding: 1.5rem;
        border-radius: 12px; /* Rounded corners */
        margin-bottom: 2rem;
        border-left: 4px solid {colors['primary']};
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05); /* Subtle shadow */
    }}

    .param-card {{
        background: #ffffff;
        padding: 1.5rem;
        border-radius: 12px;
        margin-bottom: 1rem;
        border: 1px solid #e2e8f0;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
        transition: transform 0.2s ease, box-shadow 0.2s ease;
    }}

    .param-card:hover {{
        transform: translateY(-2px);
        box-shadow: 0 4px 8px rgba(0, 0, 0, 0.1);
    }}

    /* Input Section Styling */
    .stTextArea textarea {{
        border-radius: 8px; /* Rounded corners */
        border: 1px solid #d1d5db; /* Light border */
        background-color: #f9fafb; /* Soft background */
        padding: 0.75rem;
        font-size: 1rem;
        transition: border-color 0.2s ease;
    }}

    .stTextArea textarea:focus {{
        border-color: {colors['primary']};
        outline: none;
    }}

    .stFileUploader {{
        border: 2px dashed #d1d5db; /* Dashed border */
        border-radius: 8px;
        padding: 1rem;
        background-color: #f9fafb;
        transition: border-color 0.2s ease, background-color 0.2s ease;
    }}

    .stFileUploader:hover {{
        border-color: {colors['primary']};
        background-color: #f0f4f8;
    }}

    /* Buttons */
    .stButton button {{
        border-radius: 8px; /* Rounded buttons */
        background-color: {colors['primary']}; /* Soft blue primary */
        color: white;
        border: none;
        padding: 0.75rem 1.5rem;
        font-weight: 500;
        transition: background-color 0.2s ease;
        cursor: pointer;
    }}

    .stButton button:hover {{
        background-color: {colors['secondary']}; /* Slightly darker on hover */
    }}

    .stButton button:disabled {{
        background-color: #9ca3af; /* Disabled state */
        cursor: not-allowed;
    }}

    /* Result Display Styling */
    .summary-card {{
        background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 100%);
        padding: 1.5rem;
        border-radius: 12px;
        margin-bottom: 2rem;
        border: 1px solid #bae6fd;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
        font-size: 1.1rem; /* Slightly larger font */
    }}

    .status-normal {{
        color: {colors['accent']};
        font-weight: 600;
        background: #ecfdf5;
        padding: 0.25rem 0.75rem;
        border-radius: 20px;
        font-size: 0.9rem;
        display: inline-flex;
        align-items: center;
        gap: 0.25rem;
    }}

    .status-normal::before {{
        content: "🟢"; /* Green icon */
    }}

    .status-borderline {{
        color: {colors['warning']};
        font-weight: 600;
        background: #fffbeb;
        padding: 0.25rem 0.75rem;
        border-radius: 20px;
        font-size: 0.9rem;
        display: inline-flex;
        align-items: center;
        gap: 0.25rem;
    }}

    .status-borderline::before {{
        content: "🟡"; /* Yellow icon */
    }}

    .status-high, .status-low, .status-critical {{
        color: {colors['danger']};
        font-weight: 600;
        background: #fef2f2;
        padding: 0.25rem 0.75rem;
        border-radius: 20px;
        font-size: 0.9rem;
        display: inline-flex;
        align-items: center;
        gap: 0.25rem;
    }}

    .status-high::before, .status-low::before, .status-critical::before {{
        content: "🔴"; /* Red icon */
    }}

    .risk-low {{
        background: #ecfdf5;
        color: #065f46;
        padding: 0.5rem 1rem;
        border-radius: 20px;
        font-weight: 600;
        font-size: 0.9rem;
    }}

    .risk-medium {{
        background: #fffbeb;
        color: #92400e;
        padding: 0.5rem 1rem;
        border-radius: 20px;
        font-weight: 600;
        font-size: 0.9rem;
    }}

    .risk-high {{
        background: #fef2f2;
        color: #991b1b;
        padding: 0.5rem 1rem;
        border-radius: 20px;
        font-weight: 600;
        font-size: 0.9rem;
    }}

    /* Expandable Sections */
    details {{
        margin-top: 1rem;
    }}

    details summary {{
        cursor: pointer;
        font-weight: 500;
        padding: 0.5rem;
        background: #f3f4f6; /* Muted background */
        border-radius: 8px;
        transition: background-color 0.2s ease;
    }}

    details summary:hover {{
        background: #e5e7eb;
    }}

    details[open] summary {{
        background: #dbeafe;
    }}

    details div {{
        padding: 0.5rem;
        background: #f9fafb;
        border-radius: 8px;
        margin-top: 0.5rem;
        animation: fadeIn 0.3s ease; /* Smooth expand animation */
    }}

    @keyframes fadeIn {{
        from {{ opacity: 0; transform: translateY(-10px); }}
        to {{ opacity: 1; transform: translateY(0); }}
    }}

    /* Glossary & Footer */
    .glossary {{
        margin-top: 2rem;
    }}

    .glossary details {{
        margin-bottom: 0.5rem;
    }}

    .glossary summary {{
        background: #f9fafb;
        padding: 0.75rem;
        border-radius: 8px;
        font-weight: 500;
        transition: background-color 0.2s ease;
    }}

    .glossary summary:hover {{
        background: #e5e7eb;
    }}

    .footer {{
        text-align: center;
        color: #6b7280; /* Muted color */
        font-size: 0.9rem; /* Smaller font */
        margin-top: 2rem;
        padding: 1rem;
        background: #f9fafb;
        border-radius: 8px;
        border: 1px solid #e5e7eb;
    }}

    .disclaimer {{
        background: #fefce8;
        border: 1px solid #fde047;
        padding: 1rem;
        border-radius: 8px;
        margin-top: 2rem;
        color: #a16207;
        position: fixed;
        bottom: 0;
        left: 0;
        right: 0;
        z-index: 1000;
    }}

    /* Additional Elements */
    .login-container {{
        max-width: 400px;
        margin: 0 auto;
        padding: 2rem;
        background: #ffffff;
        border-radius: 12px;
        box-shadow: 0 4px 8px rgba(0, 0, 0, 0.1);
        border: 1px solid #e2e8f0;
    }}

    .login-container-enhanced {{
        max-width: 300px;
        margin: 2rem auto;
        padding: 2rem;
        background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%);
        border-radius: 16px;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
        border: 1px solid #e2e8f0;
        position: relative;
        overflow: hidden;
    }}

    .login-container-enhanced::before {{
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        height: 4px;
        background: linear-gradient(90deg, #4f46e5 0%, #6366f1 50%, #059669 100%);
    }}

    .login-container-enhanced .stTextInput input {{
        border-radius: 8px;
        border: 2px solid #e2e8f0;
        padding: 0.75rem 1rem;
        font-size: 1rem;
        transition: border-color 0.2s ease, box-shadow 0.2s ease;
        background: #ffffff;
        width: 100%;
    }}

    .login-container-enhanced .stTextInput input:focus {{
        border-color: #4f46e5;
        box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.1);
        outline: none;
    }}

    .login-container-enhanced .stButton button {{
        border-radius: 8px;
        background: linear-gradient(135deg, #4f46e5 0%, #6366f1 100%);
        color: white;
        border: none;
        padding: 0.75rem 1.5rem;
        font-weight: 600;
        font-size: 1rem;
        transition: transform 0.2s ease, box-shadow 0.2s ease;
        cursor: pointer;
        width: 100%;
        margin-top: 0.5rem;
    }}

    .login-container-enhanced .stButton button:hover {{
        transform: translateY(-2px);
        box-shadow: 0 4px 12px rgba(79, 70, 229, 0.3);
    }}

    .login-container-enhanced .stButton button:active {{
        transform: translateY(0);
    }}

    .group-header {{
        font-size: 1.3rem;
        font-weight: 600;
        color: {colors['primary']};
        margin-top: 2rem;
        margin-bottom: 1rem;
        padding-bottom: 0.5rem;
        border-bottom: 2px solid #e2e8f0;
    }}

    .privacy-indicator {{
        position: fixed;
        top: 20px;
        right: 20px;
        background: #ecfdf5;
        padding: 0.5rem 1rem;
        border-radius: 20px;
        font-size: 0.8rem;
        color: #065f46;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
        z-index: 1000;
    }}

    .progress-bar {{
        height: 8px;
        background: #e2e8f0;
        border-radius: 4px;
        overflow: hidden;
        margin: 0.5rem 0;
    }}

    .progress-fill {{
        height: 100%;
        background: linear-gradient(90deg, {colors['primary']} 0%, {colors['secondary']} 100%);
        border-radius: 4px;
        transition: width 0.3s ease;
    }}

    .filter-buttons {{
        display: flex;
        gap: 1rem;
        margin-bottom: 1rem;
    }}

    .filter-button {{
        padding: 0.5rem 1rem;
        border-radius: 20px;
        border: none;
        cursor: pointer;
        font-weight: 500;
        transition: all 0.2s ease;
    }}

    .filter-button.active {{
        background: {colors['primary']};
        color: white;
    }}

    .filter-button.inactive {{
        background: #f1f5f9;
        color: #64748b;
    }}

    /* Mobile Responsiveness */
    @media (max-width: 768px) {{
        .main {{
            padding: 0 0.5rem;
        }}
        .main-header {{
            font-size: 2rem;
        }}
        .subtitle {{
            font-size: 1rem;
        }}
        .param-card {{
            padding: 1rem;
        }}
        .step-container {{
            padding: 1rem;
        }}
        .summary-card {{
            padding: 1rem;
        }}
        .stButton button {{
            width: 100%;
        }}
    }}
</style>
"""
    return css

def login_page():
    with st.container():
        st.markdown('<div class="login-container-enhanced">', unsafe_allow_html=True)

        # Enhanced Header with Logo inside container
        st.markdown("""
        <div style="text-align: center; margin-bottom: 1rem;">
            <div style="font-size: 3rem; margin-bottom: 0.5rem;">🩺</div>
            <h1 style="color: #4f46e5; font-size: 2rem; font-weight: 700; margin-bottom: 0.5rem;">MediSimplify AI</h1>
            <p style="color: #6b7280; font-size: 1rem; margin-bottom: 1rem;">Your supportive health assistant for understanding medical reports</p>
            <p style="color: #374151; font-weight: 500; margin-bottom: 1.5rem;">Please log in to access the medical report analyzer.</p>
        </div>
        """, unsafe_allow_html=True)

        # Login Form with Icons
        st.markdown('<div style="text-align: center; margin-bottom: 1.5rem;"><h2 style="color: #4f46e5;">🔐 Secure Login</h2></div>', unsafe_allow_html=True)

        username = st.text_input("👤 Username", placeholder="Enter your username")
        password = st.text_input("🔒 Password", type="password", placeholder="Enter your password")

        # Forgot Password Link below password, centered
        st.markdown('<div style="text-align: center; font-size: 0.8rem; margin-top: 0.5rem;"><a href="#" onclick="alert(\'Password reset feature coming soon! Please contact support or create a new account.\')">Forgot Password?</a></div>', unsafe_allow_html=True)

        # Buttons centered
        st.markdown('<div style="display: flex; justify-content: center; gap: 1rem; margin-top: 1rem;">', unsafe_allow_html=True)
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🚀 Login", use_container_width=True, type="primary"):
                if verify_user(username, password):
                    st.session_state.logged_in = True
                    st.session_state.username = username
                    st.success("🎉 Login successful!")
                    st.rerun()
                else:
                    st.error("❌ Invalid username or password.")
        with col2:
            if st.button("📝 Sign Up", use_container_width=True, type="primary"):
                st.session_state.show_signup = True
                st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('</div>', unsafe_allow_html=True)

def signup_page():
    st.markdown('<h1 class="main-header">🩺 MediSimplify AI</h1>', unsafe_allow_html=True)
    st.markdown("**Create a new account.**")

    with st.container():
        st.markdown('<div class="login-container">', unsafe_allow_html=True)
        st.subheader("📝 Sign Up")

        new_username = st.text_input("Username")
        new_email = st.text_input("Email")
        new_password = st.text_input("Password", type="password")
        confirm_password = st.text_input("Confirm Password", type="password")

        col1, col2 = st.columns(2)
        with col1:
            if st.button("Create Account", use_container_width=True):
                if new_password == confirm_password:
                    if add_user(new_username, new_password, new_email):
                        st.success("Account created successfully! Please log in.")
                        st.session_state.show_signup = False
                        st.rerun()
                    else:
                        st.error("Username already exists.")
                else:
                    st.error("Passwords do not match.")
        with col2:
            if st.button("Back to Login", use_container_width=True):
                st.session_state.show_signup = False
                st.rerun()

        st.markdown('</div>', unsafe_allow_html=True)

def generate_take_care_plan(results, overall_risk, abnormal_count, total_params, language="English"):
    """
    Generate a comprehensive Take-Care Plan based on medical report analysis.
    Follows strict safety guidelines: educational, supportive, and precautionary only.
    """
    plans = {
        "English": """🪜 STEP-BY-STEP TAKE-CARE PLAN (NEW VERSION)

🔹 Step 1: Understand Your Report (Awareness First)

Review which test values are within and outside the normal reference range

Focus more on abnormal or borderline values

Remember: abnormal values do not confirm a disease

Purpose: Improve understanding, not self-diagnosis

🔹 Step 2: Identify Health Areas That Need Attention

Group abnormal parameters by health area:

Blood health
Heart & lipid health
Blood sugar balance
Liver function
Kidney function
Thyroid balance

Note which areas appear frequently or significantly abnormal

Purpose: Help doctors evaluate patterns, not individual numbers alone

🔹 Step 3: Avoid Self-Diagnosis or Self-Medication

Do not assume medical conditions based on values

Do not start or stop medicines on your own

Online information should not replace professional advice

Purpose: Prevent unsafe decisions

🔹 Step 4: Prepare for a Doctor Consultation

Before visiting a healthcare professional:

Keep this report ready
Collect any previous medical reports
Note symptoms (if any) without drawing conclusions
Prepare questions you want to ask

Purpose: Make doctor consultation more effective

🔹 Step 5: Consult a Qualified Healthcare Professional

Share your complete medical history
Discuss abnormal and borderline values
Let the doctor interpret results in full clinical context

Purpose: Accurate medical evaluation

🔹 Step 6: Follow Professional Recommendations Carefully

Follow only doctor-recommended tests or follow-ups
Attend scheduled checkups if advised
Monitor values again only under medical guidance

Purpose: Safe and guided health management

🔹 Step 7: Monitor Health Responsibly Over Time

Understand that some values can change temporarily
Long-term trends matter more than single reports
Repeat tests only under medical guidance

Purpose: Prevent unnecessary anxiety

🔹 Step 8: Seek Timely Attention for Extreme Values

If any value is significantly outside the normal range:

Do not panic
Seek professional advice without delay

Purpose: Safety without fear

**This guidance is for educational purposes only and does not replace professional medical advice. Only a qualified healthcare provider can interpret your report in full context. Always consult with healthcare professionals for personalized guidance and never make health decisions based solely on this information.**
""",
        "Spanish": """🪜 PLAN DE CUIDADO PASO A PASO (NUEVA VERSIÓN)

🔹 Paso 1: Entienda Su Informe (Conciencia Primero)

Revise qué valores de prueba están dentro y fuera del rango de referencia normal

Enfóquese más en valores anormales o en el límite

Recuerde: los valores anormales no confirman una enfermedad

Propósito: Mejorar la comprensión, no el auto-diagnóstico

🔹 Paso 2: Identifique Áreas de Salud Que Necesitan Atención

Agrupe parámetros anormales por área de salud:

Salud sanguínea
Salud cardíaca y lipídica
Equilibrio del azúcar en la sangre
Función hepática
Función renal
Equilibrio tiroideo

Note qué áreas aparecen frecuentemente o significativamente anormales

Propósito: Ayudar a los médicos a evaluar patrones, no números individuales solos

🔹 Paso 3: Evite el Auto-Diagnóstico o la Auto-Medicación

No asuma condiciones médicas basadas en valores

No comience o detenga medicamentos por su cuenta

La información en línea no debería reemplazar el consejo profesional

Propósito: Prevenir decisiones inseguras

🔹 Paso 4: Prepárese para una Consulta Médica

Antes de visitar a un profesional de la salud:

Mantenga este informe listo
Recopile informes médicos anteriores
Note síntomas (si los hay) sin sacar conclusiones
Prepare preguntas que quiera hacer

Propósito: Hacer la consulta médica más efectiva

🔹 Paso 5: Consulte a un Profesional de la Salud Calificado

Comparta su historia médica completa
Discuta valores anormales y en el límite
Deje que el médico interprete los resultados en contexto clínico completo

Propósito: Evaluación médica precisa

🔹 Paso 6: Siga las Recomendaciones Profesionales Cuidadosamente

Siga solo pruebas o seguimientos recomendados por el médico
Asista a chequeos programados si se aconseja
Monitoree valores nuevamente solo bajo guía médica

Propósito: Gestión de salud segura y guiada

🔹 Paso 7: Monitoree la Salud Responsablemente con el Tiempo

Entienda que algunos valores pueden cambiar temporalmente
Las tendencias a largo plazo importan más que informes únicos
Repita pruebas solo bajo guía médica

Propósito: Prevenir ansiedad innecesaria

🔹 Paso 8: Busque Atención Oportuna para Valores Extremos

Si algún valor está significativamente fuera del rango normal:

No entre en pánico
Busque consejo profesional sin demora

Propósito: Seguridad sin miedo

**Esta guía es solo para fines educativos y no reemplaza el consejo médico profesional. Solo un proveedor de atención médica calificado puede interpretar su informe en contexto completo. Siempre consulte con profesionales de la salud para orientación personalizada y nunca tome decisiones de salud basadas únicamente en esta información.**
""",
        "Hindi": """🪜 कदम-दर-कदम टेक-केयर प्लान (नई संस्करण)

🔹 कदम 1: अपनी रिपोर्ट समझें (सबसे पहले जागरूकता)

समीक्षा करें कि कौन से परीक्षण मूल्य सामान्य संदर्भ सीमा के भीतर और बाहर हैं

असामान्य या सीमांत मूल्यों पर अधिक ध्यान दें

याद रखें: असामान्य मूल्य कोई बीमारी की पुष्टि नहीं करते

उद्देश्य: आत्म-निदान नहीं, समझ में सुधार

🔹 कदम 2: स्वास्थ्य क्षेत्रों की पहचान करें जिन्हें ध्यान देने की आवश्यकता है

स्वास्थ्य क्षेत्र द्वारा असामान्य पैरामीटर समूहित करें:

रक्त स्वास्थ्य
दिल और लिपिड स्वास्थ्य
रक्त शर्करा संतुलन
यकृत कार्य
गुर्दे कार्य
थायरॉइड संतुलन

नोट करें कि कौन से क्षेत्र बार-बार या महत्वपूर्ण रूप से असामान्य दिखाई देते हैं

उद्देश्य: डॉक्टरों को पैटर्न का मूल्यांकन करने में मदद करें, व्यक्तिगत संख्याओं से अकेले नहीं

🔹 कदम 3: आत्म-निदान या आत्म-दवा से बचें

मूल्यों के आधार पर चिकित्सा स्थितियों का अनुमान न लगाएं

अपने दम पर दवाएं शुरू या बंद न करें

ऑनलाइन जानकारी पेशेवर सलाह को प्रतिस्थापित नहीं करनी चाहिए

उद्देश्य: असुरक्षित निर्णयों को रोकें

🔹 कदम 4: डॉक्टर परामर्श के लिए तैयार करें

स्वास्थ्य पेशेवर से मिलने से पहले:

यह रिपोर्ट तैयार रखें
पिछले चिकित्सा रिपोर्ट एकत्र करें
लक्षणों को नोट करें (यदि कोई हैं) बिना निष्कर्ष निकाले
प्रश्न तैयार करें जो आप पूछना चाहते हैं

उद्देश्य: डॉक्टर परामर्श को अधिक प्रभावी बनाएं

🔹 कदम 5: योग्य स्वास्थ्य पेशेवर से परामर्श करें

अपनी पूरी चिकित्सा इतिहास साझा करें
असामान्य और सीमांत मूल्यों पर चर्चा करें
डॉक्टर को परिणामों को पूर्ण नैदानिक संदर्भ में व्याख्या करने दें

उद्देश्य: सटीक चिकित्सा मूल्यांकन

🔹 कदम 6: पेशेवर सिफारिशों का सावधानीपूर्वक पालन करें

केवल डॉक्टर द्वारा अनुशंसित परीक्षण या फॉलो-अप का पालन करें
यदि सलाह दी जाए तो निर्धारित जांच में भाग लें
मूल्यों को फिर से केवल चिकित्सा मार्गदर्शन के तहत मॉनिटर करें

उद्देश्य: सुरक्षित और निर्देशित स्वास्थ्य प्रबंधन

🔹 कदम 7: समय के साथ स्वास्थ्य को जिम्मेदारी से मॉनिटर करें

समझें कि कुछ मूल्य अस्थायी रूप से बदल सकते हैं
एकल रिपोर्ट से अधिक दीर्घकालिक रुझान महत्वपूर्ण हैं
केवल चिकित्सा मार्गदर्शन के तहत परीक्षण दोहराएं

उद्देश्य: अनावश्यक चिंता को रोकें

🔹 कदम 8: चरम मूल्यों के लिए समय पर ध्यान दें

यदि कोई मूल्य सामान्य सीमा से महत्वपूर्ण रूप से बाहर है:

घबराएं नहीं
बिना देरी पेशेवर सलाह लें

उद्देश्य: डर के बिना सुरक्षा

**यह मार्गदर्शन केवल शैक्षिक उद्देश्यों के लिए है और पेशेवर चिकित्सा सलाह को प्रतिस्थापित नहीं करता। केवल एक योग्य स्वास्थ्य सेवा प्रदाता आपकी रिपोर्ट को पूर्ण संदर्भ में व्याख्या कर सकता है। हमेशा व्यक्तिगत मार्गदर्शन के लिए स्वास्थ्य पेशेवरों से परामर्श करें और कभी भी इस जानकारी पर आधारित स्वास्थ्य निर्णय न लें।**
""",
        "Telugu": """🪜 అడుగు-అడుగు టేక్-కేర్ ప్లాన్ (కొత్త వెర్షన్)

🔹 అడుగు 1: మీ నివేదికను అర్థం చేసుకోండి (మొదట జాగృతి)

సాధారణ సూచన పరిధిలో మరియు వెలుపల ఉన్న పరీక్ష విలువలను సమీక్షించండి

అసాధారణ లేదా సరిహద్దు విలువలపై మరింత దృష్టి కేంద్రీకరించండి

గుర్తుంచుకోండి: అసాధారణ విలువలు వ్యాధిని నిర్ధారించవు

ఉద్దేశ్యం: స్వీయ-నిర్ణయం కాకుండా అర్థం మెరుగుపరచడం

🔹 అడుగు 2: శ్రద్ధ అవసరమైన ఆరోగ్య ప్రాంతాలను గుర్తించండి

ఆరోగ్య ప్రాంతం ద్వారా అసాధారణ పారామీటర్లను సమూహపరచండి:

రక్త ఆరోగ్యం
హృదయం మరియు లిపిడ్ ఆరోగ్యం
రక్త చక్కెర సంతులనం
కాలేయం పనితీరు
మూత్రపిండ పనితీరు
థైరాయిడ్ సంతులనం

ఏ ప్రాంతాలు తరచుగా లేదా గణనీయంగా అసాధారణంగా కనిపిస్తాయో గమనించండి

ఉద్దేశ్యం: వైద్యులకు నమూనాలను మూల్యాంకనం చేయడంలో సహాయం, వ్యక్తిగత సంఖ్యలను మాత్రమే కాకుండా

🔹 అడుగు 3: స్వీయ-నిర్ణయం లేదా స్వీయ-ఔషధం నుండి వలసించండి

విలువల ఆధారంగా వైద్య పరిస్థితులను అనుమానించవద్దు

మీ స్వంతంగా మందులను ప్రారంభించవద్దు లేదా ఆపవద్దు

ఆన్‌లైన్ సమాచారం వృత్తిపరమైన సలహాను భర్తీ చేయకూడదు

ఉద్దేశ్యం: అసురక్షిత నిర్ణయాలను నిరోధించడం

🔹 అడుగు 4: వైద్య సంప్రదింపు కోసం సిద్ధం చేసుకోండి

ఆరోగ్య వృత్తిపరుడిని సందర్శించే ముందు:

ఈ నివేదికను సిద్ధంగా ఉంచండి
మునుపటి వైద్య నివేదికలను సేకరించండి
లక్షణాలను గమనించండి (ఉంటే) నిర్ణయాలు తీసుకోకుండా
మీరు అడగాలనుకునే ప్రశ్నలను సిద్ధం చేసుకోండి

ఉద్దేశ్యం: వైద్య సంప్రదింపును మరింత ప్రభావవంతంగా చేయడం

🔹 అడుగు 5: అర్హతైన ఆరోగ్య వృత్తిపరుడితో సంప్రదించండి

మీ పూర్తి వైద్య చరిత్రను పంచుకోండి
అసాధారణ మరియు సరిహద్దు విలువలపై చర్చించండి
వైద్యుడికి ఫలితాలను పూర్తి క్లినికల్ సందర్భంలో వివరించేందుకు అనుమతించండి

ఉద్దేశ్యం: ఖచ్చితమైన వైద్య మూల్యాంకనం

🔹 అడుగు 6: వృత్తిపరమైన సిఫార్సులను జాగ్రత్తగా అనుసరించండి

వైద్యుడు సిఫార్సు చేసిన పరీక్షలు లేదా ఫాలో-అప్‌లను మాత్రమే అనుసరించండి
సలహా ఇస్తే నిర్ణయించిన చెక్‌అప్‌లలో పాల్గొనండి
విలువలను మళ్లీ మాత్రమే వైద్య మార్గదర్శకత్వం కింద పర్యవేక్షించండి

ఉద్దేశ్యం: సురక్షితమైన మరియు మార్గదర్శక ఆరోగ్య నిర్వహణ

🔹 అడుగు 7: సమయం తో ఆరోగ్యాన్ని బాధ్యతాయుతంగా పర్యవేక్షించండి

కొన్ని విలువలు తాత్కాలికంగా మారవచ్చని అర్థం చేసుకోండి
ఏకైక నివేదికల కంటే దీర్ఘకాలిక ట్రెండ్‌లు ముఖ్యమైనవి
వైద్య మార్గదర్శకత్వం కింద మాత్రమే పరీక్షలను పునరావృతం చేయండి

ఉద్దేశ్యం: అనవసరమైన ఆందోళనను నిరోధించడం

🔹 అడుగు 8: చరమ విలువల కోసం సమయానుకూల శ్రద్ధ చూపించండి

ఏదైనా విలువ సాధారణ పరిధి నుండి గణనీయంగా వెలుపల ఉంటే:

భయపడవద్దు
వృత్తిపరమైన సలహా కోసం వెంటనే వెతకండి

ఉద్దేశ్యం: భయం లేకుండా భద్రత

**ఈ మార్గదర్శకత శైక్షిక ఉద్దేశ్యాల కోసం మాత్రమే మరియు వృత్తిపరమైన వైద్య సలహాను భర్తీ చేయదు. మీ నివేదికను పూర్తి సందర్భంలో వివరించగలిగే వారు కేవలం అర్హతైన ఆరోగ్య సేవా ప్రదాత మాత్రమే. వ్యక్తిగత మార్గదర్శకత్వం కోసం ఎల్లప్పుడూ ఆరోగ్య వృత్తిపరులతో సంప్రదించండి మరియు ఈ సమాచారంపై మాత్రమే ఆధారపడి ఆరోగ్య నిర్ణయాలు తీసుకోవద్దు.**
"""
    }
    return plans.get(language, plans["English"])

def render_navigation():
    # Navigation Menu (Sidebar or Top Menu)
    st.sidebar.markdown("### 🧭 Navigation")
    if st.sidebar.button("🏠 Home", use_container_width=True):
        st.session_state.current_page = "Home"
        st.rerun()
    if st.sidebar.button("📄 Analyze Report", use_container_width=True):
        st.session_state.current_page = "Analyze Report"
        st.rerun()
    if st.sidebar.button("📊 My Results", use_container_width=True):
        st.session_state.current_page = "My Results"
        st.rerun()
    if st.sidebar.button("🌱 Take-Care Plan", use_container_width=True):
        st.session_state.current_page = "Take-Care Plan"
        st.rerun()
    if st.sidebar.button("❓ Help / How It Works", use_container_width=True):
        st.session_state.current_page = "Help"
        st.rerun()
    if st.sidebar.button("🌐 Language", use_container_width=True):
        st.session_state.current_page = "Language"
        st.rerun()
    if st.sidebar.button("📞 Contact Us", use_container_width=True):
        st.session_state.current_page = "Contact Us"
        st.rerun()
    if st.sidebar.button("🔐 Privacy & Safety", use_container_width=True):
        st.session_state.current_page = "Privacy"
        st.rerun()
    if st.sidebar.button("👤 Profile / Logout", use_container_width=True):
        st.session_state.logged_in = False
        st.session_state.username = None
        st.rerun()

def home_page():
    st.markdown('<div class="privacy-indicator">🔐 Your report is not stored</div>', unsafe_allow_html=True)
    st.markdown('<h1 class="main-header">MediSimplify AI</h1>', unsafe_allow_html=True)
    st.markdown('<p class="subtitle">Empowering common people to understand medical reports and take informed health steps</p>', unsafe_allow_html=True)

    st.markdown("""
    <div class="step-container">
        <h2>Welcome to MediSimplify AI</h2>
        <p>We help you understand your medical reports without confusion.</p>
    </div>
    """, unsafe_allow_html=True)

    # Quick Action Cards
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        if st.button("➕ Upload New Report", use_container_width=True):
            st.session_state.current_page = "Analyze Report"
            st.rerun()
    with col2:
        if st.button("📄 View Last Analysis", use_container_width=True):
            if st.session_state.analysis_results:
                st.session_state.current_page = "My Results"
                st.rerun()
            else:
                st.info("No analysis available yet.")
    with col3:
        if st.button("🌱 View Take-Care Plan", use_container_width=True):
            if st.session_state.take_care_plan:
                st.session_state.current_page = "Take-Care Plan"
                st.rerun()
            else:
                st.info("No plan available yet.")
    with col4:
        if st.button("❓ How This Works", use_container_width=True):
            st.session_state.current_page = "Help"
            st.rerun()

    # Trust Indicators
    st.markdown("🔐 Your report is not stored")
    st.markdown("⚠️ Educational use only")
    st.markdown("🩺 Doctor consultation recommended")

def analyze_report_page():
    st.markdown('<h1 class="main-header">📄 Analyze Report</h1>', unsafe_allow_html=True)

    # Step 1: Customize Experience
    st.markdown('<div class="step-indicator">Step 1: Customize Experience</div>', unsafe_allow_html=True)
    col1, col2, col3 = st.columns(3)
    with col1:
        explain_level = st.radio("Explanation Level:", ("Simple", "Detailed"), index=0)
        tone = st.selectbox("Tone:", ("Calm & Friendly", "Neutral", "Technical"), index=0)
    with col2:
        show_ranges = st.checkbox("Show normal ranges with values", value=True)
        show_questions = st.checkbox("Generate questions for doctor", value=True)
    with col3:
        language = st.selectbox("🌐 Language:", ["English", "Spanish", "Hindi", "Telugu"], index=0)

    # Step 2: Upload Report
    st.markdown('<div class="step-indicator">Step 2: Upload Report</div>', unsafe_allow_html=True)
    tab1, tab2 = st.tabs(["📝 Paste Text", "📎 Upload PDF"])
    report_text = ""
    with tab1:
        report_text = st.text_area("Paste your medical report text here", height=200,
                                   placeholder="Example:\nHemoglobin: 14.2 g/dL\nGlucose: 95 mg/dL\nCholesterol: 180 mg/dL")
    with tab2:
        uploaded_file = st.file_uploader("Upload a PDF file", type="pdf")
        if uploaded_file:
            with st.spinner("Extracting text..."):
                pdf_reader = PyPDF2.PdfReader(io.BytesIO(uploaded_file.read()))
                report_text = ""
                for page in pdf_reader.pages:
                    report_text += page.extract_text()

    # Step 3: Review Results
    if st.button("🔍 Analyze My Report", type="primary", use_container_width=True) and report_text.strip():
        with st.spinner("Analyzing..."):
            extracted = extract_values(report_text)
        if extracted:
            results = []
            for param, value in extracted:
                if param in NORMAL_RANGES:
                    status = analyze_values(float(value), NORMAL_RANGES[param][0], NORMAL_RANGES[param][1], param)
                    risk = calculate_risk(float(value), NORMAL_RANGES[param][0], NORMAL_RANGES[param][1])
                    confidence = calculate_confidence(param, float(value), NORMAL_RANGES[param][0], NORMAL_RANGES[param][1])
                    group = get_parameter_group(param)
                    explanation = explain_parameter(param, float(value), status, NORMAL_RANGES[param][0], NORMAL_RANGES[param][1])
                    questions = generate_questions(status, param)
                    results.append({
                        'param': param, 'value': value, 'status': status, 'risk': risk, 'confidence': confidence,
                        'group': group, 'explanation': explanation, 'questions': questions,
                        'min_val': NORMAL_RANGES[param][0], 'max_val': NORMAL_RANGES[param][1]
                    })
            st.session_state.analysis_results = results
            overall_risks = [res['risk'] for res in results]
            overall_risk = calculate_overall_risk(overall_risks)
            abnormal_count = sum(1 for res in results if res['status'] not in ['Normal'])
            take_care_plan = generate_take_care_plan(results, overall_risk, abnormal_count, len(results), "English")
            st.session_state.take_care_plan = take_care_plan
            st.success("Analysis complete!")
            st.session_state.current_page = "My Results"
            st.rerun()
        else:
            st.warning("No parameters found.")

def my_results_page():
    if not st.session_state.analysis_results:
        st.warning("No results available. Please analyze a report first.")
        return
    st.markdown('<h1 class="main-header">📊 My Results</h1>', unsafe_allow_html=True)
    results = st.session_state.analysis_results

    # Calculate overall summary data
    overall_risk = calculate_overall_risk([res['risk'] for res in results])
    abnormal_count = sum(1 for res in results if res['status'] not in ['Normal'])

    # Display overall summary card at the top
    st.markdown(f"""
    <div class="summary-card">
        <h3>📊 Overall Health Summary</h3>
        <div style="display: flex; gap: 2rem;">
            <div><div style="font-size: 2rem; color: #2563eb;">{len(results)}</div><div>Parameters Analyzed</div></div>
            <div><div style="font-size: 2rem; color: #059669;">{len(results) - abnormal_count}</div><div>Normal</div></div>
            <div><div style="font-size: 2rem; color: #d97706;">{abnormal_count}</div><div>Abnormal</div></div>
            <div><div style="font-size: 2rem; color: {'#dc2626' if overall_risk == 'High' else '#d97706' if overall_risk == 'Medium' else '#059669'};">{overall_risk}</div><div>Overall Risk</div></div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Display parameter cards
    grouped_results = {}
    for res in results:
        group = res['group']
        if group not in grouped_results:
            grouped_results[group] = []
        grouped_results[group].append(res)

    for group, params in grouped_results.items():
        st.markdown(f'<div class="group-header">{group}</div>', unsafe_allow_html=True)
        for res in params:
            status_class = f"status-{res['status'].lower()}"
            risk_class = f"risk-{res['risk'].lower()}"
            st.markdown(f'''
            <div class="param-card">
                <h4>{res['param']}: {res['value']} (Reference: {res['min_val']} - {res['max_val']})</h4>
                <div style="display: flex; gap: 1rem;">
                    <span class="{status_class}">{res['status']}</span>
                    <span class="{risk_class}">{res['risk']} Risk</span>
                    <span style="background: #f1f5f9; padding: 0.25rem 0.75rem; border-radius: 20px;">Confidence: {res['confidence']}%</span>
                </div>
                <p>{res['explanation']}</p>
                <details><summary>📋 Reference Ranges</summary><ul><li>Normal: {get_status_ranges(res['param'], res['min_val'], res['max_val'])['Normal']}</li></ul></details>
                <details><summary>❓ Questions</summary><ul>{''.join(f'<li>{q}</li>' for q in res['questions'])}</ul></details>
            </div>
            ''', unsafe_allow_html=True)

def take_care_plan_page():
    if not st.session_state.take_care_plan:
        st.warning("No plan available. Please analyze a report first.")
        return
    st.markdown('<h1 class="main-header">🌱 Take-Care Plan</h1>', unsafe_allow_html=True)
    st.markdown(st.session_state.take_care_plan)
    if st.button("📄 Download Take-Care Plan", type="primary"):
        st.download_button("Save Plan", st.session_state.take_care_plan, file_name="take_care_plan.md", mime="text/markdown")

def help_page():
    st.markdown('<h1 class="main-header">❓ Help / How It Works</h1>', unsafe_allow_html=True)
    st.markdown("""
    <div class="step-container">
        <h3>How It Works - Step by Step</h3>
        <ol>
            <li><strong>Upload Your Report:</strong> Paste text or upload a PDF.</li>
            <li><strong>Get Analysis:</strong> AI analyzes parameters.</li>
            <li><strong>Understand Results:</strong> Simple explanations.</li>
            <li><strong>Follow Take-Care Plan:</strong> Educational guidance.</li>
            <li><strong>Consult Professionals:</strong> Prepare for doctor visits.</li>
        </ol>
    </div>
    """, unsafe_allow_html=True)

def language_page():
    st.markdown('<h1 class="main-header">🌐 Language</h1>', unsafe_allow_html=True)
    language = st.selectbox("Select Language", ["English", "Spanish", "Hindi", "Telugu"])
    st.info(f"Language set to {language}. (Feature coming soon)")

def contact_us_page():
    st.markdown('<h1 class="main-header">📞 Contact MediSimplify AI</h1>', unsafe_allow_html=True)
    st.markdown("We’re here to help you understand how to use MediSimplify AI. Please note: We do not provide medical advice.")
    st.markdown("**Contact Options:**")
    st.markdown("📧 Email: support@medisimplify.ai")
    st.markdown("📝 Contact Form:")
    name = st.text_input("Name")
    email = st.text_input("Email")
    message = st.text_area("Message")
    category = st.selectbox("Category", ["App Help", "Report Upload Issue", "Feedback", "General Question"])
    if st.button("Submit", type="primary"):
        st.success("Message sent! (Feature coming soon)")
    st.markdown("**Footer Note:** For medical concerns, always consult a qualified healthcare professional.")

def privacy_page():
    st.markdown('<h1 class="main-header">🔐 Privacy & Safety</h1>', unsafe_allow_html=True)
    st.markdown("Reports are not stored. No data sharing. Secure processing. AI is for education only. Use simple language, not legal terms.")

def main_app():
    render_navigation()
    if st.session_state.current_page == "Home":
        home_page()
    elif st.session_state.current_page == "Analyze Report":
        analyze_report_page()
    elif st.session_state.current_page == "My Results":
        my_results_page()
    elif st.session_state.current_page == "Take-Care Plan":
        take_care_plan_page()
    elif st.session_state.current_page == "Help":
        help_page()
    elif st.session_state.current_page == "Language":
        language_page()
    elif st.session_state.current_page == "Contact Us":
        contact_us_page()
    elif st.session_state.current_page == "Privacy":
        privacy_page()

# Main logic
if 'show_signup' not in st.session_state:
    st.session_state.show_signup = False

if not st.session_state.logged_in:
    if st.session_state.show_signup:
        signup_page()
    else:
        login_page()
else:
    main_app()
