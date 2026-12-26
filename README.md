# Bounty Filter

A read-only Python command that narrows a GitHub issue search to a short list of potential paid tasks. It runs locally with Python 3.10+ and the standard library.

## Try it offline

Download the repository and run these commands in its folder.

```sh
python bounty.py --file sample.json
python -m unittest -v
```

The fictional sample keeps the CSV export issue and skips the parser with an entry fee.

```text
1 lead. Verify funding, fees, AI rules and assignment before starting.
$50 | project-affiliated | AI wording found | 0 comments
  Bounty $50 for a CSV export fix
  https://github.com/example/demo/issues/1
```

## Search public issues

```sh
python bounty.py
python bounty.py --days 14 --min 40 --max 100 --json
```

The defaults cover seven days and amounts from 40 to 80. The search treats bare dollar signs as USD and also recognises USD and USDC. It does no currency conversion. Each run reads up to 100 recent public results for each of two searches, then removes duplicates. Results can be empty.

No sign-in is required. If GITHUB_TOKEN is already set, the script uses it for the GitHub API. Never put tokens into issues, source files or sample data.

## Reading the shortlist

1. A reward keyword and an amount must appear on the same line. The filter skips assigned or locked issues, obvious reposts, conflicting amounts and common fee, contest or proposal wording.
2. Issues from project members, owners or collaborators come first. AI permission wording and fewer comments break ties. Comments are a rough signal of activity, not a count of competitors.
3. Open the original issue. Check the latest comments, linked pull requests, contribution rules and payment terms. Get the maintainer to confirm assignment, AI use, the exact payout and acceptance criteria before doing the work.

The search cannot verify funding, detect every fee or guarantee payment. It never runs code from an issue, posts comments or submits work.

Built with AI assistance. Tests cover filtering, ranking and duplicate handling.
