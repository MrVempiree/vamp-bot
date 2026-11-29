# Security Policy

## Supported Versions

| Version | Supported |
| ------- | --------- |
| latest `main` | :white_check_mark: |

Only the latest commit on `main` is supported. Older snapshots are not maintained.

## Reporting a Vulnerability

**Do not open a public issue for a security vulnerability.**

Email **mrvempiree@gmail.com** with:

- what the vulnerability is and where it is (`vamp-bot — chat-bot framework and offline simulator`),
- steps to reproduce it,
- the impact you believe it has.

You will get an acknowledgement, and a fix or a mitigation plan once the report is confirmed. Please give a reasonable time to fix before disclosing publicly.

## Scope

This policy covers vulnerabilities in this repository's own code, including the simulator, command router, middleware and rate limiting. The simulator runs fully offline; never connect a bot built on this framework to a service or group without that service's permission.
