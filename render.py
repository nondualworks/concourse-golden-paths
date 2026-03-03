#!/usr/bin/env python3
"""
render.py — Jinja2 template renderer for Concourse golden path pipelines.

Usage:
    python3 render.py <path-name> <variant> [--vars custom.yml] [--output custom-path.yml]

Examples:
    python3 render.py java-gradle minimal
    python3 render.py java-gradle full
    python3 render.py java-gradle minimal --vars my-vars.yml
    python3 render.py java-gradle minimal --output /tmp/pipeline.yml
"""

import argparse
import os
import sys
from typing import Optional

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined


def load_vars(vars_path: str) -> dict:
    with open(vars_path) as f:
        data = yaml.safe_load(f)
    return data or {}


def render(path_name: str, variant: str, vars_file: Optional[str], output_path: Optional[str]) -> None:
    repo_root = os.path.dirname(os.path.abspath(__file__))

    template_dir = os.path.join(repo_root, "paths", path_name)
    template_file = f"pipeline-{variant}.yml.j2"
    template_path = os.path.join(template_dir, template_file)

    if not os.path.isdir(template_dir):
        print(f"ERROR: path directory not found: {template_dir}", file=sys.stderr)
        sys.exit(1)

    if not os.path.isfile(template_path):
        print(f"ERROR: template not found: {template_path}", file=sys.stderr)
        sys.exit(1)

    # Load variables — defaults first, then optional custom vars on top
    defaults_path = os.path.join(template_dir, "defaults.yml")
    variables: dict = {}

    if os.path.isfile(defaults_path):
        variables.update(load_vars(defaults_path))
    else:
        print(f"WARNING: no defaults.yml found at {defaults_path}", file=sys.stderr)

    if vars_file:
        if not os.path.isfile(vars_file):
            print(f"ERROR: --vars file not found: {vars_file}", file=sys.stderr)
            sys.exit(1)
        variables.update(load_vars(vars_file))

    # Render template
    env = Environment(
        loader=FileSystemLoader(template_dir),
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    template = env.get_template(template_file)
    rendered = template.render(**variables)

    # Determine output path
    if output_path is None:
        examples_dir = os.path.join(repo_root, "examples")
        os.makedirs(examples_dir, exist_ok=True)
        output_path = os.path.join(examples_dir, f"{path_name}-{variant}.yml")

    with open(output_path, "w") as f:
        f.write(rendered)
        if not rendered.endswith("\n"):
            f.write("\n")

    print(f"Rendered: {output_path}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Render a Concourse golden path pipeline template."
    )
    parser.add_argument("path_name", help="Tech profile name (e.g. java-gradle, go, node)")
    parser.add_argument("variant", help="Pipeline variant: minimal or full")
    parser.add_argument(
        "--vars", dest="vars_file", default=None, help="Path to custom variables YAML file"
    )
    parser.add_argument(
        "--output", dest="output_path", default=None, help="Output file path (overrides default)"
    )

    args = parser.parse_args()
    render(args.path_name, args.variant, args.vars_file, args.output_path)


if __name__ == "__main__":
    main()
