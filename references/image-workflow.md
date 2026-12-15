# Two image lanes: prompt vs execution

## A. Prompt or style only

When asked for a prompt, a set of variations, a style, or a template, draft the provider-neutral creative brief and return it. Do not inspect credentials, probe the GPU, pick a backend, or render. The GPT Image 2 style library is a source of creative examples, not a model choice. Use the seven dimensions in [prompt-template.md](prompt-template.md) only as needed.

```bash
python3 scripts/image_prompt.py brief.json --language zh
```

`brief.json` fields: required `subject`; optional `action`, `environment`, `composition`, `lighting`, `style`, `detail`, `aspect`, `background`; optional string arrays `exact_text`, `avoid`, `variants`. The agent writes the prose from the user’s creative intent; this script assembles it deterministically into copyable prompts and separately returns constraints. It does not invent a subject or call a model.

## B. Select and execute only for a request to render

```bash
python3 scripts/image_route.py t2i --gpt-available
python3 scripts/image_route.py ti2i --provider boogu --local-only --goal repeatable
python3 scripts/image_route.py t2i --require transparent
```

The router does not take or transfer a prompt or image. Set `--gpt-available` only after seeing a native image generation tool in the current host. The host selects its actual model; do not infer an exact GPT version from a style. Use your existing host image tool for GPT and the existing Boogu/Agnes/Kolors runner for shell execution. Credential presence is not proof a cloud account can generate. Boogu requires a CUDA-ready runtime plus a locally installed matching Base/Turbo/Edit model; the exact variant is emitted, with no downloads. The router's goal order is a workflow preference, not a benchmark. Special requirements outside the router's capability list (e.g. exact mask delivery) need separate capability confirmation.

On blocked results, explain the missing capability, credential, or runtime. Explicit providers, local-only, seed and transparency are constraints, not suggestions. Never silently change the provider, remove a required feature, upload local-only assets, or retry on another provider. Cost and asset-sharing gates still apply at execution. Keep the neutral prompt and controller-specific params separate in the final record.
