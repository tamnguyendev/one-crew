<a id="đăng-nhập-subscription-trước-khi-dispatch"></a>

# Signing in with a subscription before dispatch

OneCrew checks CLI version and login type before each worker. Codex must return ChatGPT status; Claude must return `claude.ai`/OAuth login successfully. Missing login, incomprehensible result or CLI version change all block dispatch. Do not save account or credential information to doctor result.

Subprocesses receive copies of the eliminated environment API key, endpoint OpenAI/Anthropic and variables selected by the third - party Claude provider. The environment, configuration and user account are not modified. OAuth subscription and administrative policy settings are kept. Codex uses `forced_login_method="chatgpt"`, `model_provider="openai"`; Claude uses restricted/safe mode and request `claudeai`. Do not use Claude `--bare` because that mode is dropped OAuth. Quota reader applies the same configuration.

This is a configuration barrier for versioned adapters, not an invoice audit tool. Administration policy still has priority; Extra Usage/credits of the subscription account itself and call volume inside CLI have not been independently ceilinged by OneCrew. Kiro continues to need `whoami` success; no verified Kiro feed quota.

Date proof 2026-10-09: Codex logged in ChatGPT and read quota successfully (0 model calls); Claude initially did not log in CLI so was blocked; after user logged in passed trial code/handoff/cancel in [new evidence](claude-live-evidence.json). Four test subscriptions, four providers, five quotas and 18 control tests passed. Claude live had limited proof according to recorded trials; failed to deduce the fault matrix in full.

Reference: Codex 0.160.0 and `claude --help` 2.1.286 configuration schemas at machine; [Anthropic guides the API key type out of the environment to use subscription](https://support.claude.com/en/articles/12304248-manage-api-key-environment-variables-in-claude-code). CLI doctor can be run with `onecrew provider doctor codex --json` or `onecrew provider doctor claude --json`.
