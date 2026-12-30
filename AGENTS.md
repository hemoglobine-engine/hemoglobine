# Hemoglobine

## Mandatory reading for every session

Before starting any task, read these three files in full, in order. From the repository root, `python3 docs/animation-compendium/read.py` prints all three.

1. [Entry point](docs/animation-compendium/START-HERE.md)
2. [Laws](docs/animation-compendium/core/laws.md)
3. [Workflow](docs/animation-compendium/core/workflow.md)

Use the entry point to load the relevant chapters for animation work. Resolve compendium commands and paths from `docs/animation-compendium/`. Skip a second read if the full text is already in this session.

## Editor releases

Use the [release pipeline](docs/development.md#release-the-mac-editor). Run `tools/release.py prepare` to build the committed revision and draft the changelog. Check each feature and upgrade step against the diff before publishing through `tools/release.py publish TAG`. Creating a release directly on GitHub skips the changelog.
