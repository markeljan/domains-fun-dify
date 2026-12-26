# domains.fun Domain Research

Estimate the carrying cost of a shortlist, check the evidence for a resale range, or find domains listed for a public use case. The three tools work independently. They require no account, API key or registrar credentials.

## Install and connect

1. Use Dify 1.10 or later with plugin support. Choose the **domains.fun Domain Research** tool provider by **markeljan** if it is available in your Marketplace. For local evaluation, use the [release package](https://github.com/markeljan/domains-fun-dify/releases) through Plugins → Install Plugin → Local Package if your workspace allows unsigned packages. Check the release checksum. Leave your workspace's signature policy in place.
2. Allow outbound HTTPS to `domains.fun` on port 443 from the plugin runtime. Installation also needs the usual Python dependency access. Dify runs the Python 3.12 entry point.
3. Add the desired tool to a workflow. Map one string from a User Input node to its parameter. Connect the tool's text to the Output node or inspect the JSON for a downstream step. No model is needed for a direct lookup.

## Examples

| Tool | Example input | What you get |
| --- | --- | --- |
| Compare annual renewal costs (`renewal_budget`) | `counts` = `com:3, ai:1, co.uk:2` | Annual standard Porkbun rates, quantities and a USD subtotal. Counts stay in the workflow. |
| Check resale evidence (`domain_evidence`) | `domain` = `roastclub.com` | A USD range, evidence rating, count and median of similar reported sales, and possible audiences. |
| Find domains by use case (`find_domains`) | `topic` = `AI animation` | Up to five public domains.fun listings with asking prices when published and links for manual review. |

**Try a renewal check first.** Create a text input called `counts` and select Compare annual renewal costs. Run the example above. Check `missingExtensions` before using `annualTotalCents`. A missing rate leaves the total null. Show `knownSubtotalCents` and the missing extensions instead. Divide cents by 100 to display USD. One annual rate for .ai can cover only part of the next bill because [Porkbun requires at least two years](https://porkbun.com/tld/ai). Confirm taxes, premium pricing and terms with your registrar.

**Review the evidence.** A match means a reported Sedo sale with similar length and the same extension. Match quality varies. A small sample can miss the very qualities that make a name valuable. Treat estimated values and potential audiences as hypotheses. See [methodology](https://domains.fun/methodology).

**Interpret listings.** An empty result says nothing about registration availability. An `askingUSD` value of null means the seller has not published a price. Opening a link is optional. The plugin cannot contact a seller, make an offer, purchase, list, transfer or change a domain.

## Inputs and limits

- Enter up to 50 unique public extensions and 5,000 names as positive counts. The plugin downloads the whole public rate table and calculates locally. A table older than 36 hours is rejected.
- Use only a public registrable root domain that you want to submit for research. Omit subdomains, email, URLs and paths. The bundled Public Suffix List checks format, without querying the submitted domain.
- Use a non-confidential public topic of 2–80 English letters, numbers, spaces or hyphens, including at least one letter. Never enter personal information or secrets.
- Each result has a text summary and a JSON object. Check for `error` before using the data. If a shared rate limit is reached, pause at least a minute. For network errors, check HTTPS access and retry later. Do not treat missing results as zero.

## Privacy and support

The plugin sends a public domain or topic only when you select that tool. Read the [plugin privacy notice](PRIVACY.md) before use. Dify and any model you connect may retain inputs and results.

[Source repository](https://github.com/markeljan/domains-fun-dify) · [Public API reference](https://domains.fun/developers) · [Issues](https://github.com/markeljan/domains-fun-dify/issues) · [Email support](mailto:support@domains.fun)
