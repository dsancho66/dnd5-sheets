#!/usr/bin/env python3
"""CLI for D&D 5e character sheet PDF generation."""

import argparse
import sys
from pathlib import Path
from .parser import parse_character, fix_character
from .renderer import render_pdf


def main():
    parser = argparse.ArgumentParser(
        description="Generate a printable D&D 5e character sheet PDF from a markdown file."
    )
    parser.add_argument(
        "input",
        help="Path to the character .md file"
    )
    parser.add_argument(
        "-o", "--output",
        help="Output PDF path (default: same name as input with .pdf extension)"
    )
    parser.add_argument(
        "--validate-only",
        action="store_true",
        help="Only validate the character file, don't generate PDF"
    )
    parser.add_argument(
        "--fix",
        action="store_true",
        help="Auto-fix computed values (initiative, spell save DC, attack bonus) in the .md file"
    )

    args = parser.parse_args()
    input_path = Path(args.input)

    if not input_path.exists():
        print(f"Error: {input_path} not found", file=sys.stderr)
        sys.exit(1)

    # Fix mode
    if args.fix:
        print(f"Fixing computed values in {input_path}...")
        fix_character(input_path)
        print("Done. Re-validating...")

    # Parse and validate
    try:
        char, warnings = parse_character(input_path)
    except Exception as e:
        print(f"Error parsing {input_path}: {e}", file=sys.stderr)
        sys.exit(1)

    # Show character summary
    print(f"\n  {char['name']} - {char['class']}")
    print(f"  {char['race']} | {char['alignment']}")
    print(f"  HP: {char['hp_max']} | AC: {char['ac']} | Prof: +{char['proficiency_bonus']}")
    print()

    # Show warnings
    if warnings:
        print("  WARNINGS:")
        for w in warnings:
            print(f"    ! {w}")
        print()
        if not args.fix:
            print("  Run with --fix to auto-correct these values.\n")
    else:
        print("  All computed values check out.\n")

    if args.validate_only:
        sys.exit(0)

    # Generate PDF
    if args.output:
        output_path = Path(args.output)
    else:
        output_path = input_path.with_suffix(".pdf")

    print(f"  Generating PDF: {output_path}")
    render_pdf(char, output_path)
    print(f"  Done!")


if __name__ == "__main__":
    main()
