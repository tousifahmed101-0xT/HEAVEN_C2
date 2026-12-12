#!/usr/bin/env python3
import asyncio
import sys

if __name__ == "__main__":
    try:
        from core.server import main
        asyncio.run(main())
    except RuntimeError as e:
        if "Context was already finalized" in str(e):
            print("[!] Event loop error, retrying with new loop...")
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                loop.run_until_complete(main())
            finally:
                loop.close()
        else:
            raise
