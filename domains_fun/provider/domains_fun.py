from typing import Any

from dify_plugin import ToolProvider
from dify_plugin.errors.tool import ToolProviderCredentialValidationError


class DomainsFunProvider(ToolProvider):
    def _validate_credentials(self, credentials: dict[str, Any]) -> None:
        if credentials:
            raise ToolProviderCredentialValidationError(
                "No credentials are needed. Remove all credentials and try again."
            )
