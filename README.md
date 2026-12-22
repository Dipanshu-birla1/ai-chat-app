# AI Chat Studio

A minimal, session-based conversational AI application built with Streamlit and the OpenAI API. It uses a **Bring Your Own Key (BYOK)** model: each visitor supplies their own OpenAI API key.

## Product decisions

- No developer-owned OpenAI key is required or configured.
- API keys are held in Streamlit session state and are not deliberately written to a database, export, source file, or application log.
- Conversations are kept in the active Streamlit session only. They are not persisted to SQLite or another server-side database.
- Visitors can configure the model, temperature, response limit, and system instructions.
- Responses stream to the interface.
- Conversations can be exported as Markdown or JSON.
- The interface uses built-in typography and a restrained visual system. It does not load external fonts, images, or JavaScript.

## Run locally on Windows

Python 3.10 or newer is recommended.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

Open the local URL printed by Streamlit. Add your own OpenAI API key in the sidebar, connect it, and send a message.

## API key, billing, and privacy

- A ChatGPT subscription does not include API credits. OpenAI API billing is separate.
- Each visitor is responsible for the API usage and charges associated with their own key.
- The key is entered into the Streamlit frontend, transmitted to the Streamlit server, and used by that server to call OpenAI. HTTPS protects data in transit; it does not make the server operator unable to access data processed by the server.
- Do not enter an API key unless you trust the operator of the deployed website. The operator must not log, inspect, copy, or retain visitor keys.
- The app does not intentionally persist keys or chat messages to disk. Streamlit session state is server-side runtime memory and may be lost when a session ends or the process restarts.
- Do not share screenshots, browser recordings, or support logs that reveal your key.
- Disconnecting clears the key from the current Streamlit session. It cannot guarantee immediate memory erasure from the Python process.

## Public deployment: important limitations

This repository is a demonstration application, **not a fully hardened multi-tenant production service**. Before opening it to unrestricted public traffic, an operator should complete a security and operational review, including:

1. Authentication or abuse controls appropriate to the audience.
2. Per-session request limits and concurrency limits to protect server resources.
3. Reverse-proxy request-size limits and HTTPS enforcement.
4. A documented privacy notice, retention policy, and incident-response process.
5. Dependency vulnerability scanning and a supported dependency update process.
6. Automated tests and deployment smoke tests.
7. Monitoring for availability and errors without logging secrets or full user prompts.
8. Review of the hosting provider's session, memory, and data-processing behavior.

BYOK reduces the risk of the developer paying for visitors' model usage. It does **not** make visitor API keys invisible to the server operator, prevent all abuse, or provide user identity and data isolation on its own.

## Before pushing to GitHub

- Confirm that no real API key is present in the repository, commit history, screenshots, or deployment configuration.
- If a real key was ever committed, revoke it in the OpenAI dashboard and create a replacement.
- Keep `.env`, `.streamlit/secrets.toml`, virtual environments, and local data out of Git.
- Never ask users to post API keys in GitHub issues or public messages.

## Project structure

```text
ai-chat-studio/
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── DEPLOYMENT-CHECKLIST.md
└── .streamlit/
    └── config.toml
```

## Technology

- Python
- Streamlit
- OpenAI Python SDK
