# Domain research for Dify

[Run the renewal workflow](#try-the-renewal-workflow) · [Check prices in a browser](https://domains.fun/domain-renewal-prices) · [Research plugin](https://marketplace.dify.ai/plugin/markeljan/domains_fun)

**What will six domains cost to keep next year?** Try a Dify workflow that runs without a plugin, model, API key or domains.fun account. A single HTTPS request gets the same public rate table for everyone. The calculation takes place inside your Dify workspace.

## Try the renewal workflow

1. [Download the workflow YML](https://raw.githubusercontent.com/markeljan/domains-fun-dify/1ccb9b3afcb4d6d6aff465958c7695c93eadabf2/examples/domain-renewals.dify.yml) or [inspect the four steps](examples/domain-renewals.dify.yml).
2. In Dify Studio, choose **Create → Import App → From file**. Create a new app and review the fixed public GET and Python calculation.
3. Choose **Test Run**. Enter `com:3, ai:1, co.uk:2` and select **Start Run**. Use extension counts only. Your workspace may keep the run history.

**Example result** at standard Porkbun rates dated 27 December 2026

| Extension | Count | Annual cost, USD |
| --- | ---: | ---: |
| .com | 3 | $35.43 |
| .ai | 1 | $82.70 |
| .co.uk | 2 | $11.32 |
| **All** | **6** | **$129.45** |

Rates change. The **budget** summary and **breakdown** show annual estimates and the data date. The full total stays empty if a rate is missing. Check the subtotal and gaps. Verify taxes, premium pricing and billing periods with your registrar. At Porkbun, .ai is billed for at least two years.

I tested this DSL 0.7.0 file on Dify Cloud on 28 December 2026. The six-domain example ran twice. A missing rate returned a partial budget, and entering a domain in place of an extension returned guidance.

## Set up a tool manually

The **optional plugin** also looks up comparable sales, buyer audiences and listings. Two Cloud installs failed at the hosted build step on 28 December 2026. The Marketplace package ran locally with Graphon 0.10.0. The workflow above is independent of these installs. Keep signature verification enabled.

If your workspace has the plugin, you can [inspect the three-node example](https://github.com/markeljan/domains-fun-dify/blob/e2d744740709afbea451c84767d4282413418bdc/examples/domain-renewals.dify.yml) or connect a text input to the **counts** field of **Compare annual renewal costs**. Send the tool’s **text** output to the Output node. The counts stay in your workflow.

| Tool | Try it | Result |
| --- | --- | --- |
| Compare annual renewal costs | `com:3, ai:1, co.uk:1` | A standard annual USD estimate with gaps called out. Only the rate table crosses the network. |
| Check resale evidence | `roastclub.com` | An indicative range, sample size, reported-sale examples and potential audiences. |
| Find domains by use case | `AI animation` | Public listings with asking prices or a way to ask for one. |

[Setup and examples](domains_fun/README.md) · [Release package](https://github.com/markeljan/domains-fun-dify/releases) · [Data handling](domains_fun/PRIVACY.md) · [Methodology](https://domains.fun/methodology)

Use a public topic or public domain only. For those two tools your input goes to domains.fun. An estimate cannot confirm a sale, buyer interest, ownership or availability. All three tools are read-only. The plugin does not connect to a registrar, transfer domains or submit inquiries.

## Local verification

Use Python 3.12 and the [Dify plugin CLI](https://docs.dify.ai/en/develop-plugin/getting-started/cli). The unit tests use a mock HTTP transport. The separate package test calls the public domains.fun endpoints with the examples in the source.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r domains_fun/requirements.txt
PYTHONPATH=domains_fun python -m unittest discover -s tests
dify plugin package ./domains_fun -o domains_fun-1.0.0.difypkg
python tests/live_package.py domains_fun-1.0.0.difypkg
```

The release contains a source-built, unsigned package. Check `SHA256SUMS` from the same release before use. If your organization requires signed plugins, keep that policy and use an approved release when available.

## Support

[Open an issue](https://github.com/markeljan/domains-fun-dify/issues) for a reproducible problem with a public example or contact [support@domains.fun](mailto:support@domains.fun). Never include credentials or private names. Report privacy issues to [privacy@domains.fun](mailto:privacy@domains.fun).

Code under the [MIT license](LICENSE). The domains.fun name and mascot identify this product. The license does not confer trademark rights.
