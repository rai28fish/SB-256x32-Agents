# 256x32 FPGA solver experiment: model conversations

Full conversations in which two language models (Claude Opus 5.5 and GPT-6 Astra)
design an FPGA solver for a 256-bid, 32-item auction problem.

- `prompts/`: the first message, one per auction (`seedNN.txt`, where NN is the auction's seed)
- `conversations/`: every conversation. In each iteration folder:
  - `conversation.md`: readable version
  - `transcript.jsonl`: every raw API request and response
  - `summary.json`: settings, tokens, cost and file hashes
  - `signature.json`: GitHub's signature for the three files above
  - `feedback.txt`: what the researcher measured and sent back next
- `runner/` and `.github/`: the code that sends a message and records the reply

## Procedure

1. GitHub sends the prompt, or the researcher's `feedback.txt`, word for word.
2. The model may use one tool: its own company's shell tool (Anthropic's `bash`
   tool for Claude, OpenAI's `shell` tool for GPT). Both run in the same isolated
   sandbox, with Amaranth, Yosys and NumPy, no internet access or project files,
   and the same limits.
3. Its answer is recorded, signed by GitHub and committed.
4. The researcher builds the design, runs it on an FPGA and writes `feedback.txt`.

Each model gets 5 iterations per auction, in one continuous conversation that
starts fresh for each auction. Folders
ending in `infra_error` are attempts stopped by a network or service failure. They
are kept for completeness, and that iteration was then run again.

## Checking a transcript

Each transcript was made and signed on GitHub's machines, not the researcher's.
With the [GitHub CLI](https://cli.github.com):

    gh attestation verify path/to/transcript.jsonl --repo OWNER/REPO

This fails if the file was changed in any way after the run.
