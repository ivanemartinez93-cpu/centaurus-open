# Release procedure

1. Inspect all tracked files and the complete history for private information and license notices. Inspect the wheel and ensure no databases, secrets, private inventories or vendor code are distributed.
2. Run the checks in [Verification](VERIFICATION.md) from a clean checkout. Record exact versions and mark untested integrations explicitly.
3. Push to a private staging repository, verify the tree is identical to the reviewed source, and check the CI result. Set release visibility after reviewing the exact revision and its evidence.
4. Tag that revision using its version from `pyproject.toml` and confirm the public repository and tag anonymously. For a regression, publish a new patch from a tested revision and identify the affected version. A change in visibility cannot recall copies made by others.
