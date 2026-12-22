# 256x32 FPGA solver experiment

This repo holds the full conversations from an experiment where two language models, Claude Opus 5.5 and GPT-6 Astra, each try to design an FPGA solver for an auction problem with 256 bids and 32 items.

## How it works

Each model gets the same starting prompt and five attempts per auction, all in one continuous conversation. A new auction means a new conversation.

For each attempt, GitHub sends the model either the starting prompt or the feedback from its last attempt, word for word. While it works, the model can use its own company's shell tool (`bash` for Claude, `shell` for GPT). Both tools run in the same sandbox, which has Amaranth, Yosys and NumPy installed. It has no internet access and none of the project's files, and the limits are the same for both models.

Once the model answers, GitHub signs the conversation and saves it here. The design is then built and run on a real FPGA by hand, and the measurements are written up in `feedback.txt`, which becomes the next message.

## What's in here

Everything that matters for the research is in `research_experimentation`. The starting prompts are in `prompts`, with one file per auction, named after the auction's seed. The models, effort level and tool limits are set in `config.json`. The conversations themselves are in `conversations`, sorted by auction, model and attempt.

If you just want to read what happened, open `conversation.md` in any attempt's folder. The raw version, with every API request and response, is `transcript.jsonl` next to it. `summary.json` lists the settings, token counts and cost, and `signature.json` is GitHub's signature for those three files.

Some folders end in `infra_error`. Those are attempts that were stopped by a network or service failure. They were kept so nothing is hidden, and the attempt was run again.

If a single reply ran into the 128,000-token output limit, the model was automatically asked once to continue, as the prompt tells it. That continuation belongs to the same attempt. It is marked in bold in `conversation.md` and as `continued_after_cut_off` in `summary.json`.

The code that runs all of this is in `sandbox_settings`. `run_iteration.py` is the main script, `providers.py` talks to the two models, and `sandbox.py` and `Dockerfile` define the sandbox. The `pre_research_testing` folder inside it has the checks used to make sure everything works before the experiment, so nothing in there is a result. One of them, `test_sandbox.py`, tries to break out of the sandbox and also runs again before every attempt.

The two workflows that GitHub runs are in `.github/workflows`, because GitHub only looks for them there.

## Checking that a conversation is real

The conversations were recorded and signed on GitHub's machines, not on the researcher's computer. To check one yourself, install the [GitHub CLI](https://cli.github.com) and run:

    gh attestation verify path/to/transcript.jsonl --repo rai28fish/SB-256x32-Agents

If the file was changed at all after it was signed, this will fail.
