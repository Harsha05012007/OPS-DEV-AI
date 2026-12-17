# GitHub delivery

Use the clean OpsDNA folder from the release archive as the repository root. It contains the workflow in .github/workflows/opsdna.yml and a credential-free .env.example. Configure live secrets only on a trusted local machine. Keep .env, .data, launch URLs and personal logs out of Git.

On a new local copy, the following commands prepare a local commit. Review the staged files before committing. Publishing is a separate account action.

~~~sh
git init -b main
git add .
git diff --cached --stat
git check-ignore .env .data/memory.sqlite
git commit -m "Build OpsDNA regression review with Hindsight feedback and shift handover"
~~~

**Suggested repository description**

A Python review desk that traces removed checks to earlier fixes, recalls reviewer feedback with Hindsight and prepares a handover for the next engineer.

**Suggested topics**

hindsight, code-review, python, regression-testing, developer-tools, github-actions

**Suggested first pilot**

Run the URL reader on a small public Python PR. Record the repository, PR number, base and head IDs, expected outcome and actual evidence. Label unsupported changes separately. Avoid treating a missing comment as proof of safety.
