# Security policy

## Supported version

Sortex.AI is currently in active development. Security fixes are applied to the latest code on the default branch.

## Reporting a vulnerability

Please do not disclose exploitable vulnerabilities in a public issue. Use GitHub's **Security advisories > Report a vulnerability** feature when it is enabled for the repository. If private reporting is not available, contact the repository owner privately before publishing details.

Include:

- affected component and version or commit;
- reproduction steps or a minimal proof of concept;
- expected impact;
- suggested mitigation, if known.

Do not include real customer documents, access tokens, private keys, or production data.

## Deployment responsibilities

Before exposing Sortex.AI to a network:

- replace all development credentials and rotate the seeded admin password;
- provide a cryptographically random JWT secret;
- terminate TLS with valid certificates;
- restrict PostgreSQL, Redis, MinIO, and Ollama to private networks;
- sandbox document parsing and model/tool execution;
- configure backups, retention, monitoring, and dependency scanning;
- review uploaded documents and extracted data according to applicable privacy and compliance requirements.
