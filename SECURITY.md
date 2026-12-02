# Security Policy

## Supported version

Security fixes are applied to the latest code on the default branch.

## Reporting a vulnerability

Please do not publish API keys, credentials, private user data, or an exploitable vulnerability in a public issue. Use GitHub's private vulnerability reporting feature for this repository if it is enabled. Otherwise, contact the repository maintainer privately through GitHub.

## Secret handling

- Store GROQ_API_KEY in Streamlit Community Cloud App Settings → Secrets or in a local .streamlit/secrets.toml file that is excluded from Git.
- Never commit secrets, paste them into issue reports, or include them in screenshots.
- If a key may have been exposed, revoke it at the provider and create a replacement.
- When generation is explicitly enabled, the user brief and curated recipe evidence are sent to Groq. Do not submit personal or sensitive information.
- The app intentionally does not display raw provider exceptions or API credentials.
- Public Groq generation is disabled by default. Enabling GROQ_PUBLIC_DEMO_ENABLED allows visitors to use the configured server-side API key; the app has no global authentication or global request-rate limiter, so enable it only with appropriate provider-side limits and monitoring.

## Scope and safety

This project is a recipe-retrieval portfolio demo. It does not authenticate users, store personal profiles, verify allergens, calculate nutrition, or provide medical dietary advice.
