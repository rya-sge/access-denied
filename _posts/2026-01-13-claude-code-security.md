---
layout: post
title: "Security in Claude Code: Architecture, Safeguards, and Best Practices"
date:   2026-01-13
last_modified_at: 2026-12-29
locale: en-GB
lang: en
categories: ai security
tags: claude security ai
description: "Claude Code's security model: permission modes, sandboxed Bash with bubblewrap and Seatbelt, prompt-injection defences, IAM, MCP controls and best practices."
isMath: false
isMermaid: true
image: /assets/article/securite/2026-01-13-claude-code-security-mindmap.png
---

## Introduction

As AI-assisted development becomes increasingly autonomous, security moves from being a peripheral concern to a core architectural requirement. [Claude Code](https://claude.com/product/claude-code), Anthropic’s agentic coding environment, is designed with a *security-first philosophy* that emphasizes explicit user control, least-privilege execution, and defense-in-depth. This article provides a technical overview of Claude Code’s security model, including its permission system, sandboxing architecture, identity and access management (IAM), and operational best practices.

> This article is mainly based on Claude Code documentation and written with Claude Code itself

[TOC]

## What you need to know first

The article assumes familiarity with an LLM and a shell, and relies on a few security notions it uses without introducing them.

- **Agent tool calls**: Claude Code acts on a machine through tools (file reads, file edits, shell commands, web fetches). Each tool call is a separate action, and the permission system decides for each one whether it runs, asks the user or is refused.
- **Least privilege and defence in depth**: least privilege grants a component only the access its task needs; defence in depth stacks independent controls so that one failing does not expose the system. The article's permission prompts and sandbox are two such layers.
- **Indirect prompt injection**: instructions planted in content the agent reads (a web page, a file, an issue) rather than typed by the user, as described by [Greshake et al. (2023)](https://arxiv.org/abs/2302.12173). It is the main reason an agent's actions are constrained even when the user is trusted.
- **Allowlist, denylist and fail-closed**: an allowlist names what may run without asking, a denylist what never runs; a fail-closed rule treats anything matching neither as needing approval. The command-safety and permission sections rely on these three terms.
- **OS-level sandboxing**: the operating system, not the application, enforces which files and network destinations a process can reach. On Linux, [bubblewrap](https://github.com/containers/bubblewrap) builds the sandbox from kernel namespaces (see [Linux Isolation Primitives - Defense in Depth Beyond the Castle Model]({{site.url_complet}}/2026/06/29/linux-isolation-primitives-defense-in-depth/)); on macOS, Seatbelt applies a sandbox profile to the process.
- **Model Context Protocol (MCP)**: a protocol through which an agent connects to external servers that expose tools and data. A connected server's tools run with the trust the user grants it, which is why the article treats MCP as an extension surface.
- **SSO, RBAC and managed settings**: single sign-on delegates login to the organisation's identity provider, role-based access control grants permissions by role, and managed settings are a policy that administrators deploy as a file, an MDM policy or settings served from the admin console, and that local configuration cannot override.

------

## Security Foundations

Claude Code is developed under Anthropic’s comprehensive security program and aligns with established compliance frameworks such as **SOC 2 Type II** and **ISO/IEC 27001**. These controls govern internal development practices, infrastructure security, access management, and auditability. Details and certifications are available via the **Anthropic Trust Center**.

At a high level, Claude Code assumes a **shared responsibility model**:

- Anthropic secures the platform, tooling, and execution environment.
- Users retain responsibility for approving actions, reviewing code, and configuring permissions appropriately.

------

## Permission-Based Architecture

### Default Least-Privilege Model

Claude Code operates under a *read-only-by-default* model. Any operation with side effects, such as editing files, executing shell commands, or making network requests, requires explicit user approval.

Key design principles include:

- **Explicit consent** for all state-changing actions
- **Granular scope** (per command, per directory, per session)
- **Transparent intent**, including natural-language explanations for complex commands

### Tiered Permission System

Permissions are enforced at the tool level:

| Tool Type         | Example                  | Approval Required | Persistence |
| ----------------- | ------------------------ | ----------------- | ----------- |
| Read-only tools   | Grep, file reads         | No                | N/A         |
| Bash execution    | `npm test`, `git status` | Yes               | Per command |
| File modification | Edit/write files         | Yes               | Per session |

Advanced modes (e.g., `acceptEdits`, `plan`, `dontAsk`) allow teams to trade off autonomy and control depending on context.

------

## Built-in Security Protections

Claude Code incorporates several mitigations specifically designed for **agentic system risks**:

### Filesystem Protections

- Write access is restricted to the project directory and its subdirectories.
- Parent directories and sensitive system paths cannot be modified without explicit permission.
- Read access outside the project is allowed selectively to support dependency resolution, but edits remain constrained.

### Prompt Fatigue Mitigation

- Safe commands can be allowlisted at the user, project, or organization level.
- “Accept Edits” mode batches file changes while preserving command-level approvals.

### Command Safety

- Risky commands (e.g., `curl`, `wget`) are blocked by default.
- Suspicious commands require re-approval even if previously allowlisted.
- Unmatched commands fail closed (manual approval required).

------

## Defense Against Prompt Injection

Prompt injection attacks attempt to manipulate an AI agent into violating its intended constraints. Claude Code mitigates these risks through multiple layers:

1. **Permission enforcement** for sensitive actions
2. **Context-aware analysis** of requests
3. **Input sanitization** to prevent command injection
4. **Isolated context windows** for web fetches
5. **Command blocklists** and approval fallbacks

Even if a prompt injection succeeds at the language level, the execution environment remains constrained by permissions and sandboxing.

------

## Sandboxed Bash Execution

### Why Sandboxing Matters

Traditional approval-based security can lead to:

- Approval fatigue
- Reduced productivity
- Over-trusting repetitive prompts

Claude Code addresses this with a **sandboxed bash tool** that enforces security boundaries upfront.

### Sandbox Architecture

Sandboxing combines **filesystem isolation** and **network isolation**, enforced using OS-level primitives:

| Platform | Mechanism  |
| -------- | ---------- |
| Linux    | bubblewrap |
| macOS    | Seatbelt   |

All child processes inherit the same constraints.

### Filesystem Isolation

- Default: read/write access to the working directory
- Read-only access elsewhere (except denied paths)
- Writes outside the sandbox are blocked unless explicitly permitted

### Network Isolation

- Only approved domains are reachable
- New domains trigger permission prompts
- Optional custom proxies allow inspection and logging

### Security Benefits

- Prevents data exfiltration
- Blocks unauthorized downloads
- Limits damage from compromised dependencies or scripts
- Reduces the blast radius of successful prompt injection

------

## Identity and Access Management (IAM)

Claude Code supports multiple authentication backends:

- Claude for Teams / Enterprise (recommended)
- Claude Console (API-based)
- Cloud providers (AWS Bedrock, Google Vertex AI, Microsoft Foundry)

### Organizational Controls

Enterprise deployments gain access to:

- SSO and domain capture
- Role-based access control (RBAC)
- Managed settings enforced via policy files
- Centralized audit logging

Settings follow a strict precedence hierarchy to ensure organizational policies cannot be overridden by local configuration.

------

## Privacy and Credential Security

Claude Code includes safeguards to protect sensitive data:

- Encrypted credential storage (e.g., macOS Keychain)
- Scoped authentication tokens in cloud environments
- Limited retention of sensitive session data
- User control over training and data usage preferences

When running in the cloud, each session executes in an isolated virtual machine with restricted network access and automatic teardown.

------

## MCP and Extension Security

Claude Code supports **Model Context Protocol (MCP)** servers, which extend agent capabilities. Security considerations include:

- MCP servers are explicitly allowlisted in source control
- Permissions can be scoped per MCP tool
- Anthropic does not audit third-party MCP servers

Best practice is to use internally developed or well-audited MCP providers. The server side of that trust relationship is covered in [How the MCP Python SDK Server Works: Architecture, Request Lifecycle and Security]({{site.url_complet}}/2026/10/19/mcp-python-sdk-server-architecture-security/).

------

## Security Best Practices

### For Individual Developers

- Review all proposed commands before approval
- Avoid piping untrusted content directly into Claude
- Use sandboxing and restrictive defaults
- Regularly audit permissions with `/permissions`

### For Teams

- Enforce managed settings
- Version-control permission configurations
- Train developers on agent security risks
- Monitor usage via OpenTelemetry metrics

### For High-Risk Environments

- Use devcontainers or VMs for additional isolation
- Disable sandbox escape hatches unless strictly required
- Avoid enabling deprecated technologies such as WebDAV on Windows

------

## Reporting and Disclosure

Security vulnerabilities should be reported privately through **Anthropic’s HackerOne program**, including reproduction steps. Public disclosure should only occur after remediation.

------

## Conclusion

Claude Code's security model, as its documentation described it when the article was written, places several independent controls between a proposed action and its effect:

- Explicit, user-controlled permissions: read-only tools run freely, while shell commands and file edits need approval, and unmatched commands fail closed.
- OS-level sandboxing: bubblewrap on Linux and Seatbelt on macOS confine shell commands and their child processes to the working directory and to approved network domains.
- Defense-in-depth against prompt injection: even if injected text changes what the agent attempts, permissions and the sandbox still constrain what it can execute.
- Enterprise-grade IAM and auditability: SSO, RBAC, managed settings that local configuration cannot override, and centralised audit logging.
- Shared responsibility: Anthropic secures the platform, and users remain responsible for reviewing commands, approving actions and configuring permissions.

No system is immune to all attacks; the documentation presents these protections as reducing risk when they are used with sound security practices and appropriate configuration. The documentation has changed since January 2026, on the default mode and on what the sandbox guarantees among other points, and the Gaps section lists the differences.

The diagram summarises the chain of controls an action proposed by the agent passes through; dashed arrows show who configures or approves a step.

```mermaid
flowchart TD
    A["Action proposed by the agent, possibly after prompt injection"]
    A --> B{"Read-only tool?"}
    B -- "yes" --> R["Runs without approval"]
    B -- "no" --> C{"Allowlisted, denied or unmatched?"}
    C -- "denied" --> X["Blocked"]
    C -- "unmatched" --> U["Fail closed: user approval required"]
    C -- "allowlisted" --> S["Sandbox: working directory and approved domains only"]
    U --> S
    S --> E["Effect limited: no exfiltration to unapproved domains"]
    M["Managed settings and audit logging (enterprise)"] -.-> C
    H["User: reviews commands and configures permissions"] -.-> U
```

The mindmap below summarizes the article: the permission architecture, the built-in protections, prompt injection, sandboxing, and identity and access management.

![Mindmap of the Claude Code security model covering the permission architecture, built-in filesystem and command protections, prompt injection defence, sandboxing with filesystem and network isolation, and identity and access controls]({{site.url_complet}}/assets/article/securite/2026-01-13-claude-code-security-mindmap.png)

## Annex

### Key Terms

The table defines the terms the article uses for Claude Code's permissions, sandbox and organisational controls.

| Term | Definition |
|------|------------|
| **Shared responsibility model** | The split in which Anthropic secures the platform, tooling and execution environment, and users approve actions, review code and configure permissions. |
| **Least privilege** | Granting only the access a task needs; in Claude Code's Manual mode, a read-only start and explicit approval for any side effect. |
| **Permission mode** | A session-wide setting such as Manual (`default`), `acceptEdits`, `plan`, `dontAsk` or auto that trades autonomy against control. |
| **Allowlist** | A list of commands that run without a prompt, configurable at user, project or organisation level to reduce prompt fatigue. |
| **Fail closed** | The rule that a command matching no allow or deny rule requires manual approval instead of running. |
| **Prompt fatigue** | The tendency of users who see many approval prompts to approve them without reading, which the allowlist and the sandbox aim to reduce. |
| **Prompt injection** | An attack that inserts text into the agent's input to make it act against its intended constraints. |
| **Sandboxed bash tool** | Claude Code's shell tool running inside an OS-level sandbox that enforces filesystem and network isolation for the command and its child processes. |
| **bubblewrap** | The Linux mechanism Claude Code uses to enforce its sandbox. |
| **Seatbelt** | The macOS mechanism Claude Code uses to enforce its sandbox. |
| **Network isolation** | The sandbox rule that only approved domains are reachable, with a permission prompt for a new domain and optional proxies for inspection. |
| **Managed settings** | Organisation policy files enforced through a precedence hierarchy so that local configuration cannot override them. |
| **MCP server** | An external server connected through the Model Context Protocol to extend the agent's tools; Anthropic does not security-audit any of them. |

## Frequently Asked Questions

**Q: What does "read-only by default" mean in Claude Code?**

In the article, read-only tools such as grep and file reads run without approval, and any operation with a side effect requires explicit approval: editing a file, running a shell command or making a network request. The current documentation ties this to Manual mode, where Claude Code starts read-only and asks first.

A "don't ask again" answer lasts permanently per repository and command for shell commands and until the session ends for file edits. Commands that match no rule fail closed and also require approval. Interactive terminal and VS Code sessions now start in auto mode instead, where a classifier model reviews actions in place of the user (see Gaps).

**Q: Why does Claude Code add a sandbox when every risky action already needs approval?**

Approval alone leads to approval fatigue and to users over-trusting repetitive prompts. The sandboxed bash tool sets the boundaries upfront: commands can write to the working directory, read elsewhere, and reach approved domains only. Fewer prompts are needed, and a command approved without reading its arguments still meets the operating system's limits.

The current sandboxing page adds two limits: sandboxing is off until the user turns it on, and it is not a security boundary, because whoever chooses the commands can have Claude rerun one outside the sandbox.

**Q: How is the sandbox enforced, and do child processes escape it?**

It relies on operating-system primitives, bubblewrap on Linux and Seatbelt on macOS, rather than on checks inside Claude Code. All child processes inherit the same constraints, so a script launched by an approved command is confined like the command itself. What escapes it is a command Claude reruns outside the sandbox, which prompts in Manual mode and can run without a prompt in auto mode, plus the file tools, hooks and local MCP servers, which never ran inside it.

**Q: A prompt injection succeeds and the agent tries to send a secret to an attacker's server. What still stands in the way?**

Two layers act independently:

- **Permissions.** The network request or the command that would send it is a side effect, so in Manual mode it needs approval unless it is allowlisted, and an unmatched command fails closed.
- **Sandbox network isolation.** When sandboxing is on, only approved domains are reachable from sandboxed commands, and a new domain triggers a permission prompt, which narrows the exfiltration path even if a command runs. The current documentation does not treat the sandbox as a security boundary, and a container or virtual machine is its advice for a hard limit.

This is the defence-in-depth argument of the article: the injection succeeds at the language level, but the execution environment stays constrained.

**Q: Is an MCP server safe to use because Claude Code supports MCP?**

No. Anthropic does not security-audit or manage any MCP server, though it reviews connectors against listing criteria before adding them to its directory. Project servers are defined in `.mcp.json`, which can be checked into source control, but servers at other scopes, claude.ai connectors and plugins are configured outside the repository. Permissions can be scoped per MCP tool, and the best practice is to write your own servers or use providers you trust.

**Q: How can an organisation prevent developers from loosening the security configuration?**

Enterprise deployments enforce managed settings through policy files, and settings follow a strict precedence hierarchy so that local configuration cannot override organisational policy. Teams also version-control permission configurations, rely on centralised audit logging and monitor usage through OpenTelemetry metrics.

## Gaps

The article was written from the Claude Code documentation in early 2026, and the product changes quickly; a re-read of the security page on 2026-12-29 and the unsourced points below show where it needs checking.

| Gap | Why it matters | What to read or verify |
|---|---|---|
| The article says risky commands such as `curl` and `wget` are blocked by default, while the current security page says that in Manual mode they prompt by default and are stopped only by a deny rule. | A reader may assume a block that is in fact an approval prompt. | The "Protect against prompt injection" section of the [Claude Code security documentation](https://code.claude.com/docs/en/security) (undated, accessed 2026-12-29). |
| The article describes a read-only-by-default model, while the current page names auto mode, where a classifier model reviews actions, as the built-in starting mode for interactive terminal and VS Code sessions, the read-only start applying to Manual mode. | The default a new user gets determines how many actions run without a human prompt. | The "Permission-based architecture" section of the [Claude Code security documentation](https://code.claude.com/docs/en/security) (undated, accessed 2026-12-29). |
| The article says write access is restricted to the project directory, while the current page describes that boundary as a Manual-mode permission prompt before file tools read or write outside the starting folder, so an approved Bash command can write anywhere the user account can unless sandboxing is on. | The filesystem protection and the sandbox are different guarantees, and the article merges them. | The "Working directory boundary" item of the [Claude Code security documentation](https://code.claude.com/docs/en/security) (undated, accessed 2026-12-29). |
| "Isolated context windows for web fetches" and "suspicious commands require re-approval even if previously allowlisted" do not match the current wording, which describes web page summaries made by a separate model call and prompts for commands Claude Code cannot fully analyse. | The listed prompt-injection layers may no longer correspond to documented mechanisms. | The "Additional safeguards" list of the [Claude Code security documentation](https://code.claude.com/docs/en/security) (undated, accessed 2026-12-29). |
| "MCP servers are explicitly allowlisted in source control" is narrower in the current page: project servers live in `.mcp.json`, but servers at other scopes, claude.ai connectors and plugins are configured outside the repository. | Reviewing the repository does not show every server a session can load. | The "MCP security" section of the [Claude Code security documentation](https://code.claude.com/docs/en/security) (undated, accessed 2026-12-29). |
| The tiered permission table and the modes `acceptEdits`, `plan` and `dontAsk` had no cited page. Checked on 2026-12-29: the three modes exist; a "don't ask again" answer lasts permanently per repository and command for Bash and until session end for file edits; the current table adds WebFetch and WebSearch rows, lets read-only tools run freely only inside the working and additional directories, and describes Manual mode only. | Modes and their names change between releases. | [Claude Code permissions documentation](https://code.claude.com/docs/en/permissions) and [permission modes documentation](https://code.claude.com/docs/en/permission-modes), both (undated, accessed 2026-12-29). |
| The sandbox sections read as a hard boundary. The current sandboxing page says sandboxing is off until the user turns it on and "isn't a security boundary": whoever chooses the commands can have Claude rerun one outside the sandbox, which prompts in Manual mode and can run unprompted in auto mode. Sandboxed commands write to the starting folder and a temporary folder, read most files, and reach the network through a local proxy that checks hostnames. The file tools, hooks and local MCP servers run outside it. bubblewrap and Seatbelt are confirmed. | The FAQ and the Conclusion rely on the sandbox to stop exfiltration; the current page recommends a container or virtual machine for a hard limit. | [Claude Code sandboxing documentation](https://code.claude.com/docs/en/sandboxing), [sandboxing reference](https://code.claude.com/docs/en/sandbox-reference) and [sandbox environments](https://code.claude.com/docs/en/sandbox-environments), all (undated, accessed 2026-12-29). |
| The authentication backends list Google Vertex AI, which the current page names Google Cloud's Agent Platform; Microsoft Foundry and Amazon Bedrock are confirmed. The IAM link in the references now redirects to the authentication page. | A reader looking for "Vertex AI" in the current docs will not find it under that name. | [Claude Code authentication documentation](https://code.claude.com/docs/en/authentication) (undated, accessed 2026-12-29). |
| The prerequisites recall that bubblewrap builds on Linux namespaces and that Seatbelt applies a sandbox profile on macOS. The bubblewrap README confirms the namespaces, and the Claude Code sandbox-environments page confirms that the macOS sandbox is Seatbelt; how Seatbelt profiles work is not documented in any source cited here. | The article itself names the tools but not how they work. | The [bubblewrap repository](https://github.com/containers/bubblewrap) README (undated, accessed 2026-12-29); no Apple page is cited for Seatbelt. |
| The OWASP pages and the Greshake et al. paper are listed in the references, but the body cites none of them for a specific claim. | A reader cannot tell which statement each source supports. | [OWASP, Command Injection](https://owasp.org/www-community/attacks/Command_Injection) and [Greshake et al. (2023)](https://arxiv.org/abs/2302.12173), to be tied to the input-sanitisation and prompt-injection paragraphs. |


## References

- [Anthropic – Claude Code Security Documentation](https://docs.anthropic.com/en/docs/claude-code/security)
- [Anthropic Trust Center – Security & Compliance Certifications](https://trust.anthropic.com)
- [Anthropic – Sandboxed Bash Tool and Agent Isolation](https://code.claude.com/docs/en/sandboxing)
- [Anthropic – Identity and Access Management (IAM) for Claude Code](https://code.claude.com/docs/en/iam)
- [OWASP Foundation – Command Injection](https://owasp.org/www-community/attacks/Command_Injection)
- [OWASP Foundation – OWASP Top 10 Web Application Security Risks](https://owasp.org/www-project-top-ten/)
- [Greshake et al. (2023) – *Not What You’ve Signed Up For: Compromising Real-World LLM-Integrated Applications with Indirect Prompt Injection*](https://arxiv.org/abs/2302.12173)

### Related articles

- [How Charrette Works: Architecture of an Agent Skill Collection That Plans Before It Codes]({{site.url_complet}}/2026/10/13/charrette-agent-skills-architecture/)
- [How the MCP Python SDK Server Works: Architecture, Request Lifecycle and Security]({{site.url_complet}}/2026/10/19/mcp-python-sdk-server-architecture-security/)
- [AI security and threats]({{site.url_complet}}/2025/01/22/machine-learning-security/)
- [Linux Isolation Primitives - Defense in Depth Beyond the Castle Model]({{site.url_complet}}/2026/06/29/linux-isolation-primitives-defense-in-depth/)
