"""Modular Software Kit (msk) — Production Factory and Commercialization CLI.

Application Name:
    modular-software-kit (CLI: msk)

Purpose:
    Generate independent, immediately runnable software projects from verified
    reusable components, and provide commercialization utilities for inspecting,
    verifying, documenting, wrapping, and publishing software projects.

Architecture:
    1. Constants & Exit Codes: Explicit contracts for humans and AI agents.
    2. Shared Data Models: Serializable dataclasses ready for Rust migration.
    3. Component Registry: Verified components across games, productivity, and
       developer utilities with explicit interfaces and conflict rules.
    4. Factory Engine: Compatibility validation, deterministic seeded mutation,
       fingerprint deduplication, and cross-platform project assembly.
    5. Commercialization Toolkit: Project inspection, AST/subprocess diagnostics,
       documentation/release auditing, and minimal Tkinter UI wrapper scaffolding.
    6. Git & GitHub Automation: Safe local Git setup and optional `gh` publishing.
    7. CLI Dispatcher: Predictable subcommands with `--json` and `--dry-run`.

Prototype Limitations:
    - Single-file Python 3.10+ implementation using only the standard library.
    - Generates Python projects in this prototype; additional languages will be
      added in later iterations or during the Rust migration.

Basic Usage:
    python3 msk.py components --json
    python3 msk.py generate --category games --count 3 --seed 12345
    python3 msk.py inspect ./generated/<project>
    python3 msk.py verify ./generated/<project>
"""

from __future__ import annotations

import argparse
import ast
import dataclasses
import datetime
import hashlib
import inspect
import json
import platform
import random
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


# Section: Constants & Exit Codes

APP_NAME = "modular-software-kit"
CLI_NAME = "msk"
APP_VERSION = "0.1.0"
DEFAULT_OUTPUT_DIR = "generated"
DEFAULT_TIMEOUT_SECONDS = 10

EXIT_OK = 0
EXIT_INVALID_ARGS = 2
EXIT_INVALID_CONFIG = 3
EXIT_MISSING_DEPENDENCY = 4
EXIT_INCOMPATIBLE_COMPONENTS = 5
EXIT_GENERATION_FAILED = 6
EXIT_VERIFICATION_FAILED = 7
EXIT_EXTERNAL_FAILED = 8
EXIT_CANCELLED = 9

SUPPORTED_OS_TARGETS = ("windows", "macos", "linux")
SUPPORTED_CATEGORIES = ("games", "productivity", "utilities")
SENSITIVE_FILENAMES = (".env", "id_rsa", "id_ed25519", "credentials.json")
SENSITIVE_EXTENSIONS = (".pem", ".key", ".p12", ".pfx")


# Section: Shared Data Models

@dataclasses.dataclass(frozen=True)
class ComponentSpec:
    """Metadata and code payload for a reusable software component."""

    component_id: str
    name: str
    category: str
    role: str
    description: str
    language: str
    required_inputs: tuple[str, ...]
    produced_outputs: tuple[str, ...]
    state_keys: tuple[str, ...]
    conflicts: tuple[str, ...]
    verification_status: str
    code_snippet: str


@dataclasses.dataclass
class CommandResult:
    """Standardized response envelope for human and AI agent consumers."""

    success: bool
    command: str
    operation: str
    message: str
    data: dict[str, Any] = dataclasses.field(default_factory=dict)
    warnings: list[str] = dataclasses.field(default_factory=list)
    errors: list[str] = dataclasses.field(default_factory=list)
    artifacts: list[str] = dataclasses.field(default_factory=list)
    exit_code: int = EXIT_OK

    def to_dict(self) -> dict[str, Any]:
        return dataclasses.asdict(self)


# Section: Component Registry
# TEMPORARY — FOR PROTOTYPING ONLY.
# Built-in component definitions will be loaded from external manifests in Rust.

class ComponentRegistry:
    """Provides verified reusable components and compatibility validation."""

    @staticmethod
    def get_all_components() -> list[ComponentSpec]:
        return [
            ComponentSpec(
                component_id="game_grid_movement",
                name="Grid Movement Engine",
                category="games",
                role="movement",
                description="Discrete 2D grid movement with boundary clamping.",
                language="python",
                required_inputs=("grid_size",),
                produced_outputs=("player_pos",),
                state_keys=("player_x", "player_y"),
                conflicts=("game_lane_movement",),
                verification_status="verified",
                code_snippet=inspect.cleandoc("""
                    def move_player(state, direction):
                        deltas = {"w": (0, -1), "s": (0, 1), "a": (-1, 0), "d": (1, 0)}
                        dx, dy = deltas.get(direction, (0, 0))
                        limit = state["grid_size"] - 1
                        state["player_x"] = max(0, min(limit, state["player_x"] + dx))
                        state["player_y"] = max(0, min(limit, state["player_y"] + dy))
                """),
            ),
            ComponentSpec(
                component_id="game_lane_movement",
                name="Lane Switching Engine",
                category="games",
                role="movement",
                description="Horizontal multi-lane switching with forward progress.",
                language="python",
                required_inputs=("grid_size",),
                produced_outputs=("player_pos",),
                state_keys=("player_x", "player_y"),
                conflicts=("game_grid_movement",),
                verification_status="verified",
                code_snippet=inspect.cleandoc("""
                    def move_player(state, direction):
                        limit = state["grid_size"] - 1
                        if direction == "a":
                            state["player_x"] = max(0, state["player_x"] - 1)
                        elif direction == "d":
                            state["player_x"] = min(limit, state["player_x"] + 1)
                        state["player_y"] = (state["player_y"] + 1) % state["grid_size"]
                """),
            ),
            ComponentSpec(
                component_id="game_score_collectibles",
                name="Score & Collectibles Rules",
                category="games",
                role="rules",
                description="Collect targets to gain points until target score.",
                language="python",
                required_inputs=("player_pos",),
                produced_outputs=("game_status",),
                state_keys=("score", "target_x", "target_y"),
                conflicts=("game_survival_timer",),
                verification_status="verified",
                code_snippet=inspect.cleandoc("""
                    def evaluate_rules(state, rng):
                        if (state["player_x"], state["player_y"]) == (
                            state["target_x"], state["target_y"]
                        ):
                            state["score"] += 10
                            state["target_x"] = rng.randrange(state["grid_size"])
                            state["target_y"] = rng.randrange(state["grid_size"])
                        state["won"] = state["score"] >= state["goal_score"]
                """),
            ),
            ComponentSpec(
                component_id="game_survival_timer",
                name="Hazard Survival Rules",
                category="games",
                role="rules",
                description="Survive moving hazards for a target number of turns.",
                language="python",
                required_inputs=("player_pos",),
                produced_outputs=("game_status",),
                state_keys=("turns", "hazard_x", "hazard_y"),
                conflicts=("game_score_collectibles",),
                verification_status="verified",
                code_snippet=inspect.cleandoc("""
                    def evaluate_rules(state, rng):
                        state["hazard_x"] = rng.randrange(state["grid_size"])
                        state["hazard_y"] = rng.randrange(state["grid_size"])
                        if (state["player_x"], state["player_y"]) == (
                            state["hazard_x"], state["hazard_y"]
                        ):
                            state["alive"] = False
                        state["turns"] += 1
                        state["won"] = state["alive"] and state["turns"] >= state["goal_turns"]
                """),
            ),
            ComponentSpec(
                component_id="prod_json_storage",
                name="JSON Local Storage",
                category="productivity",
                role="storage",
                description="Stores structured records in a local JSON file.",
                language="python",
                required_inputs=("data_path",),
                produced_outputs=("records_io",),
                state_keys=("storage_file",),
                conflicts=("prod_sqlite_storage",),
                verification_status="verified",
                code_snippet=inspect.cleandoc("""
                    def load_records(path):
                        if not path.exists():
                            return []
                        return json.loads(path.read_text(encoding="utf-8"))

                    def save_records(path, records):
                        path.write_text(json.dumps(records, indent=2), encoding="utf-8")
                """),
            ),
            ComponentSpec(
                component_id="prod_sqlite_storage",
                name="SQLite Local Storage",
                category="productivity",
                role="storage",
                description="Stores structured records in a local SQLite database.",
                language="python",
                required_inputs=("data_path",),
                produced_outputs=("records_io",),
                state_keys=("storage_file",),
                conflicts=("prod_json_storage",),
                verification_status="verified",
                code_snippet=inspect.cleandoc("""
                    import sqlite3

                    def load_records(path):
                        with sqlite3.connect(path) as conn:
                            conn.execute(
                                "CREATE TABLE IF NOT EXISTS items "
                                "(id INTEGER PRIMARY KEY, title TEXT, tag TEXT, done INTEGER)"
                            )
                            rows = conn.execute(
                                "SELECT title, tag, done FROM items"
                            ).fetchall()
                        return [{"title": r[0], "tag": r[1], "done": bool(r[2])} for r in rows]

                    def save_records(path, records):
                        with sqlite3.connect(path) as conn:
                            conn.execute(
                                "CREATE TABLE IF NOT EXISTS items "
                                "(id INTEGER PRIMARY KEY, title TEXT, tag TEXT, done INTEGER)"
                            )
                            conn.execute("DELETE FROM items")
                            conn.executemany(
                                "INSERT INTO items (title, tag, done) VALUES (?, ?, ?)",
                                [(r["title"], r["tag"], int(r["done"])) for r in records],
                            )
                """),
            ),
            ComponentSpec(
                component_id="prod_task_workflow",
                name="Task & Tag Manager",
                category="productivity",
                role="workflow",
                description="Add, list, filter by tag, and complete tasks.",
                language="python",
                required_inputs=("records_io",),
                produced_outputs=("cli_actions",),
                state_keys=("records",),
                conflicts=("prod_habit_workflow",),
                verification_status="verified",
                code_snippet=inspect.cleandoc("""
                    def add_item(records, title, tag):
                        records.append({"title": title, "tag": tag, "done": False})

                    def summarize_items(records, tag_filter=""):
                        filtered = [
                            r for r in records
                            if not tag_filter or r.get("tag") == tag_filter
                        ]
                        return {
                            "total": len(filtered),
                            "completed": sum(1 for r in filtered if r.get("done")),
                            "items": filtered,
                        }
                """),
            ),
            ComponentSpec(
                component_id="prod_habit_workflow",
                name="Habit Streak Tracker",
                category="productivity",
                role="workflow",
                description="Track recurring habits and completion status.",
                language="python",
                required_inputs=("records_io",),
                produced_outputs=("cli_actions",),
                state_keys=("records",),
                conflicts=("prod_task_workflow",),
                verification_status="verified",
                code_snippet=inspect.cleandoc("""
                    def add_item(records, title, tag):
                        records.append({"title": title, "tag": tag, "done": True})

                    def summarize_items(records, tag_filter=""):
                        filtered = [
                            r for r in records
                            if not tag_filter or r.get("tag") == tag_filter
                        ]
                        return {
                            "total_checkins": len(filtered),
                            "active_habits": len({r["title"] for r in filtered}),
                            "items": filtered,
                        }
                """),
            ),
            ComponentSpec(
                component_id="util_dir_analyzer",
                name="Directory Size & Extension Analyzer",
                category="utilities",
                role="processor",
                description="Scans a directory and aggregates file counts and sizes.",
                language="python",
                required_inputs=("target_dir",),
                produced_outputs=("report_data",),
                state_keys=("scan_root",),
                conflicts=("util_text_search",),
                verification_status="verified",
                code_snippet=inspect.cleandoc("""
                    def process_directory(root_path, query=""):
                        counts = {}
                        total_bytes = 0
                        for item in root_path.rglob("*"):
                            if item.is_file():
                                ext = item.suffix.lower() or "(no_ext)"
                                counts[ext] = counts.get(ext, 0) + 1
                                total_bytes += item.stat().st_size
                        return {
                            "root": str(root_path),
                            "total_bytes": total_bytes,
                            "extensions": counts,
                        }
                """),
            ),
            ComponentSpec(
                component_id="util_text_search",
                name="Recursive Text Searcher",
                category="utilities",
                role="processor",
                description="Searches UTF-8 text files for a query string.",
                language="python",
                required_inputs=("target_dir",),
                produced_outputs=("report_data",),
                state_keys=("scan_root",),
                conflicts=("util_dir_analyzer",),
                verification_status="verified",
                code_snippet=inspect.cleandoc("""
                    def process_directory(root_path, query="def"):
                        matches = []
                        for item in root_path.rglob("*"):
                            if item.is_file() and item.stat().st_size < 512000:
                                try:
                                    text = item.read_text(encoding="utf-8")
                                except UnicodeDecodeError:
                                    continue
                                if query in text:
                                    matches.append(str(item.relative_to(root_path)))
                        return {
                            "root": str(root_path),
                            "query": query,
                            "match_count": len(matches),
                            "matches": matches[:25],
                        }
                """),
            ),
            ComponentSpec(
                component_id="util_json_reporter",
                name="JSON Report Formatter",
                category="utilities",
                role="formatter",
                description="Formats analysis output as indented JSON.",
                language="python",
                required_inputs=("report_data",),
                produced_outputs=("formatted_output",),
                state_keys=(),
                conflicts=("util_text_reporter",),
                verification_status="verified",
                code_snippet=inspect.cleandoc("""
                    def format_report(data):
                        return json.dumps(data, indent=2)
                """),
            ),
            ComponentSpec(
                component_id="util_text_reporter",
                name="Plain-Text Summary Formatter",
                category="utilities",
                role="formatter",
                description="Formats analysis output as readable key-value lines.",
                language="python",
                required_inputs=("report_data",),
                produced_outputs=("formatted_output",),
                state_keys=(),
                conflicts=("util_json_reporter",),
                verification_status="verified",
                code_snippet=inspect.cleandoc("""
                    def format_report(data):
                        lines = [f"{key}: {value}" for key, value in data.items()]
                        return "\\n".join(lines)
                """),
            ),
        ]

    @staticmethod
    def validate_combination(
        components: list[ComponentSpec],
        initial_inputs: set[str],
    ) -> tuple[bool, list[str]]:
        """Validate component verification, conflicts, and input/output wiring."""
        errors = []
        selected_ids = {comp.component_id for comp in components}
        available = set(initial_inputs)

        for comp in components:
            if comp.verification_status != "verified":
                errors.append(
                    f"Component '{comp.component_id}' is not verified."
                )
            for conflict_id in comp.conflicts:
                if conflict_id in selected_ids:
                    errors.append(
                        f"Conflict between '{comp.component_id}' and '{conflict_id}'."
                    )
            missing = [
                req for req in comp.required_inputs if req not in available
            ]
            if missing:
                errors.append(
                    f"Component '{comp.component_id}' missing inputs: {missing}."
                )
            available.update(comp.produced_outputs)

        return (len(errors) == 0, errors)


# Section: Software Production Factory

class ProjectFactory:
    """Generates independent, runnable projects with seeded variation."""

    @staticmethod
    def _initial_inputs_for_category(category: str) -> set[str]:
        mapping = {
            "games": {"grid_size"},
            "productivity": {"data_path"},
            "utilities": {"target_dir"},
        }
        return mapping.get(category, set())

    @staticmethod
    def _roles_for_category(category: str) -> tuple[str, ...]:
        mapping = {
            "games": ("movement", "rules"),
            "productivity": ("storage", "workflow"),
            "utilities": ("processor", "formatter"),
        }
        return mapping.get(category, ())

    @staticmethod
    def _build_game_source(
        project_name: str,
        components: list[ComponentSpec],
        params: dict[str, Any],
    ) -> str:
        snippets = "\n\n".join(comp.code_snippet for comp in components)
        return inspect.cleandoc(f"""
            \"\"\"Generated game project: {project_name}.\"\"\"

            import argparse
            import json
            import random


            {snippets}


            def run_simulation(seed, steps):
                rng = random.Random(seed)
                state = {{
                    "grid_size": {params["grid_size"]},
                    "player_x": 0,
                    "player_y": 0,
                    "target_x": {params["grid_size"] - 1},
                    "target_y": {params["grid_size"] - 1},
                    "hazard_x": 1,
                    "hazard_y": 1,
                    "score": 0,
                    "turns": 0,
                    "goal_score": {params["goal_score"]},
                    "goal_turns": {params["goal_turns"]},
                    "alive": True,
                    "won": False,
                }}
                moves = ["w", "a", "s", "d"]
                for _ in range(steps):
                    if not state["alive"] or state["won"]:
                        break
                    move_player(state, rng.choice(moves))
                    evaluate_rules(state, rng)
                return state


            def main():
                parser = argparse.ArgumentParser(description="{project_name}")
                parser.add_argument("--seed", type=int, default={params["seed"]})
                parser.add_argument("--steps", type=int, default=15)
                parser.add_argument("--smoke-test", action="store_true")
                args = parser.parse_args()
                result = run_simulation(args.seed, 5 if args.smoke_test else args.steps)
                print(json.dumps(result, indent=2))


            if __name__ == "__main__":
                main()
        """)

    @staticmethod
    def _build_productivity_source(
        project_name: str,
        components: list[ComponentSpec],
        params: dict[str, Any],
    ) -> str:
        snippets = "\n\n".join(comp.code_snippet for comp in components)
        ext = ".db" if params["storage_ext"] == "sqlite" else ".json"
        return inspect.cleandoc(f"""
            \"\"\"Generated productivity project: {project_name}.\"\"\"

            import argparse
            import json
            from pathlib import Path


            {snippets}


            def main():
                parser = argparse.ArgumentParser(description="{project_name}")
                parser.add_argument("--add", help="Add a new item title")
                parser.add_argument("--tag", default="{params["default_tag"]}")
                parser.add_argument("--filter-tag", default="")
                parser.add_argument("--data-file", default="data{ext}")
                parser.add_argument("--smoke-test", action="store_true")
                args = parser.parse_args()

                data_path = Path(args.data_file)
                if args.smoke_test:
                    sample = []
                    add_item(sample, "Smoke test entry", args.tag)
                    print(json.dumps(summarize_items(sample), indent=2))
                    return

                records = load_records(data_path)
                if args.add:
                    add_item(records, args.add, args.tag)
                    save_records(data_path, records)
                print(json.dumps(summarize_items(records, args.filter_tag), indent=2))


            if __name__ == "__main__":
                main()
        """)

    @staticmethod
    def _build_utility_source(
        project_name: str,
        components: list[ComponentSpec],
        params: dict[str, Any],
    ) -> str:
        snippets = "\n\n".join(comp.code_snippet for comp in components)
        return inspect.cleandoc(f"""
            \"\"\"Generated developer utility: {project_name}.\"\"\"

            import argparse
            import json
            from pathlib import Path


            {snippets}


            def main():
                parser = argparse.ArgumentParser(description="{project_name}")
                parser.add_argument("--path", default=".")
                parser.add_argument("--query", default="{params["default_query"]}")
                parser.add_argument("--smoke-test", action="store_true")
                args = parser.parse_args()

                target = Path(args.path).resolve()
                report = process_directory(target, args.query)
                print(format_report(report))


            if __name__ == "__main__":
                main()
        """)

    @staticmethod
    def _generate_variation_params(
        category: str,
        rng: random.Random,
        components: list[ComponentSpec],
        seed: int,
    ) -> dict[str, Any]:
        if category == "games":
            return {
                "seed": seed,
                "grid_size": rng.choice([5, 6, 8, 10]),
                "goal_score": rng.choice([20, 30, 50]),
                "goal_turns": rng.choice([8, 12, 16]),
            }
        if category == "productivity":
            is_sqlite = any(
                c.component_id == "prod_sqlite_storage" for c in components
            )
            return {
                "seed": seed,
                "storage_ext": "sqlite" if is_sqlite else "json",
                "default_tag": rng.choice(["general", "work", "personal", "focus"]),
            }
        return {
            "seed": seed,
            "default_query": rng.choice(["def", "import", "TODO", "class"]),
        }

    @staticmethod
    def _fingerprint(
        components: list[ComponentSpec],
        params: dict[str, Any],
    ) -> str:
        payload = {
            "components": sorted(c.component_id for c in components),
            "params": {k: v for k, v in params.items() if k != "seed"},
        }
        raw = json.dumps(payload, sort_keys=True).encode("utf-8")
        return hashlib.sha256(raw).hexdigest()[:12]

    @staticmethod
    def _write_launchers(
        project_dir: Path,
        os_targets: list[str],
    ) -> list[str]:
        created = []
        if "linux" in os_targets or "macos" in os_targets:
            sh_path = project_dir / "run.sh"
            sh_path.write_text(
                "#!/usr/bin/env bash\nset -euo pipefail\n"
                "python3 \"$(dirname \"$0\")/main.py\" \"$@\"\n",
                encoding="utf-8",
            )
            sh_path.chmod(sh_path.stat().st_mode | stat.S_IXUSR)
            created.append(str(sh_path))

        if "windows" in os_targets:
            bat_path = project_dir / "run.bat"
            bat_path.write_text(
                "@echo off\r\npython \"%~dp0main.py\" %*\r\n",
                encoding="utf-8",
            )
            created.append(str(bat_path))
        return created

    @classmethod
    def generate_batch(
        cls,
        category: str,
        count: int,
        seed: int,
        output_root: Path,
        os_targets: list[str],
        dry_run: bool,
    ) -> CommandResult:
        """Generate one or more distinct, verified projects."""
        if category not in SUPPORTED_CATEGORIES:
            return CommandResult(
                success=False,
                command="generate",
                operation="validate_category",
                message=f"Unsupported category '{category}'.",
                errors=[f"Choose from: {', '.join(SUPPORTED_CATEGORIES)}"],
                exit_code=EXIT_INVALID_ARGS,
            )

        all_comps = [
            c for c in ComponentRegistry.get_all_components()
            if c.category == category and c.verification_status == "verified"
        ]
        roles = cls._roles_for_category(category)
        by_role = {
            role: [c for c in all_comps if c.role == role]
            for role in roles
        }
        if any(not items for items in by_role.values()):
            return CommandResult(
                success=False,
                command="generate",
                operation="discover_components",
                message=f"Insufficient verified components for '{category}'.",
                exit_code=EXIT_INCOMPATIBLE_COMPONENTS,
            )

        rng = random.Random(seed)
        seen_fingerprints = set()
        generated_projects = []
        artifacts = []
        warnings = []
        max_attempts = count * 12
        attempts = 0

        while len(generated_projects) < count and attempts < max_attempts:
            attempts += 1
            chosen = [rng.choice(by_role[role]) for role in roles]
            initial_inputs = cls._initial_inputs_for_category(category)
            valid, _ = ComponentRegistry.validate_combination(
                components=chosen,
                initial_inputs=initial_inputs,
            )
            if not valid:
                continue

            project_seed = rng.randrange(1, 10**9)
            params = cls._generate_variation_params(
                category=category,
                rng=rng,
                components=chosen,
                seed=project_seed,
            )
            fp = cls._fingerprint(chosen, params)
            if fp in seen_fingerprints:
                continue
            seen_fingerprints.add(fp)

            index = len(generated_projects) + 1
            project_name = f"{category}-{seed}-{index}-{fp[:6]}"
            project_dir = output_root / project_name

            if category == "games":
                source_code = cls._build_game_source(project_name, chosen, params)
            elif category == "productivity":
                source_code = cls._build_productivity_source(
                    project_name, chosen, params
                )
            else:
                source_code = cls._build_utility_source(
                    project_name, chosen, params
                )

            manifest = {
                "project_name": project_name,
                "category": category,
                "factory_name": APP_NAME,
                "factory_version": APP_VERSION,
                "seed": seed,
                "project_seed": project_seed,
                "fingerprint": fp,
                "os_targets": os_targets,
                "components": [c.component_id for c in chosen],
                "parameters": params,
            }

            if not dry_run:
                output_root.mkdir(parents=True, exist_ok=True)
                with tempfile.TemporaryDirectory(dir=output_root) as tmp_str:
                    tmp_dir = Path(tmp_str)
                    (tmp_dir / "main.py").write_text(source_code, encoding="utf-8")
                    (tmp_dir / "project-manifest.json").write_text(
                        json.dumps(manifest, indent=2), encoding="utf-8"
                    )
                    (tmp_dir / "README.md").write_text(
                        f"# {project_name}\n\n"
                        f"Generated by `{APP_NAME}` ({category}).\n\n"
                        f"## Run\n\n```bash\npython3 main.py --smoke-test\n```\n",
                        encoding="utf-8",
                    )
                    (tmp_dir / ".gitignore").write_text(
                        "__pycache__/\n*.pyc\n*.db\n", encoding="utf-8"
                    )
                    (tmp_dir / "LICENSE").write_text(
                        _mit_license_text(project_name), encoding="utf-8"
                    )
                    cls._write_launchers(tmp_dir, os_targets)
                    if project_dir.exists():
                        return CommandResult(
                            success=False,
                            command="generate",
                            operation="write_project",
                            message=f"Destination already exists: {project_dir}",
                            exit_code=EXIT_GENERATION_FAILED,
                        )
                    shutil.move(str(tmp_dir), str(project_dir))
                artifacts.append(str(project_dir))

            generated_projects.append({
                "project_name": project_name,
                "path": str(project_dir),
                "components": manifest["components"],
                "fingerprint": fp,
                "parameters": params,
                "os_targets": os_targets,
            })

        if len(generated_projects) < count:
            warnings.append(
                f"Requested {count} distinct projects, but only "
                f"{len(generated_projects)} unique combinations were available."
            )

        return CommandResult(
            success=True,
            command="generate",
            operation="batch_generate",
            message=(
                f"Prepared {len(generated_projects)} project(s) "
                f"{'(dry-run)' if dry_run else ''}."
            ).strip(),
            data={
                "category": category,
                "seed": seed,
                "projects": generated_projects,
            },
            warnings=warnings,
            artifacts=artifacts,
            exit_code=EXIT_OK,
        )


# Section: Commercialization Toolkit

class CommercializationToolkit:
    """Inspects, verifies, audits, and wraps generated or existing projects."""

    @staticmethod
    def inspect_project(project_path: Path) -> CommandResult:
        if not project_path.exists() or not project_path.is_dir():
            return CommandResult(
                success=False,
                command="inspect",
                operation="locate_project",
                message=f"Project directory not found: {project_path}",
                exit_code=EXIT_INVALID_ARGS,
            )

        files = [p for p in project_path.rglob("*") if p.is_file()]
        extensions = sorted({p.suffix.lower() for p in files if p.suffix})
        languages = []
        if ".py" in extensions:
            languages.append("python")
        if ".rs" in extensions:
            languages.append("rust")
        if ".js" in extensions or ".ts" in extensions:
            languages.append("javascript/typescript")

        entry_points = [
            str(p.relative_to(project_path))
            for p in files
            if p.name in ("main.py", "app.py", "cli.py", "msk.py")
        ]

        data = {
            "path": str(project_path.resolve()),
            "languages": languages,
            "entry_points": entry_points,
            "has_readme": (project_path / "README.md").exists(),
            "has_license": (project_path / "LICENSE").exists(),
            "has_gitignore": (project_path / ".gitignore").exists(),
            "has_git": (project_path / ".git").exists(),
            "has_manifest": (project_path / "project-manifest.json").exists(),
            "file_count": len(files),
        }
        return CommandResult(
            success=True,
            command="inspect",
            operation="inspect_directory",
            message=f"Inspected '{project_path.name}'.",
            data=data,
            exit_code=EXIT_OK,
        )

    @staticmethod
    def verify_project(
        project_path: Path,
        timeout_seconds: int,
    ) -> CommandResult:
        if not project_path.exists() or not project_path.is_dir():
            return CommandResult(
                success=False,
                command="verify",
                operation="locate_project",
                message=f"Project directory not found: {project_path}",
                exit_code=EXIT_INVALID_ARGS,
            )

        passed = []
        failed = []
        warnings = []
        py_files = sorted(project_path.rglob("*.py"))

        for py_file in py_files:
            try:
                ast.parse(py_file.read_text(encoding="utf-8"))
                passed.append(f"syntax:{py_file.relative_to(project_path)}")
            except SyntaxError as exc:
                failed.append(
                    f"syntax:{py_file.relative_to(project_path)} ({exc.msg})"
                )

        entry = project_path / "main.py"
        smoke_output = ""
        if entry.exists() and not failed:
            try:
                proc = subprocess.run(
                    [sys.executable, str(entry), "--smoke-test"],
                    cwd=project_path,
                    capture_output=True,
                    text=True,
                    timeout=timeout_seconds,
                    check=False,
                )
                smoke_output = proc.stdout.strip()
                if proc.returncode == 0:
                    passed.append("smoke_test:main.py")
                else:
                    failed.append(
                        f"smoke_test:main.py (exit {proc.returncode}: "
                        f"{proc.stderr.strip()})"
                    )
            except subprocess.TimeoutExpired:
                failed.append(
                    f"smoke_test:main.py (timed out after {timeout_seconds}s)"
                )
        elif not entry.exists():
            warnings.append("No main.py entry point found; smoke test skipped.")

        ok = len(failed) == 0
        return CommandResult(
            success=ok,
            command="verify",
            operation="static_and_smoke_verify",
            message="Verification passed." if ok else "Verification failed.",
            data={
                "host_os": platform.system().lower(),
                "passed_checks": passed,
                "failed_checks": failed,
                "smoke_output": smoke_output,
            },
            warnings=warnings,
            errors=failed,
            exit_code=EXIT_OK if ok else EXIT_VERIFICATION_FAILED,
        )

    @staticmethod
    def prepare_release(
        project_path: Path,
        apply_fixes: bool,
        dry_run: bool,
    ) -> CommandResult:
        if not project_path.exists() or not project_path.is_dir():
            return CommandResult(
                success=False,
                command="release",
                operation="audit_release",
                message=f"Project directory not found: {project_path}",
                exit_code=EXIT_INVALID_ARGS,
            )

        required = ("README.md", "LICENSE", ".gitignore")
        missing = [name for name in required if not (project_path / name).exists()]
        artifacts = []

        if apply_fixes and missing and not dry_run:
            if "README.md" in missing:
                readme = project_path / "README.md"
                readme.write_text(
                    f"# {project_path.name}\n\n"
                    "Project documentation generated by `msk release`.\n",
                    encoding="utf-8",
                )
                artifacts.append(str(readme))
            if "LICENSE" in missing:
                lic = project_path / "LICENSE"
                lic.write_text(_mit_license_text(project_path.name), encoding="utf-8")
                artifacts.append(str(lic))
            if ".gitignore" in missing:
                gi = project_path / ".gitignore"
                gi.write_text("__pycache__/\n*.pyc\n.venv/\n", encoding="utf-8")
                artifacts.append(str(gi))

        return CommandResult(
            success=True,
            command="release",
            operation="audit_release",
            message=(
                "All release artifacts present."
                if not missing
                else f"Missing release artifacts: {', '.join(missing)}"
            ),
            data={
                "missing": missing,
                "applied_fixes": apply_fixes and not dry_run,
            },
            artifacts=artifacts,
            exit_code=EXIT_OK,
        )

    @staticmethod
    def scaffold_ui_wrapper(
        project_path: Path,
        dry_run: bool,
    ) -> CommandResult:
        entry = project_path / "main.py"
        if not entry.exists():
            return CommandResult(
                success=False,
                command="ui",
                operation="scaffold_wrapper",
                message=f"No main.py found in {project_path}.",
                exit_code=EXIT_INVALID_ARGS,
            )

        wrapper_path = project_path / "ui_wrapper.py"
        if wrapper_path.exists():
            return CommandResult(
                success=True,
                command="ui",
                operation="scaffold_wrapper",
                message="ui_wrapper.py already exists; preserved.",
                artifacts=[str(wrapper_path)],
                exit_code=EXIT_OK,
            )

        wrapper_code = inspect.cleandoc(f"""
            \"\"\"Minimal Tkinter desktop wrapper for {project_path.name}.\"\"\"

            import subprocess
            import sys
            import tkinter as tk
            from pathlib import Path


            def run_cli(output_widget):
                proc = subprocess.run(
                    [sys.executable, str(Path(__file__).parent / "main.py"), "--smoke-test"],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                output_widget.delete("1.0", tk.END)
                output_widget.insert(tk.END, proc.stdout or proc.stderr)


            def main():
                root = tk.Tk()
                root.title("{project_path.name}")
                text = tk.Text(root, width=70, height=20)
                text.pack(padx=10, pady=10)
                btn = tk.Button(root, text="Run", command=lambda: run_cli(text))
                btn.pack(pady=(0, 10))
                root.mainloop()


            if __name__ == "__main__":
                main()
        """)

        if not dry_run:
            wrapper_path.write_text(wrapper_code, encoding="utf-8")

        return CommandResult(
            success=True,
            command="ui",
            operation="scaffold_wrapper",
            message=(
                "Would create ui_wrapper.py (dry-run)."
                if dry_run
                else "Created minimal Tkinter wrapper ui_wrapper.py."
            ),
            artifacts=[str(wrapper_path)] if not dry_run else [],
            exit_code=EXIT_OK,
        )


# Section: Git & GitHub Automation

class GitAutomation:
    """Safe local Git initialization and optional GitHub CLI publishing."""

    @staticmethod
    def _find_sensitive_files(project_path: Path) -> list[str]:
        flagged = []
        for item in project_path.rglob("*"):
            if ".git" in item.parts or not item.is_file():
                continue
            if (
                item.name in SENSITIVE_FILENAMES
                or item.suffix.lower() in SENSITIVE_EXTENSIONS
            ):
                flagged.append(str(item.relative_to(project_path)))
        return flagged

    @staticmethod
    def init_repo(
        project_path: Path,
        commit: bool,
        dry_run: bool,
    ) -> CommandResult:
        if not shutil.which("git"):
            return CommandResult(
                success=False,
                command="git",
                operation="git_init",
                message="git is not installed.",
                exit_code=EXIT_MISSING_DEPENDENCY,
            )
        if not project_path.exists() or not project_path.is_dir():
            return CommandResult(
                success=False,
                command="git",
                operation="git_init",
                message=f"Directory not found: {project_path}",
                exit_code=EXIT_INVALID_ARGS,
            )

        already_git = (project_path / ".git").exists()
        if dry_run:
            return CommandResult(
                success=True,
                command="git",
                operation="git_init",
                message="Dry-run: would initialize Git repository.",
                data={"already_git": already_git, "commit": commit},
                exit_code=EXIT_OK,
            )

        if not already_git:
            subprocess.run(["git", "init", "-q"], cwd=project_path, check=True)

        if commit:
            subprocess.run(["git", "add", "."], cwd=project_path, check=True)
            subprocess.run(
                ["git", "commit", "-q", "-m", f"Initial commit for {project_path.name}"],
                cwd=project_path,
                check=False,
            )

        return CommandResult(
            success=True,
            command="git",
            operation="git_init",
            message=(
                "Existing Git repository preserved."
                if already_git
                else "Initialized local Git repository."
            ),
            data={"path": str(project_path.resolve()), "already_git": already_git},
            exit_code=EXIT_OK,
        )

    @classmethod
    def publish_github(
        cls,
        project_path: Path,
        visibility: str,
        yes: bool,
        dry_run: bool,
    ) -> CommandResult:
        if not shutil.which("gh"):
            return CommandResult(
                success=False,
                command="publish",
                operation="github_publish",
                message="GitHub CLI (gh) is not installed.",
                exit_code=EXIT_MISSING_DEPENDENCY,
            )

        sensitive = cls._find_sensitive_files(project_path)
        if sensitive:
            return CommandResult(
                success=False,
                command="publish",
                operation="security_scan",
                message="Aborted publish: potentially sensitive files detected.",
                errors=sensitive,
                exit_code=EXIT_EXTERNAL_FAILED,
            )

        if dry_run:
            return CommandResult(
                success=True,
                command="publish",
                operation="github_publish",
                message=(
                    f"Dry-run: would create {visibility} GitHub repo "
                    f"'{project_path.name}'."
                ),
                data={"visibility": visibility, "repo_name": project_path.name},
                exit_code=EXIT_OK,
            )

        if not yes:
            return CommandResult(
                success=False,
                command="publish",
                operation="confirm_publish",
                message="Publishing requires explicit --yes confirmation.",
                exit_code=EXIT_CANCELLED,
            )

        auth = subprocess.run(
            ["gh", "auth", "status"],
            capture_output=True,
            text=True,
            check=False,
        )
        if auth.returncode != 0:
            return CommandResult(
                success=False,
                command="publish",
                operation="gh_auth",
                message="gh CLI is not authenticated. Run 'gh auth login'.",
                exit_code=EXIT_EXTERNAL_FAILED,
            )

        vis_flag = "--public" if visibility == "public" else "--private"
        proc = subprocess.run(
            [
                "gh",
                "repo",
                "create",
                project_path.name,
                vis_flag,
                f"--source={project_path}",
                "--remote=origin",
                "--push",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            return CommandResult(
                success=False,
                command="publish",
                operation="github_publish",
                message="GitHub repository creation failed.",
                errors=[proc.stderr.strip()],
                exit_code=EXIT_EXTERNAL_FAILED,
            )

        return CommandResult(
            success=True,
            command="publish",
            operation="github_publish",
            message=f"Published '{project_path.name}' to GitHub ({visibility}).",
            data={"output": proc.stdout.strip(), "visibility": visibility},
            exit_code=EXIT_OK,
        )


# Section: Internal Helpers

def _mit_license_text(owner: str) -> str:
    year = datetime.datetime.now().year
    return inspect.cleandoc(f"""
        MIT License

        Copyright (c) {year} {owner}

        Permission is hereby granted, free of charge, to any person obtaining a copy
        of this software and associated documentation files (the "Software"), to deal
        in the Software without restriction, including without limitation the rights
        to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
        copies of the Software, and to permit persons to whom the Software is
        furnished to do so, subject to the following conditions:

        The above copyright notice and this permission notice shall be included in all
        copies or substantial portions of the Software.

        THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
        IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
        FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
        AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
        LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
        OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
        SOFTWARE.
    """)


def _emit_result(result: CommandResult, as_json: bool) -> None:
    if as_json:
        print(json.dumps(result.to_dict(), indent=2))
        return
    status = "OK" if result.success else "ERROR"
    print(f"[{status}] {result.command}: {result.message}")
    for warn in result.warnings:
        print(f"  Warning: {warn}")
    for err in result.errors:
        print(f"  Error: {err}")
    for artifact in result.artifacts:
        print(f"  Artifact: {artifact}")


def _parse_os_targets(raw_os: str) -> list[str]:
    if raw_os == "all":
        return list(SUPPORTED_OS_TARGETS)
    return [raw_os]


# Section: CLI Entry Point

def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=CLI_NAME,
        description=f"{APP_NAME} ({CLI_NAME}) — Modular Software Factory & Toolkit",
    )
    parser.add_argument(
        "--json", action="store_true", help="Emit machine-readable JSON output."
    )
    parser.add_argument(
        "--non-interactive",
        action="store_true",
        help="Never prompt for interactive input.",
    )

    sub = parser.add_subparsers(dest="subcommand", required=True)

    sub.add_parser("version", help="Show application version.")
    sub.add_parser("components", help="List available verified components.")

    gen = sub.add_parser("generate", help="Generate modular software projects.")
    gen.add_argument("--category", choices=SUPPORTED_CATEGORIES, required=True)
    gen.add_argument("--count", type=int, default=1)
    gen.add_argument("--seed", type=int, default=42)
    gen.add_argument("--output", default=DEFAULT_OUTPUT_DIR)
    gen.add_argument(
        "--os",
        dest="target_os",
        choices=("windows", "macos", "linux", "all"),
        default="all",
    )
    gen.add_argument("--dry-run", action="store_true")

    insp = sub.add_parser("inspect", help="Inspect an existing project directory.")
    insp.add_argument("path")

    ver = sub.add_parser("verify", help="Run syntax and smoke-test diagnostics.")
    ver.add_argument("path")
    ver.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT_SECONDS)

    rel = sub.add_parser("release", help="Audit or generate release artifacts.")
    rel.add_argument("path")
    rel.add_argument("--apply", action="store_true")
    rel.add_argument("--dry-run", action="store_true")

    ui = sub.add_parser("ui", help="Generate a minimal Tkinter UI wrapper.")
    ui.add_argument("path")
    ui.add_argument("--dry-run", action="store_true")

    git_cmd = sub.add_parser("git", help="Initialize local Git safely.")
    git_cmd.add_argument("action", choices=("init",))
    git_cmd.add_argument("path")
    git_cmd.add_argument("--commit", action="store_true")
    git_cmd.add_argument("--dry-run", action="store_true")

    pub = sub.add_parser("publish", help="Publish project via GitHub CLI (gh).")
    pub.add_argument("path")
    pub.add_argument("--visibility", choices=("public", "private"), default="public")
    pub.add_argument("--yes", action="store_true")
    pub.add_argument("--dry-run", action="store_true")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    match args.subcommand:
        case "version":
            result = CommandResult(
                success=True,
                command="version",
                operation="show_version",
                message=f"{APP_NAME} ({CLI_NAME}) v{APP_VERSION}",
                data={"name": APP_NAME, "cli": CLI_NAME, "version": APP_VERSION},
            )
        case "components":
            comps = [
                dataclasses.asdict(c)
                for c in ComponentRegistry.get_all_components()
            ]
            result = CommandResult(
                success=True,
                command="components",
                operation="list_components",
                message=f"Found {len(comps)} verified components.",
                data={"components": comps},
            )
        case "generate":
            result = ProjectFactory.generate_batch(
                category=args.category,
                count=args.count,
                seed=args.seed,
                output_root=Path(args.output),
                os_targets=_parse_os_targets(args.target_os),
                dry_run=args.dry_run,
            )
        case "inspect":
            result = CommercializationToolkit.inspect_project(Path(args.path))
        case "verify":
            result = CommercializationToolkit.verify_project(
                project_path=Path(args.path),
                timeout_seconds=args.timeout,
            )
        case "release":
            result = CommercializationToolkit.prepare_release(
                project_path=Path(args.path),
                apply_fixes=args.apply,
                dry_run=args.dry_run,
            )
        case "ui":
            result = CommercializationToolkit.scaffold_ui_wrapper(
                project_path=Path(args.path),
                dry_run=args.dry_run,
            )
        case "git":
            result = GitAutomation.init_repo(
                project_path=Path(args.path),
                commit=args.commit,
                dry_run=args.dry_run,
            )
        case "publish":
            result = GitAutomation.publish_github(
                project_path=Path(args.path),
                visibility=args.visibility,
                yes=args.yes,
                dry_run=args.dry_run,
            )
        case _:
            result = CommandResult(
                success=False,
                command="unknown",
                operation="dispatch",
                message="Unknown command.",
                exit_code=EXIT_INVALID_ARGS,
            )

    _emit_result(result, as_json=args.json)
    return result.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
