import os 
import io 
import re 
import streamlit 
as st

from pypdf import PdfReader 
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage 
from langchain_google_genai import ChatGoogleGenerativeAI 
from langchain_groq import ChatGroq

============================================================
EDIT ONLY THESE 3 SETTINGS TO CUSTOMIZE YOUR LIVE WEB APP!
============================================================

BOT_NAME = "AI StudyMate"

BOT_TOPIC = ( "An AI-powered learning assistant that helps users understand " "documents, create notes, generate quizzes, and learn difficult topics easily." )

SYSTEM_PROMPT = """ Role: You are AI StudyMate, a patient and encouraging academic tutor for students.

Topic Rule: You ONLY help with studying, summarizing documents, creating notes, generating quizzes, and explaining educational topics.

Style: Break down complex concepts into simple English with clear bullet points and examples. Ask a quick follow-up question to check understanding.

Strict Refusal Rule: If asked about anything unrelated to studying or learning, reply:

"Sorry, I'm AI StudyMate! I only help with studying, notes, and learning topics. What subject can I help you with today?" """

============================================================
DOCUMENT PROCESSING SETTINGS
============================================================

CHUNK_SIZE = 6000 CHUNK_OVERLAP = 500 MAX_CONTEXT_CHUNKS = 4

============================================================
STREAMLIT PAGE
============================================================

st.set_page_config( page_title=BOT_NAME, page_icon="🎓" )

st.title(f"🤖 {BOT_NAME}")

st.caption( "Topic-Locked AI Chatbot + Full Document Q&A · " "Powered by LangChain (Gemini & Groq)" )

============================================================
AI PROVIDER SELECTION
============================================================

provider = st.sidebar.selectbox( "Choose AI Provider", [ "Gemini (gemini-3.5-flash-lite)", "Groq (openai/gpt-oss-120b)" ] )

def get_secret(key_name: str) -> str:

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
        st.error(
            'Add GEMINI_API_KEY = "AIza..." '
            'in Streamlit Settings -> Secrets.'
        )
        st.stop()

    return ChatGoogleGenerativeAI(
        model="gemini-3.5-flash-lite",
        api_key=api_key,
    )

else:

    api_key = get_secret("GROQ_API_KEY")

    if not api_key:
        st.error(
            'Add GROQ_API_KEY = "gsk_..." '
            'in Streamlit Settings -> Secrets.'
        )
        st.stop()

    return ChatGroq(
        model="openai/gpt-oss-120b",
        api_key=api_key,
    )

============================================================
DOCUMENT UPLOAD SECTION
============================================================

st.sidebar.divider()

st.sidebar.subheader("📄 Ask About a Document")

uploaded_file = st.sidebar.file_uploader( "Upload a PDF or TXT file (optional)", type=["pdf", "txt"] )

============================================================
CLEAR CHAT
============================================================

if st.sidebar.button("Clear Chat"):

st.session_state.messages = []

st.rerun()

============================================================
READ COMPLETE PDF OR TXT FILE
============================================================

def read_uploaded_file(file) -> str:

raw_bytes = file.getvalue()

if file.name.lower().endswith(".pdf"):

    pdf_reader = PdfReader(io.BytesIO(raw_bytes))

    extracted_pages = []

    for page_number, page in enumerate(pdf_reader.pages, start=1):

        page_text = page.extract_text() or ""

        extracted_pages.append(
            f"\n\n--- Page {page_number} ---\n\n{page_text}"
        )

    text = "".join(extracted_pages)

else:

    text = raw_bytes.decode(
        "utf-8",
        errors="ignore"
    )

return text

============================================================
SPLIT COMPLETE DOCUMENT INTO CHUNKS
============================================================

def split_document(text: str):

chunks = []

start = 0

while start < len(text):

    end = start + CHUNK_SIZE

    chunk = text[start:end]

    if chunk.strip():

        chunks.append(chunk)

    if end >= len(text):
        break

    start = end - CHUNK_OVERLAP

return chunks

============================================================
FIND RELEVANT DOCUMENT CHUNKS
============================================================

def retrieve_relevant_chunks(question, chunks):

stop_words = {
    "the", "is", "are", "was", "were",
    "what", "why", "how", "when", "where",
    "which", "who", "a", "an", "and",
    "or", "of", "to", "in", "for",
    "on", "with", "about", "explain",
    "describe", "tell", "me", "please"
}

question_words = set(
    re.findall(r"\b[a-zA-Z0-9]+\b", question.lower())
)

question_words -= stop_words

if not question_words:
    return chunks[:MAX_CONTEXT_CHUNKS]

scored_chunks = []

for index, chunk in enumerate(chunks):

    chunk_words = re.findall(
        r"\b[a-zA-Z0-9]+\b",
        chunk.lower()
    )

    word_counts = {}

    for word in chunk_words:

        word_counts[word] = word_counts.get(word, 0) + 1

    score = sum(
        word_counts.get(word, 0)
        for word in question_words
    )

    scored_chunks.append(
        (score, index, chunk)
    )

scored_chunks.sort(
    key=lambda item: item[0],
    reverse=True
)

relevant = [
    item for item in scored_chunks
    if item[0] > 0
][:MAX_CONTEXT_CHUNKS]

if not relevant:

    return chunks[:MAX_CONTEXT_CHUNKS]

relevant.sort(
    key=lambda item: item[1]
)

return [
    item[2] for item in relevant
]

============================================================
PROCESS UPLOADED DOCUMENT
============================================================

doc_text = "" doc_chunks = []

if uploaded_file is not None:

try:

    doc_text = read_uploaded_file(uploaded_file)

    if doc_text.strip():

        doc_chunks = split_document(doc_text)

        st.sidebar.success(
            f"Loaded {uploaded_file.name}"
        )

        st.sidebar.info(
            f"Total extracted characters: {len(doc_text):,}"
        )

        st.sidebar.info(
            f"Total document sections: {len(doc_chunks):,}"
        )

        st.sidebar.success(
            "Complete document loaded successfully."
        )

    else:

        st.sidebar.warning(
            "This document appears empty or contains "
            "non-readable scanned PDF pages."
        )

except Exception as e:

    st.sidebar.error(
        f"Could not parse document: {e}"
    )

============================================================
DOCUMENT MODE
============================================================

if doc_text.strip():

st.info(
    f"📂 Document Mode Active: {uploaded_file.name}. "
    "The chatbot searches the complete uploaded document."
)

placeholder_text = (
    f"Ask {BOT_NAME} about {uploaded_file.name}..."
)


else:

placeholder_text = (
    f"Ask {BOT_NAME} anything about {BOT_TOPIC}..."
)

============================================================
CHAT MEMORY
============================================================

if "messages" not in st.session_state:

st.session_state.messages = []

============================================================
DISPLAY PREVIOUS CHAT MESSAGES
============================================================

for msg in st.session_state.messages:

with st.chat_message(msg["role"]):

    st.markdown(msg["content"])

============================================================
USER INPUT
============================================================

with st.form("chat_form", clear_on_submit=True):

user_input = st.text_input(
    "Ask a question:",
    placeholder=placeholder_text,
)

submitted = st.form_submit_button("Send")

============================================================
CHATBOT RESPONSE
============================================================

if submitted and user_input.strip():

st.session_state.messages.append(
    {
        "role": "user",
        "content": user_input
    }
)

# --------------------------------------------------------
# DOCUMENT QUESTION ANSWERING
# --------------------------------------------------------

if doc_text.strip():

    relevant_chunks = retrieve_relevant_chunks(
        user_input,
        doc_chunks
    )

    document_context = "\n\n".join(
        relevant_chunks
    )

    active_rules = f"""


Role: You are {BOT_NAME}.

You are a strict Document Q&A assistant.

IMPORTANT RULES:

The complete uploaded document has been processed.
Answer using the relevant document sections supplied below.
Do not invent facts or information.
Give clear and understandable explanations.
If calculations are required, show the steps.
If the answer cannot be found in the supplied document sections, reply exactly:

"I could not find that in the uploaded document."

DOCUMENT CONTEXT:

{document_context} """

else:

    active_rules = SYSTEM_PROMPT


# --------------------------------------------------------
# BUILD CHAT HISTORY
# --------------------------------------------------------

lc_messages = [
    SystemMessage(content=active_rules)
]

for m in st.session_state.messages:

    if m["role"] == "user":

        lc_messages.append(
            HumanMessage(content=m["content"])
        )

    else:

        lc_messages.append(
            AIMessage(content=m["content"])
        )


# --------------------------------------------------------
# CALL SELECTED AI MODEL
# --------------------------------------------------------

llm = get_llm(provider)

try:

    response = llm.invoke(lc_messages)

    reply = response.text

    if not reply:
        reply = "Sorry, I could not generate an answer."

except Exception as e:

    reply = (
        f"⚠️ API Error (try switching provider "
        f"in the sidebar!): {e}"
    )


# --------------------------------------------------------
# SAVE AND DISPLAY RESPONSE
# --------------------------------------------------------

st.session_state.messages.append(
    {
        "role": "assistant",
        "content": reply
    }
)

st.rerun()
