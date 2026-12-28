# Domain research for Dify

[Install from Dify Marketplace](https://marketplace.dify.ai/plugin/markeljan/domains_fun) · [Workflow guide](https://domains.fun/developers#dify)

**What does it cost to keep five names? How much evidence is behind an asking price? Which domains are listed for a particular project?** Answer each question in a Dify workflow with a text field and a tool node. You’ll need a Dify workspace. The plugin is free and needs no domains.fun account, model or API key.

> **Dify Cloud install note · 28 December 2026.** The plugin is listed and verified on the Marketplace. Two fresh installs in our Cloud sandbox failed at Dify’s hosted build step. The signed package ran locally. For now, use the [browser calculator](https://domains.fun/renewal-calculator) or a working self-hosted installation. Keep signature verification enabled.

## Try the renewal workflow

1. [Download the workflow YML](https://raw.githubusercontent.com/markeljan/domains-fun-dify/e2d744740709afbea451c84767d4282413418bdc/examples/domain-renewals.dify.yml) or [inspect the three nodes](examples/domain-renewals.dify.yml).
2. In Dify Studio, go to **Create → Import App**. Create a new app and review the **domains.fun Domain Research** dependency from the Dify Marketplace. Leave workspace signature verification in place.
3. Enter `com:3, ai:1, co.uk:2` in the counts field and run it. Use extensions and quantities only. Your workspace can keep run history.

The workflow returns a **budget** summary and a JSON **breakdown**. It fetches the standard Porkbun rate table without sending your counts to domains.fun. An unknown rate leaves the full total empty. Check the missing extensions and known subtotal. Taxes, premium rates and billing periods can change your actual bill.

The YML uses app DSL 0.7.0. I tested the file locally with Graphon 0.10.0 and the 1.0.0 Marketplace package, including a missing rate and invalid input. If your version of Dify uses an earlier file format, use the setup below.

## Set up a tool manually

Choose **Install** on the marketplace listing by **markeljan**. In a workflow, connect a text input to the **counts** field of **Compare annual renewal costs**. Send the tool’s **text** output to the Output node and try the first row below. The counts stay in your workflow.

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
