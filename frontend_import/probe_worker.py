import asyncio

import mistralai.workflows as workflows

from curriculum.http_probe import LehrplanFrontendHttpProbe


async def main() -> None:
    await workflows.run_worker([LehrplanFrontendHttpProbe])


if __name__ == "__main__":
    asyncio.run(main())
