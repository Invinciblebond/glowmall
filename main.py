# Glow Mall - a cozy mall tycoon. 100% Python (pygame-ce), runs in the browser via pygbag/WebAssembly.
import asyncio, traceback
import pygame  # noqa: F401  (pygbag installs pygame-ce when it sees this import)


async def start():
    try:
        from game.app import main
        await main()
    except Exception:
        from game.platform_io import log
        log('CRASH\n' + traceback.format_exc())
        raise

asyncio.run(start())
