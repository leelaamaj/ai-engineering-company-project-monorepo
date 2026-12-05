# TrackFlow agent instructions

## Start every session

Read [BRIEFING.md](BRIEFING.md), [projectbrief.md](memory-bank/projectbrief.md), [techContext.md](memory-bank/techContext.md), and [progress.md](memory-bank/progress.md) before making changes. Read [company-choice.md](company-choice.md) for the selected project focus. Check the [repository guide](README.md) and read the README of each folder you will touch. If the target folder is new, read the parent folder's README.

Apply the [TrackFlow boundaries rule](.agents/rules/trackflow-boundaries.md) throughout the session. Use the [inventory fixture review skill](.agents/skills/review-inventory-fixtures/SKILL.md) when reviewing changes to synthetic inventory fixtures.

Read the relevant context files under `memory-bank/contexts/`, the [build plan](memory-bank/plans/build-plan.md), and [decisions](memory-bank/decisions.md). Preserve the existing TrackFlow choice and website. Coordinate concurrent work on shared files, use synthetic coursework data, and keep secrets out of Git. Treat the company briefing as requirements until implementation is verified.

## Before every commit

1. Complete the session reads above and identify any rules that apply to the task.
2. Confirm the requested scope and acceptance criteria. Inspect the base branch, working tree, and existing changes before editing.
3. Make the scoped change in the mapped folder. Follow the applicable rules and use the fixture review skill when its trigger applies.
4. Run the checks documented for the affected component. For documentation-only changes, verify links, paths, and claims against the repo. Record any check you could not run and why.
5. Update the memory bank with any changed decisions or constraints, what was verified, the current state, and any next steps.
6. Stage only the intended changes. Review `git diff --cached` and run `git diff --cached --check`. Resolve unexpected changes or failures before committing.

## Changes requiring developer confirmation

Obtain explicit developer confirmation before replacing or editing the official `BRIEFING.md` or changing production infrastructure, deployment configuration, or access policies. This includes production definitions under `infra/`, access and publishing settings in `.devcontainer/` or CI workflows, and repository or environment permission settings. If a task depends on a change outside the agreed scope, raise the specific decision before editing.

For milestone delivery, use `leelaamaj/ai-engineering-company-project-monorepo`. Start each feature branch from the current `main` and submit it for 4Geeks review. After the submission is approved, open a pull request into `main`, summarize the checks, and merge the approved work through GitHub.
