# Security Policy

## Supported Versions

The `main` branch is the actively maintained development branch.

## Reporting a Vulnerability

Please do not disclose security issues publicly before they are fixed.

Open a private security advisory on GitHub if the repository has that feature enabled, or contact the project maintainer through the repository owner profile.

When reporting, include:

- Affected version or commit.
- Reproduction steps.
- Impact assessment.
- Any relevant logs with secrets removed.

## Secret Handling

Do not commit real values for:

- API keys.
- Admin tokens.
- Cookies or browser storage state.
- SQLite databases containing personal data.
- Runtime logs.

Use `backend/.env.example` as the template and keep real `.env` files local.
