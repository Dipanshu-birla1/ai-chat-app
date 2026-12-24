import os
from datetime import datetime, timezone

import streamlit as st
from openai import OpenAI

st.set_page_config(
    page_title="AI Chat Workspace",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stApp {
        background-color: #FAFAFA;
        color: #111827;
        font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", sans-serif;
    }
    .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 960px;
    }
    section[data-testid="stSidebar"] {
        background-color: #FFFFFF;
        border-right: 1px solid #E5E7EB;
    }
    .page-header {
        border-bottom: 1px solid #E5E7EB;
        padding-bottom: 1rem;
        margin-bottom: 1.5rem;
    }
    .page-kicker {
        font-size: 0.74rem;
        font-weight: 600;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: #0F766E;
        margin-bottom: 0.25rem;
    }
    .page-title {
        font-size: 1.75rem;
        font-weight: 700;
        color: #111827;
        margin: 0;
        line-height: 1.2;
    }
    .page-subtitle {
        font-size: 0.94rem;
        color: #4B5563;
        margin-top: 0.35rem;
        margin-bottom: 0;
    }
    div[data-testid="stChatMessage"] {
        background-color: #FFFFFF;
        border: 1px solid #E5E7EB;
        border-radius: 6px;
        padding: 0.9rem 1.1rem;
        margin-bottom: 0.75rem;
    }
    .meta-card {
        background-color: #F9FAFB;
        border: 1px solid #E5E7EB;
        border-radius: 6px;
        padding: 0.75rem 0.9rem;
        margin-top: 0.5rem;
    }
    .meta-label {
        font-size: 0.72rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: #6B7280;
    }
    .meta-value {
        font-size: 1.2rem;
        font-weight: 700;
        color: #111827;
        margin-top: 0.15rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def resolve_api_key(user_key: str) -> str:
    if user_key.strip():
        return user_key.strip()
    env_key = os.getenv("OPENAI_API_KEY", "").strip()
    if env_key:
        return env_key
    try:
        return str(st.secrets.get("OPENAI_API_KEY", "")).strip()
    except Exception:
        return ""


def format_markdown_export(messages: list[dict], model_name: str) -> str:
    lines = [
        f"# AI Chat Transcript ({model_name})",
        f"Exported: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}",
        "",
    ]
    for msg in messages:
        role = msg["role"].capitalize()
        lines.append(f"## {role}")
        lines.append(msg["content"])
        lines.append("")
    return "\n".join(lines)


if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    st.subheader("Workspace Settings")
    user_api_key = st.text_input(
        "OpenAI API Key",
        type="password",
        placeholder="sk-...",
        help="Uses OPENAI_API_KEY environment variable or Streamlit secrets if left blank.",
    )
    model_name = st.selectbox(
        "Model",
        ["gpt-4o-mini", "gpt-4o", "gpt-4.1-mini"],
        index=0,
    )
    temperature = st.slider("Temperature", 0.0, 1.5, 0.7, 0.05)
    max_tokens = st.slider("Max Output Tokens", 256, 4096, 1024, 128)
    system_prompt = st.text_area(
        "System Instructions",
        value="You are a concise, accurate AI engineering assistant.",
        height=110,
    )

    col_a, col_b = st.columns(2)
    with col_a:
        if st.button("Clear Chat", use_container_width=True):
            st.session_state.messages = []
            st.rerun()
    with col_b:
        transcript = format_markdown_export(st.session_state.messages, model_name)
        st.download_button(
            "Export MD",
            data=transcript,
            file_name="chat_transcript.md",
            mime="text/markdown",
            disabled=len(st.session_state.messages) == 0,
            use_container_width=True,
        )

    st.divider()
    st.markdown(
        f'<div class="meta-card"><div class="meta-label">Session Turns</div><div class="meta-value">{len(st.session_state.messages)}</div></div>',
        unsafe_allow_html=True,
    )

st.markdown(
    """
    <div class="page-header">
        <div class="page-kicker">Conversational Assistant</div>
        <h1 class="page-title">AI Chat Workspace</h1>
        <p class="page-subtitle">Streaming OpenAI chat interface with configurable system instructions and transcript export.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

api_key = resolve_api_key(user_api_key)
if not api_key:
    st.info("Provide an OpenAI API key in the sidebar or configure OPENAI_API_KEY in environment secrets to start chatting.")

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

prompt = st.chat_input("Send a message...")

if prompt:
    if not api_key:
        st.warning("An OpenAI API key is required before sending a message.")
    else:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        payload = [{"role": "system", "content": system_prompt.strip()}]
        payload.extend(
            {"role": m["role"], "content": m["content"]}
            for m in st.session_state.messages
        )

        with st.chat_message("assistant"):
            try:
                client = OpenAI(api_key=api_key)
                stream = client.chat.completions.create(
                    model=model_name,
                    messages=payload,
                    temperature=temperature,
                    max_tokens=max_tokens,
                    stream=True,
                )

                def token_generator():
                    for chunk in stream:
                        delta = chunk.choices[0].delta.content if chunk.choices else None
                        if delta:
                            yield delta

                full_reply = st.write_stream(token_generator())
                st.session_state.messages.append(
                    {"role": "assistant", "content": full_reply}
                )
            except Exception as exc:
                st.error(f"OpenAI request failed: {exc}")
