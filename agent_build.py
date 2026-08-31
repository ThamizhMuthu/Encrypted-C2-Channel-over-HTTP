"""Helper script to compile a generated agent.py into a native binary using Nuitka."""

import argparse
import os
import subprocess
import sys
from pathlib import Path


def build_agent(agent_path, onefile=True):
    """Compile agent.py to a standalone executable using Nuitka."""
    if not Path(agent_path).exists():
        print(f"Error: {agent_path} not found.")
        return 1

    output_dir = str(Path(agent_path).resolve().parent)
    cmd = [
        sys.executable, "-m", "nuitka",
        "--standalone",
        "--output-dir", output_dir,
        "--remove-output",
    ]

    if onefile:
        cmd.append("--onefile")

    if sys.platform == "win32":
        cmd.append("--windows-console-mode=force")

    cmd.append(agent_path)

    print(f"Running: {' '.join(cmd)}")
    result = subprocess.run(cmd, check=False)
    return result.returncode


def main():
    parser = argparse.ArgumentParser(description="Compile agent.py to a native binary")
    parser.add_argument("agent_file", help="Path to the generated agent.py")
    parser.add_argument("--no-onefile", action="store_true",
                        help="Create a directory with dependencies instead of a single file")
    args = parser.parse_args()

    return build_agent(args.agent_file, onefile=not args.no_onefile)


if __name__ == "__main__":
    sys.exit(main())
