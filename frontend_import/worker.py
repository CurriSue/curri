import asyncio

import mistralai.workflows as workflows

from curriculum.workflow import LehrplanFrontendImport


async def main() -> None:
    await workflows.run_worker([LehrplanFrontendImport])


if __name__ == "__main__":
    asyncio.run(main())
