"""Launch PyGPT with ANKA's local chat route and memory-search plugin."""

import os
import sys
from pathlib import Path

if os.name == "nt":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")

app_data = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
workdir = Path(os.environ.setdefault("PYGPT_WORKDIR", str(app_data / "ANKA-AI" / "PyGPT")))

from anka_memory.llm import AnkaOllamaProvider
from anka_memory.plugin import AnkaMemoryPlugin
from anka_memory.profile import configure_pygpt_profile


if __name__ == "__main__":
    configure_pygpt_profile(workdir)
    from pygpt_net.app import run

    run(
        plugins=[AnkaMemoryPlugin()],
        llms=[AnkaOllamaProvider()],
    )
