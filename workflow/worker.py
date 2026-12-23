import asyncio

import mistralai.workflows as workflows

from curri_workflow.ingestion import LehrplanEinpflegen


async def main() -> None:
    await workflows.run_worker([LehrplanEinpflegen])


if __name__ == "__main__":
    asyncio.run(main())
