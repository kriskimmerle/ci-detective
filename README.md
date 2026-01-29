# ci-detective

**CI Failure Pattern Detector** - Find recurring issues in your CI pipeline.

## The Problem

Developers spend 20-40% of their time debugging broken CI pipelines. The same failures happen again and again:
- Flaky tests that pass on retry
- Dependency download timeouts
- Environment configuration drift
- Race conditions
- Resource exhaustion

But CI logs are cryptic, scattered across builds, and nobody connects the dots.

## The Solution

`ci-detective` analyzes failed CI runs across your repos and identifies:
- Recurring failure patterns
- Flaky tests
- Common error signatures
- Suggested fixes based on similar failures

## Status

🚧 **Work in Progress** - Foundation being laid

## Planned Features

- [ ] GitHub Actions log fetching
- [ ] GitLab CI support
- [ ] Pattern detection (regex + ML)
- [ ] Flaky test identification
- [ ] Failure clustering
- [ ] Historical trending
- [ ] Suggested fixes database
- [ ] Slack/Discord notifications

## Architecture (Draft)

```
ci-detective/
├── collectors/         # Fetch logs from CI providers
│   ├── github_actions.py
│   ├── gitlab_ci.py
│   └── base.py
├── analyzers/          # Pattern detection
│   ├── patterns.py
│   ├── flaky.py
│   └── clustering.py
├── database/           # Storage (SQLite for MVP)
│   └── schema.sql
└── cli.py              # Main CLI interface
```

## Next Steps

1. Implement GitHub Actions log collector
2. Build pattern matching engine
3. Add flaky test detector
4. Create CLI interface
5. Test on real repos

## License

MIT (planned)
