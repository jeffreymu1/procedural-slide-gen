# Harness instructions

These documents define the inputs and rules supplied to the slide agents.

| Document | Used for |
| --- | --- |
| [AGENTS.md](AGENTS.md) | Implementing reusable visual and slide functions |
| [SLIDE_GENERATION.md](SLIDE_GENERATION.md) | Slide design guidance |
| [API.md](API.md) | SDK function signatures and call format |
| [WRITING.md](WRITING.md) | Writing clear slides and interpreting evidence |
| [PARAMETERS.md](PARAMETERS.md) | Selecting frozen functions and supplying arguments |
| [REVIEW.md](REVIEW.md) | Reviewing rendered slides |
| [EDITING.md](EDITING.md) | Editing visual sequences |
| [PROMPTS.md](PROMPTS.md) | The nine writing assignments |

The [agent runtime](../runtime/agents.py) loads the relevant instructions for each role. The [SDK](../sdk/) implements the primitives described in the API.

## Run the harness

From the project root, install `requirements.txt`, build the worker image and provide a task JSON file. Docker and LibreOffice are required for the command below.

```sh
docker build -t slide-worker src/harness/runtime
python src/harness/run.py task.json --model "$SLIDE_MODEL" --renderer office --out /tmp/slide-run
```

Set `OPENAI_API_KEY` for the hosted model. The task needs a `brief` field and may include `count`, `size`, `data`, `collection` and assets. Use a fresh output directory.
