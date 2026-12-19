# Procedural slide generation

Can writing procedural functions to represent slides make them easier to use, and are more fidelitous, when we have coding agents write them? This project leverages recent advances in LLMs to explore this question.

## Results

| Collection | Slide writing topics |
| --- | --- |
| [CSCI 1377 lectures](results/1377/README.md) | Predictions, epistemic action, phantom limb |
| [Analytical reports](results/analytical-reports/README.md) | Speech recognition, digital divide, tree cover |
| [Corporate keynotes](results/corporate-keynotes/README.md) | Tail latency, local-first software, Xbox Adaptive Controller |

Each collection includes reconstructed PowerPoints, a PDF preview, learned functions and a source index. The writing folders contain original and edited decks, parameters, previews, prompts, evidence and reviews.

## Project structure

| Location | Purpose |
| --- | --- |
| [src/conversion/](src/conversion/) | Extracts PDF text, images and shapes and rebuilds editable reference PowerPoints.
| [src/harness/run.py](src/harness/run.py) | Command-line entry point for slide generation. |
| [src/harness/runtime/](src/harness/runtime/) | Runs agents, validates calls, executes generated code in a Docker worker, renders slides and manages review. |
| [src/harness/sdk/](src/harness/sdk/) | Drawing and layout primitives used by learned functions, including text, shapes, images and transforms. |
| [src/harness/instructions/](src/harness/instructions/) | Agent instructions, API reference, writing guidance and harness setup. |
| [data/](data/) | Local source and reference files. |
| [results/](results/) | Retained reconstruction and writing outputs, organized by collection. |

## Workflow

1. **Prepare references.** Conversion scripts reconstruct lecture PDFs as editable PowerPoints. The other collections start with native PowerPoints. Source files are stored locally under `data/`.
2. **Learn functions.** An implementation agent writes visual and slide components for each collection using the SDK. The harness validates and freezes the modules.
3. **Generate slides.** A writer selects the frozen functions and supplies arguments for a new brief. The worker builds an editable PowerPoint.
4. **Review and edit.** A reviewer examines rendered drafts.

For more info see [SDK API](src/harness/instructions/API.md) which describes the primitives and function interface. 

## Setup

Use Python 3.11 or newer. The harness requires Docker and a PowerPoint renderer. The PDF conversion text code uses fonts installed on macOS.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
docker build -t slide-worker src/harness/runtime
```

See the [harness instructions](src/harness/instructions/README.md) for task inputs and renderer configuration. The hosted agent requires `OPENAI_API_KEY`.

## License

The [MIT License](LICENSE) covers original project code. Third-party slides and assets remain subject to their owners’ terms.

## Codex attribution

Codex was used to adapt some of my prev harness code for the Docker configuration, and to tune the agent instructions/write READMEs, including this one!
