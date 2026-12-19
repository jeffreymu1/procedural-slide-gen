import argparse
import json
from pathlib import Path

from runtime.edits import adjudicate, inspect_edit

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("original", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("instruction", type=Path)
    parser.add_argument("--scope", type=int, nargs="+")
    parser.add_argument("--review", type=Path)
    args = parser.parse_args()
    result = inspect_edit(args.original, args.candidate, args.instruction.read_text().strip(), scope=args.scope)
    if args.review:
        result = adjudicate(result, json.loads(args.review.read_text()))
    
    print(json.dumps(result, indent=2))
    return 0 if result["status"] == "accepted" else 1


if __name__ == "__main__":
    raise SystemExit(main())
