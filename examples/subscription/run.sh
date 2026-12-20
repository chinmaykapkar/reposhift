#!/bin/sh
set -eu
cd /tmp
reposhift init
test -f .agents/skills/reposhift/SKILL.md
check_plans() {
  python -m pytest -p reposhift.pytest_plugin -p no:cacheprovider -q /opt/test_plans.py "$@"
}
export PLAN_BACKEND=legacy
check_plans --reposhift-out .reposhift/a.json
check_plans --reposhift-out .reposhift/b.json
reposhift freeze .reposhift/a.json .reposhift/b.json --out .reposhift/approved.json
export PLAN_BACKEND=compatible
check_plans --reposhift-check .reposhift/approved.json
export PLAN_BACKEND=regression
check_plans
status=0
check_plans --reposhift-check .reposhift/approved.json > /tmp/result.txt || status=$?
test "$status" -eq 1
grep -F 'team /body/limits/seats value' /tmp/result.txt
echo "Subscription demo passed: ordinary checks passed, RepoShift flagged the lost seats."
