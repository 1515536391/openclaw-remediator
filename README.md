# OpenClaw Remediator

OpenClaw Remediator is a remediation-first CLI for local or self-hosted OpenClaw deployments.

Status: prototype / sample repository. This codebase is suitable for design validation and local experimentation, but it is not production-ready yet.

It focuses on a conservative security workflow:

`audit -> plan -> fix -> verify -> rollback`

## Scope

This MVP does the following:

- Detects likely OpenClaw installations and installation mode
- Collects OpenClaw and Node.js versions when available
- Reads OpenClaw config from JSON, YAML, or TOML
- Evaluates bundled config, permission, Docker, plugin, and version rules
- Generates fix plans with rollback and verification metadata
- Supports `fix --dry-run` previews
- Applies deterministic hardening changes with backup support
- Re-runs verification after fix and after rollback
- Emits Markdown and JSON reports

This project intentionally does **not** implement exploit generation, attack validation, public host scanning, or offensive testing.

## Prototype Notes

- The bundled vulnerability catalog and some rule references are seed data used to demonstrate the audit, planning, and reporting flow.
- Placeholder URLs may still exist in the prototype catalog and example reports.
- `update-feed` is wired for future integration, but the default source is not a production feed.
- Use this repository as a sample implementation baseline, not as a finished security product.

## WSL Validation Target

For local validation on Windows, a WSL bootstrap flow is included:

```powershell
.\scripts\bootstrap_openclaw_wsl.ps1
```

This provisions a temporary OpenClaw lab under `~/openclaw-remediator-lab` inside `WSL2 Ubuntu`, installs Node.js LTS with `nvm`, installs `openclaw@latest`, generates a hardened baseline config, and prints the `openclaw-remediator` commands to run against the deployed target.
