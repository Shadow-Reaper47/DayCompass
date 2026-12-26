# Protecting main

**Status at the RC audit** — GitHub returned `protected: false`. The repository is public. The connected GitHub integration could read rulesets but GitHub denied rule creation (HTTP 403). The proposed JSON in this repository cannot enforce a rule by itself.

## Intended policy

- Keep release work in a branch and open a pull request.
- Prevent deletion and force pushes to `main`. Require resolved review conversations.
- Require the branch to be up to date and all three GitHub Actions jobs to succeed.
- The sample allows a solo maintainer to merge after checks. Set the approval count to one once a second reviewer is available.

## Activation by an administrator

With repository administration access, review [the ruleset](../.github/rulesets/main.json) against existing rules before creating it. In GitHub, open **Settings → Rules → Rulesets** and import the JSON or configure the same rules. Avoid duplicating an existing ruleset. Administrators can also use the [GitHub API](https://docs.github.com/en/rest/repos/rules#create-a-repository-ruleset) from the repository root.

```bash
gh api repos/Shadow-Reaper47/DayCompass/rulesets
gh api --method POST repos/Shadow-Reaper47/DayCompass/rulesets --input .github/rulesets/main.json
gh api repos/Shadow-Reaper47/DayCompass/rules/branches/main
gh api repos/Shadow-Reaper47/DayCompass/branches/main --jq .protected
```

Verify that all three required checks appear by name on the next pull request. If the workflow job names ever change, update the rules in the same maintenance window. Until server enforcement is available, use the PR workflow voluntarily and inspect the checks on the exact commit to be merged.
