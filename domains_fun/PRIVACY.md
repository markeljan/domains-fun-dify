# Privacy for domains.fun Domain Research

Effective December 26, 2026. This notice covers the Dify plugin by markeljan.

## What goes where

Each invocation uses one of three fixed HTTPS endpoints at domains.fun.

| Tool | Request | Purpose |
| --- | --- | --- |
| Check resale evidence | POST `/api/v1/plan?evidence=summary` with the normalized public domain | Estimate a USD range, compare reported sales and suggest possible audiences. |
| Compare annual renewal costs | GET `/api/v1/renewal-prices` without parameters | Read the public standard price table. The quantities and selected extensions stay inside the workflow. |
| Find domains by use case | GET `/api/v1/listings` with the public topic and a limit of five | Find current public listings. Topics are part of the request URL and may appear in network logs. |

The plugin sends its name and version in a user agent. It does not forward a Dify user ID, conversation, credentials, cookies, account information or your portfolio to domains.fun. The remote service receives the connecting runtime's network address for request processing and abuse prevention. The plugin never visits a submitted domain, follows a redirect or requests personal details. A link opens only if someone chooses to follow it.

## Retention and service providers

The plugin does not maintain its own logs, files, database or persistent session for lookups. It processes inputs and responses in memory. The public API uses IP-based request limits and may keep aggregate usage counts for up to 90 days. These counts omit inputs, outputs, IP addresses and user IDs. A lookup does not create a domains.fun account or save a private portfolio. Broader infrastructure logs can include request metadata under the providers' policies.

[Vercel](https://vercel.com/legal/privacy-notice) hosts domains.fun, [Neon](https://neon.com/privacy-policy) hosts application data and [Cloudflare](https://www.cloudflare.com/privacypolicy/) provides DNS. The service uses general pricing feeds. These three tool requests do not initiate a DNS lookup of the submitted name or send it to a registrar. See the [domains.fun privacy policy](https://domains.fun/privacy) for details.

Your Dify operator, workflow, network proxy and connected model providers can separately process or store inputs, outputs and execution history. Review those policies and retention settings. Use only non-confidential public terms or authorized public domain names. Do not enter credentials, personal data or private project information.

## Your choices

Only invoke tools whose data flows you accept. Remove the tool to stop future requests. Contact your Dify administrator about workflow history. For questions or access, correction and deletion requests concerning domains.fun, email [privacy@domains.fun](mailto:privacy@domains.fun). Cloudflare routes our inbound mail to a [Google](https://policies.google.com/privacy) inbox. Avoid including secrets in any support message.
