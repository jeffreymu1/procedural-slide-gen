import argparse
import os
import subprocess
from pathlib import Path
from runtime.agents import command_agent, openai_agent
from runtime.pipeline import CONDITIONS, run_case

# this is the cli entry point for the harness
def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("case", type=Path, help="json file path")
    parser.add_argument("--out", type=Path, required=True, help="out dir")
    # parser.add_argument("--frozen", type=Path, help="load prev fns")
    agent = parser.add_mutually_exclusive_group(required=True)
    agent.add_argument("--model", help="select model type")
    agent.add_argument("--command", help="agent cmd")
    parser.add_argument("--reviewer")
    parser.add_argument("--iterations", "--passes", type=int, help="set num cycles")
    parser.add_argument("--renderer", choices=("node", "office"), default="node")
    parser.add_argument("--image", default="slide-worker")
    parser.add_argument("--conditions", nargs="+", choices=CONDITIONS)
    parser.add_argument("--dsl-context", choices=CONDITIONS[:3])
    args = parser.parse_args()

    if args.frozen and (args.conditions or args.dsl_context):
        parser.exit(2)
    if args.iterations is not None and args.iterations < 0:
        parser.exit(2)
    if args.out.exists() or (args.model and not os.environ.get("OPENAI_API_KEY")):
        parser.exit(2)
        
    try: subprocess.run(["docker", "image", "inspect", args.image], check=True, capture_output=True, timeout=15)
    except (OSError, subprocess.SubprocessError): parser.exit(2)

    def provider(name): return openai_agent(name) if args.model else command_agent(name, args.image)

    reviewer = None
    if args.iterations or (args.iterations is None and (args.frozen or "loop" in (args.conditions or ()))):
        reviewer = provider(args.reviewer or args.model or args.command)

    out = run_case(
        args.case,
        args.out,
        coder=provider(args.model or args.command),
        reviewer=reviewer,
        conditions=args.conditions,
        passes=args.iterations,
        renderer=args.renderer,
        dsl_context=args.dsl_context,
        image=args.image,
        frozen=args.frozen,
    )

    print(f"Generated slides in {out}")


if __name__ == "__main__":
    main()
