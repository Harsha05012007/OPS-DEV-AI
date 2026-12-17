# OpsDNA AI · Why was this check here?

[Start here](START-HERE.md) · [Interactive replay](OpsDNA-Rehearsal.html) · [Demo video](submission/OpsDNA-Demo.mp4) · [Results](submission/VALIDATION.md) · [Pitch](submission/OpsDNA-Pitch.html)

OpsDNA traces payment regression risks to an earlier issue and fix. A reviewer can save the reason for a guard, rate a warning, and hand the evidence to the next engineer. The dashboard previews one finding at a time. It has no GitHub write client.

## Run on a Mac

- For a quick walkthrough, open OpsDNA-Rehearsal.html. It uses saved outputs from the Python engine, synthetic examples and browser-local state. It never contacts a service. Browser file storage may be temporary.
- For the application, install Python 3.9 or newer and Git. Run `zsh Start-OpsDNA.command` from this folder or `python3 app.py --open`. No pip or npm installs are required. Keep Terminal open. Use the session URL it prints privately. Stop with Ctrl+C.
- Use the local desktop with synthetic or reviewed public data only. The project has no enterprise login. Its local session token is intended for a single user on a trusted computer. Do not expose the server, URL or Terminal output to others.

## Check the running dashboard

Use the signed-in tab opened by the launcher. The bare localhost address in a fresh tab has no session. If you restart the application, open the new private link printed by Terminal. Do not share the link.

Click **Run dashboard checks** below the review. It checks the session, moved guard, missing evidence, removed guard, and the handover. A missing fix yields an incomplete check. Verify the synthetic issue and fix, save them, then rerun. In cloud mode the check also requires a recalled fix and cited reflection. When OpenAI is configured, the draft must pass verification. The check uses normal review requests that can consume credits and record a preview. It never submits feedback or deletes memory. The offline HTML rehearsal has no server and omits this control.

## A one-minute demo

1. Choose **Removed check**. A change is visible but the old reason is missing. Inspect synthetic issue 41 and fix 52. Click **Verify & save fix** after reviewing the connection.
2. Show the comment preview. A retry can produce a second charge. Open **Memory activity** to inspect what was recalled. Compare this with the local payment simulator.
3. Choose **Narrowed check**. The new check applies to verified orders. The preceding early return already rejects unverified orders. Select **False alarm** and replay. The same pattern now stays quiet.
4. Switch to **Uncovered path**. This time the early return is absent. A dismissal cannot hide the risk. **Removed check** also stays visible. **Moved check** and **Missing evidence** stay quiet.
5. Select **View handover**. Check the contents and manually paste the synthetic brief into [Band AI Desktop](https://www.band.ai/) for a second opinion. Ask the reviewer what could disprove the finding. Record the real reply and the team's decision. Use **Check and save reply** to import the JSON suggestion. The import checks both revisions. It never changes the user vote. See [Band review](submission/BAND.md).

## Connect OpenAI and Hindsight Cloud

The local rehearsal works without credentials. The live desk uses a dedicated Hindsight bank per installation and repository. OpenAI is optional. When enabled it makes two Responses API requests per eligible explanation. Cloud calls may consume paid credits. No automatic retries or alternate provider are configured.

Run `zsh Configure-Cloud.command` for hidden input, or copy .env.example to .env if no .env file exists. Keep this file private. Set HINDSIGHT_API_KEY. Press Return to skip the optional OPENAI_API_KEY. Leave it unset in both the file and shell for a Hindsight-only review desk. A nonempty file setting takes priority over the environment. OPENAI_MODEL defaults to gpt-6.3-astra. Choose an available model that supports strict structured output if needed. An OpenAI API key has separate billing from ChatGPT. Never paste a key in a PR, screenshot, Git commit or chat. Rotate previously exposed keys.

- `python3 app.py --verify-hindsight` exercises Retain, Recall, Reflect and feedback in a new synthetic bank. This command never calls OpenAI, even if an OpenAI key exists. The preview uses the verified evidence directly. A filtered reflection can appear alongside it. Inspect the bank in the Hindsight console when done.
- `python3 app.py --verify-openai` tests only OpenAI using the synthetic guard removal. It requires only OPENAI_API_KEY.
- `python3 app.py --verify-live` tests the entire memory and review loop on a new synthetic bank. The bank remains for inspection. Remove it through the Hindsight console when finished. Each invocation creates a separate bank.
- In the desktop app select **Connect cloud**, confirm use of provider resources, then verify and save the fix. A label showing cloud mode alone does not establish a successful request. Check the linked memory IDs, provider activity and the generated review. A failed or uncited reflection or a rejected explanation leaves the deterministic preview visible with a warning.
- Deletion in the desk is scoped to the current mode and repository. Cloud deletion requests permanent removal of the dedicated bank and clears its local records after confirmation. This cannot guarantee erasure of provider logs, other installations, downloaded briefs or backups.

[OpenAI quickstart](https://developers.openai.com/api/docs/quickstart) / [Structured output](https://developers.openai.com/api/docs/guides/structured-outputs) / [Hindsight Cloud](https://docs.hindsight.ai/cloud/curl-examples/)

## How evidence and memory work

The demo creates a real temporary Git history with artificial issue and PR metadata. Python's AST identifies direct conditional returns and raises. Git blame and a parent diff check locate the introducing commit. The demo payment gateway is an in-memory counter. No money or payment API is involved.

In cloud mode, Retain stores a bounded lesson, warning or vote. Recall must return the exact fix ID or its unique matching tag before a preview appears. Only the latest matching vote can influence a result, and only if recalled. SQLite indexes the records. Failed cloud recall leaves the finding unverified. Reflect summarizes the saved fix. With only Hindsight configured, the app checks the issue citation and displays filtered plain text beside the deterministic preview. The citation check cannot validate every claim. The following model steps apply only with OpenAI enabled. A source-number check filters the reflection. OpenAI drafts a cautious explanation, then a separate request checks that draft against the structured facts. The app supplies the links itself. Model agreement does not prove correctness.

Only a narrowed guard with a matching immediately preceding negative precondition and a matching dismissal can be suppressed. This limited syntactic rule cannot establish full semantic equivalence. A moved or rewritten guard may also lead to abstention, so a quiet result does not imply safe code. Unsupported changes and false negatives remain possible.

## Read a public GitHub PR

Paste a public pull request URL in the running dashboard and select **Inspect PR**. This operation makes read-only requests to GitHub even in local mode. The first import is a snapshot. Inspect again to refresh. The evidence bar links to the issue, fixing PR and introducing commit when available.

~~~sh
python3 app.py --pr-url https://github.com/pallets/flask/pull/6013 --open
python3 public_review.py https://github.com/pallets/flask/pull/6013
~~~

The second command produces a JSON report for a terminal. The read-only GitHub Actions job also runs this reader on public pull requests, loading the scanner from the base revision. It reports candidate evidence in the job log. The separate test job runs repository tests. Neither job receives cloud credentials. Enable only on an appropriate hosted runner.

The URL reader supports up to 100 changed files, including one to six modified Python files under 200 KB each. It compares against the merge base, inspects up to five candidates per file, follows up to ten file commits and stops after 44 requests. GitHub can apply lower remaining rate limits. A matching commit must introduce the guard, contain an unambiguous closing reference and correspond to one merged PR and a closed issue event. The UI displays one strongest candidate. Only part of the selected diff is shown. Inspect the full PR before acting.

### Optional local Git workflow

This alternate reader uses Git blame for a single file.

Use a trusted, full, current local clone of a public demo repository. Fetch the PR revision into that clone first. Substitute the owner, name, PR number and path below.

~~~sh
git -C /path/to/clone fetch origin
git -C /path/to/clone fetch origin refs/pull/81/head
python3 app.py --github OWNER/REPO 81 /path/to/clone --open
~~~

GitHub access is read-only via public REST endpoints. The local clone reader supports one modified Python file, at most 200 KB. The historical fix must be a single-parent commit tied to a merged PR, with a standalone closing reference such as "Fixes #41" in the commit message and a matching closed issue event. Pagination, renames, complex control flow, deleted functions and common merge histories are outside this pilot. Only the first eight guard candidates and first three related PRs are inspected. The tool favors silence and displays one strongest match. Re-run to refresh a snapshot. There is no webhook or automatic posting.

The public path avoids sending the raw diff, code, repository name or issue text to AI. It uses a generic issue review prompt. Read the linked issue to establish business impact. Raw source can still appear in the local diff and the handover includes local paths or links. Inspect before sharing. Run only on trusted, disposable, public examples.

## What the dashboard records

**Payment replay** executes only built-in Python fixtures with a fake gateway. Imported code never enters the simulator. The counters measure gateway calls for two attempts at one order. Reviews still require historical evidence.

**Learning history** shows saved fixes, distinct previews, rated patterns and decisions kept quiet by feedback. The local timeline retains the last 200 events per repository and mode. **Recent decisions** and the JSON export include the newest 20. Running diagnostics also records review events. A count of suppressed reviews can include repeat visits. It tells you nothing about accuracy on its own.

**Shift handover** packages the proposed test, issue, fixing PR, commit and revision. Band replies are recorded locally as unverified suggestions. The operator controls feedback.

### Boundaries

This single-user prototype has no team accounts, webhook, GitHub comment writer, enterprise permissions or cross-device synchronization. It uses a loopback session and scopes memories by installation and repository name. Use trusted public examples. Recognizable credentials and sensitive lines are filtered from the displayed GitHub diff on a best-effort basis. Avoid including secrets in file names, screenshots, exports or handovers. Keep the local database and environment file private. The synthetic namespace demo/checkout is reserved. Repository renames and name reuse need manual attention.

### Code map

| File | Responsibility |
| --- | --- |
| app.py | Session-protected local HTTP routes and live verification commands |
| review.py | Python syntax, Git evidence and deterministic synthetic history |
| public_review.py | Bounded public GitHub snapshot and evidence checks |
| engine.py and history.py | Decisions, feedback, repository memory index and timeline |
| integrations.py | Hindsight, optional OpenAI verification and local clone reader |
| gateway.py and simulate.py | Built-in payment examples and expected behavior |
| web/ and build_demo.py | Live dashboard and standalone offline replay |
| tests/ | Python tests and two JavaScript interaction suites |

## Reproduce tests

~~~sh
python3 -m unittest discover -s tests -v
python3 simulate.py
python3 build_demo.py
node tests/rehearsal.test.js
node tests/dashboard.test.js
~~~

Node is required only for the last two tests. The dashboard test sends the shipped JavaScript requests through the Python HTTP handler in memory. It runs with a simulated DOM, stubbed services, and a disposable database. It cannot check visual layout, browser policies, or a running TCP server. The test suite uses fake provider and GitHub responses. The simulator executes only built-in synthetic fixtures. It never runs code from a PR. See TEST-RESULTS.txt for the captured offline run.

## Hackathon delivery

The [submission folder](submission/) includes the pitch, captioned replay, live script, article and social drafts, checked evidence and a Band workflow. Each participant still needs to complete their own required platform activity. Review the [official problem statement](https://docs.google.com/document/d/1A4ezag02em823ZzYF34DiUVHUNLWI5ztm70QvWidWoQ/edit) and any separate organizer instructions. No repository, social content or private room messages have been published by this project.
