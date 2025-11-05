# .claude Directory

This directory contains documentation and configuration files for Claude Code (AI-assisted development).

## Purpose

The `.claude/` directory keeps all AI/development guidance documentation organized in one place, separate from user-facing documentation and source code.

## Files

- **[CLAUDE.md](CLAUDE.md)** - Main guidance file for Claude Code
  - Production-grade code standards
  - Architecture patterns and best practices
  - Development commands and workflows
  - Code templates and common pitfalls

- **[TOKEN_MANAGEMENT.md](TOKEN_MANAGEMENT.md)** - Token management documentation
  - JWT token handling (app authentication)
  - Reddit OAuth token refresh patterns
  - Race condition prevention
  - Implementation utilities and examples

## How It Works

Claude Code automatically discovers and reads files in this directory to understand:
- Project architecture and patterns
- Code quality standards
- Security requirements
- Development workflows
- Common pitfalls to avoid

## Adding New Documentation

When adding new architectural documentation or development guides, place them in this directory:

```bash
.claude/
├── CLAUDE.md              # Main guidance (always read first)
├── TOKEN_MANAGEMENT.md    # Token/auth specific patterns
├── API_DESIGN.md          # Future: API design patterns
├── DEPLOYMENT.md          # Future: Deployment procedures
└── README.md              # This file
```

## Best Practices

- Keep documentation up-to-date as architecture evolves
- Document non-obvious patterns that require reading multiple files
- Include code examples and templates
- Reference specific file paths and line numbers when applicable
- Avoid generic advice - focus on project-specific patterns
