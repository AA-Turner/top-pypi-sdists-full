"""A deploy file for `cmpnd deploy` whose model runs on a local Ollama server.

This file is not meant to be run directly. Add the Ollama endpoint as a
provider once, then deploy the file under a program name with that
provider.

**Add the endpoint.** Ollama serves the Chat Completions protocol at
`/v1/chat/completions`, so it is an OpenAI-compatible endpoint with an
address of its own. Ollama ignores the key, but a provider needs one, so pipe
in any placeholder:

    printf 'ollama' | cmpnd providers add ollama-local \
        --type openai-compatible --base-url http://OLLAMA_HOST:11434/v1

OLLAMA_HOST is an address the platform's credentialed-egress service can
reach. A hosted platform calls public addresses only, so this example suits a
local or self-hosted stack.

**Deploy and run it** from the command line:

    cmpnd deploy python-sdk/examples/local_ollama.py local-ollama \
        --provider ollama-local --run '{"question": "What is 2+2?"}'

The platform makes the program `local-ollama` the first time your
organization uses the name. The deploy prints the credential each model
spends, such as
`default-lm: chat_completions openai/gemma4:e4b → ollama-local (http://OLLAMA_HOST:11434)`.

The interactive shell's `deploy()` names no credential, so it spends the
organization's default. Make `ollama-local` the default with
`cmpnd providers default ollama-local` to deploy from the shell:

    cmpnd
    >>> d = deploy("python-sdk/examples/local_ollama.py", program="local-ollama")
    >>> d.watch()                          # blocks until ready / failed
    >>> d.run(question="What is 2+2?")     # kwargs match the signature
    answer: 4

Two conventions matter:

  - The CLI and the shell look for a top-level `program` variable bound to a
    `dspy.Module`.
  - `dspy.LM(...)` names the model and its sampling settings, and no
    `api_key` or `api_base`. The hosted call goes to the credential's address
    with the credential's key.

The `openai/` prefix selects OpenAI's protocols, and Ollama receives the
model after the first `/`. DSPy 3.5 sends an `openai/` model over the
Responses API, which Ollama does not serve, so `model_type="chat"` keeps it on
Chat Completions. Use a model that `ollama list` shows on the Ollama server,
such as `gemma4:e4b` or `gemma4:26b`.
"""

import dspy

lm = dspy.LM("openai/gemma4:e4b", model_type="chat", temperature=0.0, max_tokens=512)
dspy.configure(lm=lm)

program = dspy.Predict("question -> answer")
