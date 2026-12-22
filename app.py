from __future__ import annotations

import json
from datetime import datetime, timezone

import streamlit as st
from openai import (
    APIConnectionError,
    APIError,
    AuthenticationError,
    OpenAI,
    RateLimitError,
)

APP_NAME = "AI Chat Studio"
DEFAULT_MODEL = "gpt-4o-mini"
DEFAULT_INSTRUCTIONS = (
    "You are a helpful, accurate assistant. "
    "Be clear and practical. State uncertainty when relevant."
)
MAX_HISTORY_MESSAGES = 40
MAX_INPUT_CHARS = 20_000

st.set_page_config(
    page_title=APP_NAME,
    page_icon=None,
    layout="wide",
    initial_sidebar_state="expanded",
)

# Keep styling restrained and dependency-free. No external fonts, images, or scripts.
st.markdown(
    """
    <style>
      :root { color-scheme: dark; }
      .stApp { background: #101318; color: #E8EAED; }
      [data-testid="stSidebar"] {
        background: #151A21;
        border-right: 1px solid #2B313A;
      }
      [data-testid="stHeader"] { background: rgba(16, 19, 24, .92); }
      .block-container {
        max-width: 1080px;
        padding-top: 2.1rem;
        padding-bottom: 4rem;
      }
      .brand {
        font-size: .78rem;
        font-weight: 700;
        letter-spacing: .14em;
        color: #AAB4C2;
        margin: .2rem 0 .35rem;
      }
      .brand-rule { border-top: 1px solid #303741; margin: 1rem 0 1.2rem; }
      .page-title {
        font-size: clamp(1.8rem, 3vw, 2.45rem);
        line-height: 1.15;
        letter-spacing: -.045em;
        font-weight: 650;
        color: #F3F5F7;
        margin: 0 0 .55rem;
      }
      .page-subtitle {
        color: #AAB4C2;
        font-size: .98rem;
        margin: 0 0 1.5rem;
        max-width: 720px;
      }
      .section-heading {
        color: #DCE2EA;
        font-size: .83rem;
        font-weight: 650;
        letter-spacing: .04em;
        margin: .4rem 0 .55rem;
      }
      .notice {
        background: #1A222D;
        border: 1px solid #354252;
        border-radius: 8px;
        padding: .85rem 1rem;
        color: #C7D0DC;
        font-size: .88rem;
        line-height: 1.5;
        margin: .8rem 0 1.1rem;
      }
      div[data-testid="stChatMessage"] {
        background: #171D25;
        border: 1px solid #2C3541;
        border-radius: 9px;
        padding: 1rem 1.1rem;
        margin-bottom: .75rem;
      }
      div[data-testid="stChatInput"] {
        border-color: #465363;
        border-radius: 9px;
      }
      .stButton button, .stDownloadButton button, .stFormSubmitButton button {
        border-radius: 7px;
        min-height: 2.45rem;
        font-weight: 600;
      }
      .stButton button[kind="primary"], .stFormSubmitButton button[kind="primary"] {
        background: #D8E2F0;
        color: #111820;
        border: 1px solid #D8E2F0;
      }
      .stButton button[kind="secondary"], .stDownloadButton button {
        border: 1px solid #465363;
      }
      div[data-testid="stTextInput"] input,
      div[data-testid="stTextArea"] textarea {
        background: #11161D;
      }
      .muted { color: #96A2B1; font-size: .78rem; }
      hr { border-color: #303741 !important; }
      footer { visibility: hidden; }
    </style>
    """,
    unsafe_allow_html=True,
)

def initialise_state() -> None:
    defaults = {
        "messages": [],
        "api_key": "",
        "api_connected": False,
        "model": DEFAULT_MODEL,
        "temperature": 0.4,
        "max_tokens": 1200,
        "instructions": DEFAULT_INSTRUCTIONS,
        "last_error": "",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def disconnect_key() -> None:
    st.session_state.api_key = ""
    st.session_state.api_connected = False


def make_export(messages: list[dict]) -> bytes:
    payload = {
        "application": APP_NAME,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "messages": messages,
    }
    return json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")


def friendly_api_error(exc: Exception) -> str:
    if isinstance(exc, AuthenticationError):
        return (
            "OpenAI rejected this key. Check that it is correct, active, and "
            "authorized for API use. Reconnect with a valid key."
        )
    if isinstance(exc, RateLimitError):
        return (
            "The OpenAI account reached a rate or usage limit. Check API billing, "
            "available credit, and project limits."
        )
    if isinstance(exc, APIConnectionError):
        return (
            "The app could not connect to OpenAI. Check the deployment's network "
            "connection and try again."
        )
    if isinstance(exc, APIError):
        return (
            "OpenAI returned an API error. Check model access and request settings, "
            "then try again."
        )
    return "The request failed unexpectedly. Try again. Do not share your API key in a support message."


initialise_state()

# Sidebar: BYOK and request settings.
with st.sidebar:
    st.markdown('<div class="brand">AI CHAT STUDIO</div>', unsafe_allow_html=True)
    st.caption("A focused interface for conversational AI.")
    st.markdown('<div class="brand-rule"></div>', unsafe_allow_html=True)

    st.markdown('<div class="section-heading">API connection</div>', unsafe_allow_html=True)
    st.caption("Use an API key from your own OpenAI account.")
    if st.session_state.api_connected and st.session_state.api_key:
        st.success("API key connected for this session.")
        if st.button("Disconnect key", use_container_width=True):
            disconnect_key()
            st.rerun()
    else:
        with st.form("connect_api_key", clear_on_submit=True):
            candidate_key = st.text_input(
                "OpenAI API key",
                type="password",
                placeholder="Paste your API key",
                help="The key is used by this app to send requests to OpenAI.",
            )
            submitted = st.form_submit_button(
                "Connect key",
                type="primary",
                use_container_width=True,
            )
        if submitted:
            candidate_key = candidate_key.strip()
            if candidate_key.startswith("sk-") and len(candidate_key) >= 20:
                st.session_state.api_key = candidate_key
                st.session_state.api_connected = True
                st.session_state.last_error = ""
                st.rerun()
            else:
                st.error("That does not look like an OpenAI API key. Check it and try again.")

    st.markdown(
        """
        <div class="notice">
          <strong>Key handling</strong><br>
          Your key is held in this active app session and is not written to this
          app's chat database, exports, or source files. This Streamlit app runs
          on a server: your key passes through that server before reaching OpenAI.
          Only enter a key if you trust the person operating this deployment.
          Use HTTPS.
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div class="brand-rule"></div>', unsafe_allow_html=True)
    st.markdown('<div class="section-heading">Request settings</div>', unsafe_allow_html=True)
    st.session_state.model = st.text_input(
        "Model",
        value=st.session_state.model,
        help="Enter a model available to your OpenAI API project. Default: gpt-4o-mini.",
    ).strip() or DEFAULT_MODEL
    st.session_state.temperature = st.slider(
        "Temperature",
        min_value=0.0,
        max_value=1.0,
        value=float(st.session_state.temperature),
        step=0.1,
        help="Lower values are more consistent; higher values are more varied.",
    )
    st.session_state.max_tokens = st.select_slider(
        "Maximum response tokens",
        options=[512, 800, 1200, 2000, 3000],
        value=st.session_state.max_tokens,
    )
    st.session_state.instructions = st.text_area(
        "System instructions",
        value=st.session_state.instructions,
        height=130,
        max_chars=4000,
    )
    st.markdown('<div class="brand-rule"></div>', unsafe_allow_html=True)
    if st.button("New conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.last_error = ""
        st.rerun()
    if st.button("Clear conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.last_error = ""
        st.rerun()
    st.caption("Conversation history exists only in this active browser session.")

# Main content.
st.markdown('<div class="page-title">AI Chat Studio</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="page-subtitle">A straightforward workspace for asking questions, '
    'working through ideas, and getting useful answers.</div>',
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="notice">
      <strong>Bring your own API key.</strong> This project does not use an API key
      owned by the developer. You provide your own key and are responsible for
      charges incurred by your OpenAI account. ChatGPT subscriptions and API
      billing are separate.
    </div>
    """,
    unsafe_allow_html=True,
)

# Existing transcript remains visible even when disconnected.
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if not st.session_state.api_connected or not st.session_state.api_key:
    st.info("Connect your OpenAI API key in the sidebar to start a conversation.")
    st.stop()

prompt = st.chat_input("Write a message...")
if prompt:
    prompt = prompt.strip()
    if not prompt:
        st.stop()
    if len(prompt) > MAX_INPUT_CHARS:
        st.error(f"Please keep each message under {MAX_INPUT_CHARS:,} characters.")
        st.stop()

    st.session_state.messages.append({"role": "user", "content": prompt})
    # Bound context size to keep requests predictable.
    history = st.session_state.messages[-MAX_HISTORY_MESSAGES:]

    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        try:
            client = OpenAI(
                api_key=st.session_state.api_key,
                timeout=60.0,
                max_retries=1,
            )
            request_messages = [
                {"role": "system", "content": st.session_state.instructions.strip()}
            ]
            request_messages.extend(history)
            stream = client.chat.completions.create(
                model=st.session_state.model,
                messages=request_messages,
                temperature=st.session_state.temperature,
                max_tokens=st.session_state.max_tokens,
                stream=True,
            )
            response_text = st.write_stream(stream)
            if response_text:
                st.session_state.messages.append(
                    {"role": "assistant", "content": response_text}
                )
            st.session_state.last_error = ""
        except (AuthenticationError, RateLimitError, APIConnectionError, APIError) as exc:
            st.session_state.last_error = friendly_api_error(exc)
            st.error(st.session_state.last_error)
        except Exception:
            st.session_state.last_error = friendly_api_error(Exception())
            st.error(st.session_state.last_error)

# Export controls. Nothing is automatically saved to a server-side database.
if st.session_state.messages:
    st.markdown("---")
    st.markdown('<div class="section-heading">Export conversation</div>', unsafe_allow_html=True)
    markdown_text = "\n\n".join(
        f"## {item['role'].title()}\n\n{item['content']}"
        for item in st.session_state.messages
    )
    left, right = st.columns(2)
    with left:
        st.download_button(
            "Download Markdown",
            data=markdown_text.encode("utf-8"),
            file_name="ai-chat-studio-conversation.md",
            mime="text/markdown",
            use_container_width=True,
        )
    with right:
        st.download_button(
            "Download JSON",
            data=make_export(st.session_state.messages),
            file_name="ai-chat-studio-conversation.json",
            mime="application/json",
            use_container_width=True,
        )

st.markdown("---")
st.caption(
    "AI Chat Studio is an independent demo application. OpenAI API access, model "
    "availability, and usage charges are controlled by OpenAI and the key owner."
)
