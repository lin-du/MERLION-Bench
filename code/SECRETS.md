# API keys and endpoints

All notebooks read API keys from an `API_KEYS` dictionary whose values are
empty strings in this release. To run them, insert your own keys (OpenAI,
Anthropic, Google, DashScope, OpenRouter, SEA-LION API) or export them as
environment variables and load them in the configuration cell. The Vertex
project id is the placeholder `YOUR_GCP_PROJECT`. Data paths use the
placeholder `{DATA_ROOT}`, the root folder holding `reorganized/`,
`eval_inputs_v1/`, and `eval_runs_v1/`.

The SEA-LION endpoint (`api.sea-lion.ai`) and model identifier
(`aisingapore/Qwen-SEA-LION-v4.5-27B-IT`) are public identifiers of an
evaluated third-party model and are retained as-is.
