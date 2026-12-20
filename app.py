import os
import io
import streamlit as st
from pypdf import PdfReader
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_groq import ChatGroq

# ============================================================
# EDIT ONLY THESE 3 SETTINGS TO CUSTOMIZE YOUR LIVE WEB APP!
# ============================================================
BOT_NAME = "AI StudyMate"
BOT_TOPIC = "An AI-powered learning assistant that helps users understand documents, create notes, generate quizzes, and learn difficult topics easily."
SYSTEM_PROMPT = """
Role: You are AI StudyMate, a patient and encouraging academic tutor for students.
Topic Rule: You ONLY help with studying, summarizing documents, creating notes, generating quizzes, and explaining educational topics.
Style: Break down complex concepts into simple English with clear bullet points and examples. Ask a quick follow-up question to check understanding.
Strict Refusal Rule: If asked about anything unrelated to studying or learning, reply:
"Sorry, I'm AI StudyMate! I only help with studying, notes, and learning topics. What subject can I help you with today?"
"""
MAX_DOC_CHARS = 15000

st.set_page_config(page_title="AI StudyMate", page_icon="🎓", layout="wide")

st.markdown("""
<style>
    /* Hide Streamlit header, footer, and deploy button */
    #MainMenu, footer, header {visibility: hidden;}
    
    /* Center and constrain chat width like ChatGPT/Claude */
    .block-container {
        max-width: 850px;
        padding-top: 2rem;
        padding-bottom: 5rem;
    }

    /* Style chat message containers */
    [data-testid="stChatMessage"] {
        background-color: #1E293B;
        border: 1px solid #334155;
        border-radius: 14px;
        padding: 1rem 1.25rem;
        margin-bottom: 0.75rem;
        box-shadow: 0 2px 6px rgba(0,0,0,0.15);
    }

    /* Differentiate user messages */
    [data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {
        background-color: #1E1B4B;
        border-color: #4338CA;
    }

    /* Polish sidebar buttons */
    .stButton > button {
        width: 100%;
        border-radius: 8px;
        font-weight: 500;
        transition: all 0.2s ease;
    }
</style>
""", unsafe_allow_html=True)

# Sidebar dropdown to switch providers live
provider = st.sidebar.selectbox(
    "Choose AI Provider",
    ["Gemini (gemini-3.5-flash-lite)", "Groq (openai/gpt-oss-120b)"],
)

def get_secret(key_name: str) -> str:
    """Works both in Colab preview (os.getenv) and Streamlit Cloud (st.secrets)."""
    val = os.getenv(key_name)
    if val:
        return val
    try:
        return st.secrets.get(key_name, "")
    except Exception:
        return ""

def get_llm(selected_provider: str):
    if selected_provider.startswith("Gemini"):
        api_key = get_secret("GEMINI_API_KEY")
        if not api_key:
            st.error('Add GEMINI_API_KEY = "AIza..." in Streamlit Settings -> Secrets.')
            st.stop()
        return ChatGoogleGenerativeAI(
            model="gemini-3.5-flash-lite",
            api_key=api_key,
        )
    else:
        api_key = get_secret("GROQ_API_KEY")
        if not api_key:
            st.error('Add GROQ_API_KEY = "gsk_..." in Streamlit Settings -> Secrets.')
            st.stop()
        return ChatGroq(
            model="openai/gpt-oss-120b",
            api_key=api_key,
        )
        # Fallback model if needed:
        # return ChatGroq(model="qwen/qwen3.8-27b", api_key=api_key, reasoning_format="hidden")

# Sidebar Document Q&A Section
st.sidebar.divider()
st.sidebar.subheader("📄 Ask About a Document")
uploaded_file = st.sidebar.file_uploader("Upload a PDF or TXT file (optional)", type=["pdf", "txt"])

if st.sidebar.button("Clear Chat"):
    st.session_state.messages = []
    st.rerun()

def read_uploaded_file(file) -> tuple[str, bool]:
    try:
        raw_bytes = file.getvalue()
        if file.name.endswith(".pdf"):
            pdf_reader = PdfReader(io.BytesIO(raw_bytes))
            text = "".join([page.extract_text() or "" for page in pdf_reader.pages])
        else:
            text = raw_bytes.decode("utf-8", errors="ignore")

        was_trimmed = False
        if len(text) > MAX_DOC_CHARS:
            text = text[:MAX_DOC_CHARS]
            was_trimmed = True
        return text, was_trimmed
    except Exception as e:
        raise e

doc_text = ""
if uploaded_file is not None:
    try:
        doc_text, was_trimmed = read_uploaded_file(uploaded_file)
        if doc_text.strip():
            st.sidebar.success(f"Loaded {uploaded_file.name} ({len(doc_text):,} chars)")
            if was_trimmed:
                st.sidebar.caption(f"⚠️ Document trimmed to the first {MAX_DOC_CHARS:,} characters.")
        else:
            st.sidebar.warning("This document appears to be empty or contains only non-readable scanned image PDF text.")
    except Exception as e:
        st.sidebar.error(f"Could not parse document: {e}")

if doc_text.strip():
    st.info(f"📂 **Document Mode Active**: {uploaded_file.name}. Your chatbot will answer based only on this file.")
    placeholder_text = f"Ask {BOT_NAME} about {uploaded_file.name}..."
else:
    placeholder_text = f"Ask {BOT_NAME} anything about {BOT_TOPIC}..."

# 1. Keep chat memory alive across Streamlit reruns
if "messages" not in st.session_state:
    st.session_state.messages = []

# 2. Show past chat bubbles
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# 3. Wrap input in st.form so accidental clicks do not waste API calls
with st.form("chat_form", clear_on_submit=True):
    user_input = st.text_input(
        "Ask a question:",
        placeholder=placeholder_text,
    )
    submitted = st.form_submit_button("Send")

# 4. Call LangChain and read .text (clean string on both Gemini 3.5+ and Groq)
if submitted and user_input.strip():
    st.session_state.messages.append({"role": "user", "content": user_input})

    if doc_text.strip():
        active_rules = f"""
        Role: You are {BOT_NAME}.
        Topic Rule: You are a strict Document Q&A assistant. You ONLY answer based on the provided context below.
        Context: {doc_text}
        Style: Keep your answers friendly, simple, and direct.
        Refusal Rule: If the user's question cannot be answered using the provided context, reply exactly with:
        "I could not find that in the uploaded document."
        """
    else:
        active_rules = SYSTEM_PROMPT

    lc_messages = [SystemMessage(content=active_rules)]
    for m in st.session_state.messages:
        if m["role"] == "user":
            lc_messages.append(HumanMessage(content=m["content"]))
        else:
            lc_messages.append(AIMessage(content=m["content"]))

    llm = get_llm(provider)
    try:
        reply = llm.invoke(lc_messages).text
    except Exception as e:
        reply = f"⚠️ API Error (try switching provider in the sidebar!): {e}"

    st.session_state.messages.append({"role": "assistant", "content": reply})
    st.rerun()
