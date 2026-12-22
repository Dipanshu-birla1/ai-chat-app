# Deployment checklist

## Before publishing

- [ ] Review the complete Git diff and confirm it contains no API keys, credentials, personal data, or local database files.
- [ ] Confirm `.env` and `.streamlit/secrets.toml` are ignored by Git.
- [ ] If any real key was committed previously, revoke it and issue a new key.
- [ ] Install the pinned dependencies in a clean environment.
- [ ] Run `python -m py_compile app.py`.
- [ ] Run the app locally and test a valid key, invalid key, provider quota error, network failure, disconnect, and exports.
- [ ] Verify that no API key or prompt is written to application logs.
- [ ] Deploy behind HTTPS.
- [ ] Add hosting-level request limits, concurrency limits, and abuse controls.
- [ ] Publish a privacy notice explaining that keys and prompts pass through the server.
- [ ] Review hosting provider data handling and session lifecycle.

## Public launch gate

Do not describe this repository as enterprise-ready or fully production-hardened until authentication/abuse controls, monitoring, dependency scanning, automated tests, operational ownership, and a security review are complete.
