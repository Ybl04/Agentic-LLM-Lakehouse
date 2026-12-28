# Contributing

1. Pick an assigned GitHub issue and agree on its acceptance criteria.
2. Update `main` and create a branch, e.g. `feat/3-chutes-ingestion`.
3. Develop and run the documented smoke tests. Add relevant tests with each change.
4. Commit related files only. Use conventional prefixes (`feat:`, `fix:`, `docs:`, `test:`, `chore:`, `ci:`).
5. Open a PR targeting `main`, include test evidence and `Closes #<issue>` only if the issue is completed. Request a review from another teammate.
6. Resolve feedback and conflicts, then squash and merge after approval and successful CI.

Do not push directly to main. Keep PRs small; agree on interfaces and shared files before editing. Never commit secrets, raw traces or generated Lakehouse data. Use tiny permitted fixtures or synthetic test cases. Any dependency update must include the updated uv lockfile.
