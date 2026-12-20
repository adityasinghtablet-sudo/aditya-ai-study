# 🤖 CodeBhai — Multi-Provider AI Chatbot + Document Q&A (LangChain + Streamlit)

A topic-locked AI web application built during **SAARTHI (PARTHA DTU)** using pure Python. Now featuring a document assistant!

## Features
- **Zero Vendor Lock-In (LangChain):** Switch live between **Google Gemini** (`gemini-3.5-flash-lite`) and **Groq Free AI** (`openai/gpt-oss-120b`) from the sidebar.
- **Document Q&A (`pypdf`):** Upload any PDF or TXT document (up to 15,000 characters) via `st.sidebar.file_uploader` and ask context-specific questions.
- **Persistent Chat Memory & Clear Button:** Uses `st.session_state` to preserve conversations, with a one-click `Clear Chat` button in the sidebar.
- **Rate-Limit Safe UI:** Wraps inputs in `st.form` and loads API keys securely via `st.secrets`.

## Tech Stack
- Python · LangChain · Streamlit · pypdf · GitHub · Streamlit Community Cloud

## Setup (Streamlit Community Cloud)
1. Fork or use this repository.
2. Deploy `app.py` on [share.streamlit.io](https://share.streamlit.io).
3. Add your keys under **Settings → Secrets**:
   ```toml
   GEMINI_API_KEY = "AIza..."
   GROQ_API_KEY = "gsk_..."
   ```
