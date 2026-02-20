# CLAUDE.md — Byggsok

> This file provides context for AI assistants working on this repository.
> Update it as the project evolves.

## Project Overview

**Byggsok** er et prosjekt under **Minervapra**-organisasjonen. Navnet refererer til
byggesøk — søk i rettskilder for norsk bygningsrett ("bygg" = bygging, "søk" = søk).

**Repository**: `Minervapra/Byggsok`
**Status**: Planlegging — schema og referansefiler under utvikling.

**Visjon**: En MCP-server som gir Claude tilgang til strukturerte rettskilder
(plan- og bygningsloven, TEK17, tolkningsuttalelser m.m.), tilgjengelig fra
både Claude Code og claude.ai.

Se `AKSJONSPLAN.md` for detaljert fremdriftsplan.

## Repository Structure

```
Byggsok/
├── CLAUDE.md          # AI assistant context (this file)
├── AKSJONSPLAN.md     # Detaljert fremdriftsplan for hele prosjektet
├── data/              # Referansefiler (rettskilder)
│   ├── schema/        # JSON Schema for validering av frontmatter
│   ├── lov/           # Lovtekster (pbl., naboloven, etc.)
│   ├── forskrift/     # Forskrifter (TEK17, SAK10, etc.)
│   ├── veiledning/    # Veiledninger (VTEK17, VSAK10)
│   ├── tolkningsuttalelser/  # Fra KDD, DIBK
│   ├── forarbeider/   # Ot.prp., NOU-er
│   ├── rundskriv/     # H-rundskriv m.m.
│   └── temaveiledere/ # DIBKs temaveiledere
└── server/            # MCP-server (TypeScript, fase 2)
```

## Tech Stack

- **Referansefiler**: Markdown med YAML frontmatter
- **MCP-server**: TypeScript (planlagt)
- **MCP SDK**: `@modelcontextprotocol/sdk`
- **Package manager**: npm (planlagt)
- **Søk**: Tekstbasert i første versjon, embeddings i fase 4

## Development Workflow

### Getting Started

```bash
# Clone the repository
git clone <repo-url>
cd Byggsok

# Install dependencies (update when package manager is chosen)
# npm install / pip install -r requirements.txt / cargo build
```

### Common Commands

> Fill in as the project takes shape:
>
> | Command | Description |
> |---------|-------------|
> | `<build>` | Build the project |
> | `<dev>` | Run in development mode |
> | `<test>` | Run tests |
> | `<lint>` | Run linter |
> | `<format>` | Format code |

### Branch Conventions

- Feature branches should be descriptive: `feature/<description>`
- Bug fix branches: `fix/<description>`
- AI-generated branches use the `claude/` prefix

## Code Conventions

> Document project-specific conventions here as they are established:
>
> - **Naming**: (e.g., camelCase for variables, PascalCase for components)
> - **File organization**: (e.g., feature-based, layer-based)
> - **Import order**: (e.g., stdlib, third-party, local)
> - **Error handling**: (e.g., Result types, try/catch patterns)
> - **Testing**: (e.g., colocated tests, test directory, naming conventions)

## Architecture

> Document high-level architecture decisions here:
>
> - Data flow
> - Key abstractions
> - External integrations
> - API design patterns

## Environment & Configuration

> Document required environment variables and configuration:
>
> | Variable | Description | Required |
> |----------|-------------|----------|
> | _TBD_ | _TBD_ | _TBD_ |

## AI Assistant Guidelines

When working on this codebase:

1. **Read before writing** — Always read existing files before proposing changes.
2. **Minimal changes** — Make only the changes necessary to accomplish the task. Avoid unrelated refactors.
3. **Follow existing patterns** — Match the style, naming, and structure already present in the codebase.
4. **Test your changes** — Run the test suite after making changes. If no tests exist yet, consider adding them.
5. **Update this file** — When you establish new patterns, add dependencies, or change the project structure, update this CLAUDE.md to keep it accurate.
6. **Commit messages** — Use clear, descriptive commit messages that explain *why*, not just *what*.
7. **No secrets** — Never commit API keys, passwords, or other sensitive values. Use environment variables.
