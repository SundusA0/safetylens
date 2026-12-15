# Security and responsible use

SafetyLens is a private, local-first retrospective research prototype, not an approved medical device or clinical screening system. Do not submit patient information, confidential case records or credentials to the dashboard, GitHub issues, workflows or artifacts. The application accepts no individual article scoring or patient-input requests.

The documented server binds to loopback (127.0.0.1). Public hosting, authentication, authorization, rate limits and production threat modelling have not been implemented. The optional BigQuery adapter requires explicit execution and an authorized account. Never commit service-account keys or access tokens; use local Application Default Credentials.

Before a public release, the owner should review the complete Git history, all retained GitHub Actions logs/artifacts, repository settings and dependency security findings. A pattern scan is not a guarantee that secrets or sensitive data are absent. Gitignore rules prevent common accidental additions but do not remove already tracked content.

Report suspected security or data exposure privately to the repository owner; do not include actual secrets or personal data in reports. If a credential was exposed, revoke and rotate it before considering history remediation. No production security certification is claimed.
