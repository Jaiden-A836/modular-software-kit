# modular-software-kit (msk)

Modular software production factory and open-source commercialization CLI.

## Purpose

`modular-software-kit` (`msk`) automates repetitive software scaffolding and
open-source release preparation for both human developers and AI coding agents.

It combines two complementary systems:

1. **Modular Software Production Factory:** Generates independent, immediately
   runnable software projects by combining verified reusable components with
   deterministic, seeded variation.
2. **Commercialization & Distribution Toolkit:** Inspects, validates,
   smoke-tests, documents, wraps, and prepares both generated and existing
   projects for distribution.

## Architecture & Subsystems

The initial prototype is implemented in a single Python 3.10+ source file
(`msk.py`) using only the Python standard library:

- **Constants & Exit Codes:** Predictable numeric exit codes and machine-readable
  JSON envelopes (`--json`, `--non-interactive`).
- **Component Registry:** Verified components across `games`, `productivity`,
  and `utilities`, with explicit input/output interfaces and conflict rules.
- **Factory Engine:** Compatibility validation, seeded behavioral variation,
  fingerprint deduplication, batch generation, and cross-platform launchers
  (`run.sh`, `run.bat`).
- **Commercialization Toolkit:** Project inspection, AST syntax validation,
  subprocess smoke testing, release artifact auditing, and minimal Tkinter
  desktop UI wrapper scaffolding.
- **Git & GitHub Automation:** Safe local Git initialization and optional
  public/private GitHub publishing via `gh`.

## Project Structure

```text
.
├── bootstrap.sh            # Automated project initializer
├── msk.py          # Single-file Python 3.10+ CLI application
├── pyproject.toml          # Package metadata and console entry point
├── requirements.txt        # Dependency manifest (standard library first)
├── components/             # External declarative component definitions
├── templates/              # Reusable project scaffolding presets
├── scripts/                # Local verification utilities
├── generated/              # Default output directory for generated projects
├── README.md               # Authoritative project documentation
├── LICENSE                 # MIT License
└── .gitignore              # Python and future Rust ignore rules
```

## Quick Start

```bash
# List verified components
./.venv/bin/python msk.py components --json

# Generate 3 distinct game projects with a reproducible seed
./.venv/bin/python msk.py generate --category games --count 3 --seed 12345

# Inspect and verify a generated or existing project
./.venv/bin/python msk.py inspect ./generated/<project-name>
./.venv/bin/python msk.py verify ./generated/<project-name>

# Audit release artifacts or scaffold a minimal desktop UI wrapper
./.venv/bin/python msk.py release ./generated/<project-name> --apply
./.venv/bin/python msk.py ui ./generated/<project-name>
```

## Exit Codes

| Code | Meaning |
|---|---|
| `0` | Success |
| `2` | Invalid arguments |
| `3` | Invalid configuration |
| `4` | Missing external dependency (`git`, `gh`) |
| `5` | Component incompatibility |
| `6` | Generation failure |
| `7` | Verification failure |
| `8` | External integration failure |
| `9` | User cancellation / missing `--yes` confirmation |

## Future Rust Migration

Core data structures, compatibility validation, seeded generation, and
diagnostic reporting avoid dynamic metaprogramming, hidden global state, and
third-party runtime dependencies so each subsystem can be migrated cleanly into
pure Rust modules.

## License

MIT
