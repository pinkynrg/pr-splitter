import os

import argparse

from utilities.diff_parser import DiffParser
from utilities.dependency_analyzer import DependencyAnalyzer
from utilities.git_helpers import GitHelper
from utilities.leaf_candidate_finder import LeafCandidateFinder


def analyze_pr_structure(diff):

    parsed_diff = DiffParser.parse(diff)
    print(f"Parsed {len(parsed_diff)} files from diff")

    dependencies = DependencyAnalyzer.parse(parsed_diff)
    print(f"Analyzed dependencies for {len(dependencies)} files")

    # Debug: Print dependency information
    for dep in dependencies:
        print(f"File: {dep['path']}")
        print(f"  Language: {dep['language']}")
        print(f"  Imports: {len(dep['imports'])}")
        print(f"  Function calls: {len(dep['function_calls'])}")
        print(f"  Internal deps: {dep['internal_dependencies']}")
        print()

    leaf_candidates = LeafCandidateFinder.parse(dependencies)
    print(f"Found {len(leaf_candidates)} leaf candidates:")
    print(leaf_candidates)


def main():
    parser = argparse.ArgumentParser(
        description="Split a long branch into smaller ones."
    )

    # Positional argument for the source branch
    parser.add_argument(
        "source",
        help="Name of the branch you want to split."
    )

    # Optional flag for base branch
    parser.add_argument(
        "--base",
        default="main",
        help="Base branch to branch off from (default: main)."
    )

    parser.add_argument(
        "--debug",
        default=False,
        action="store_true",
        help="Run in debug mode."
    )

    args = parser.parse_args()

    if (args.debug):
        print("Running in debug mode...")
        base_dir = os.path.dirname(os.path.abspath(__file__))
        test_dir = os.path.join(base_dir, "test-cases", args.source)
        if os.path.isdir(test_dir):
            diff = GitHelper.diff(f"{test_dir}/main", f"{test_dir}/feature")
        else:
            print(f"Test directory {test_dir} does not exist.")
            return
    else:
        source_exists = GitHelper.branch_exists(args.source)
        base_exists = GitHelper.branch_exists(args.base)
        if (source_exists and base_exists):
            diff = GitHelper.diff(args.base, args.source)
        else:
            print(f"Branches {args.source} or {args.base} do not exist.")
            return

    analyze_pr_structure(diff)


if __name__ == "__main__":
    main()
