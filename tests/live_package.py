"""Explicit opt-in live checks for the packaged plugin using Dify's runner."""

import sys
from pathlib import Path

from dify_plugin.config.integration_config import IntegrationConfig
from dify_plugin.core.entities.plugin.request import (
    PluginInvokeType,
    ToolActions,
    ToolInvokeRequest,
)
from dify_plugin.entities.tool import ToolInvokeMessage
from dify_plugin.integration.run import PluginRunner


def check(package: Path):
    with PluginRunner(
        config=IntegrationConfig(), plugin_package_path=str(package.resolve())
    ) as runner:
        for tool, params, expected in (
            ("domain_evidence", {"domain": "roastclub.com"}, "estimate"),
            ("renewal_budget", {"counts": "com:3, ai:1, co.uk:2"}, "lines"),
            ("find_domains", {"topic": "AI animation"}, "items"),
            ("domain_evidence", {"domain": "https://example.com/path"}, "error"),
        ):
            replies = list(
                runner.invoke(
                    PluginInvokeType.Tool,
                    ToolActions.InvokeTool,
                    payload=ToolInvokeRequest(
                        user_id="test",
                        provider="domains_fun",
                        tool=tool,
                        credentials={},
                        tool_parameters=params,
                    ),
                    response_type=ToolInvokeMessage,
                )
            )
            if [r.type.value for r in replies] != ["text", "json"]:
                raise RuntimeError(f"{tool} returned unexpected message types")
            if (
                expected not in replies[1].message.json_object
                or not replies[0].message.text
            ):
                raise RuntimeError(f"{tool} missing {expected}")
            print(f"PASS {tool} {expected}")


if __name__ == "__main__":
    check(Path(sys.argv[1]))
