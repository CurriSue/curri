from datetime import timedelta
from typing import Any

import mistralai.workflows as workflows
from mistralai.workflows import Depends
from mistralai.workflows.plugins.mistralai.connectors import (
    ConnectorClient,
    connector,
    uses_connectors,
)

github_connector = connector("github_http", run_as="deployment", auto_auth=False)


@workflows.activity(
    name="read-github-repository-probe",
    start_to_close_timeout=timedelta(minutes=2),
    retry_policy_max_attempts=1,
)
async def read_repository(
    github: ConnectorClient = Depends(github_connector),
) -> dict[str, Any]:
    async with github.http_client() as client:
        response = await client.get("/repos/CurriSue/curri")
        response.raise_for_status()
        payload = response.json()
        return {
            "status": response.status_code,
            "full_name": payload.get("full_name"),
            "private": payload.get("private"),
        }


@workflows.workflow.define(name="lehrplan-frontend-http-probe")
@uses_connectors(github_connector)
class LehrplanFrontendHttpProbe:
    @workflows.workflow.entrypoint
    async def run(self) -> dict[str, Any]:
        return await read_repository()
