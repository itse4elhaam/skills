---
name: provider-neutral
description: Build or substantially extend reusable tool integrations for coding agents, including CLI commands, MCP servers, and shared skills. Apply by default when designing how multiple agent hosts will discover or invoke the same capability.
---

# Build tools for multiple agent hosts

Keep the requested integrations and their access boundaries. Follow the service-specific skill before accessing real accounts, and carry its scope, denials, and authorization rules into every entry point. A new adapter grants no new permissions. Build only the interfaces the task calls for, and preserve working callers when extending a tool.

## Implementation

- Give the capability a standalone CLI when building a new integration by default. Keep operations and validation in a shared implementation callable from the CLI and any requested adapters. Use the existing core if there is one. Keep provider-specific registration, argument translation, and response formatting at the edge.
- Design automation commands with documented inputs, machine-readable outputs where useful, meaningful exit codes, and diagnostics on stderr. For MCP over stdio, reserve stdout for protocol messages. Share validation, authorization, data filtering, and error handling across entry points so the same operation has the same behavior wherever invoked.
- Use the existing approved credential source or secure configuration mechanism. Keep credentials out of committed files, prompts, command-line arguments, logs, generated configuration examples, and tool results. Document required configuration by name and keep registrations free of literal secrets. Scope reads and mutations to the requested accounts and targets.

## Discovery and verification

- Maintain one canonical skill and expose it through the environment's shared skills directory. Use each requested host's supported discovery or link mechanism and its own MCP registration format where applicable. On Elhaam's workstation, use `~/.agents/skills/` for shared user-level discovery and preserve existing links to canonical sources. Check existing configuration and link targets before adding files, and make changes only within the requested installation scope.
- Verify through normal entry points with fixtures or authorized read-only calls. Exercise the CLI directly and, for MCP, initialize the server, list its tools, and call a representative tool. Check that hosts resolve the same skill and that their adapters preserve input validation, filtering, and errors. For changes involving writes, use fixtures or a specifically authorized target.
- Confirm host registration and skill discovery independently. Preserve active sessions and use noninteractive checks. When a host needs a fresh session, record what is installed and what still needs verification at the next normal launch. Report which hosts and interfaces were actually exercised.
