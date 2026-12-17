# OpsDNA AI · A minute with the review desk

## Live demo

Start the desk before judging. Use a fresh copy for a clean local run. Avoid deleting a previous bank to reset a demo. Check the network before switching to Hindsight. Keep the session URL, API console and Terminal off the shared screen.

| Time | Action | What to say |
| --- | --- | --- |
| 0–10 s | Show the removed guard and the two payment counts. | “A customer retries one order. Our simulated checkout used to charge once. This cleanup charges twice.” |
| 10–20 s | Show issue 41 and fix 52. Save the verified fix if necessary. | “These two lines returned the old receipt. The code tells us what changed. The earlier incident tells us why it mattered.” |
| 20–30 s | Open Memory activity in cloud mode. | “Hindsight retains the fix, recalls the matching record and explains the original incident. We check the issue reference before showing the explanation.” |
| 30–42 s | Choose Narrowed check and False alarm. Replay. | “This version rejects unverified orders first. I can dismiss this warning. The next review remembers my decision for this pattern.” |
| 42–50 s | Choose Uncovered path and Removed check. | “When that protection disappears, the warning comes back. One dismissal cannot hide a complete removal.” |
| 50–60 s | Show the handover and recent decisions. | “The engineer on the next shift gets the original evidence and a test. Submit the same order twice and count calls to the gateway.” |

A slow network can stretch the live run. Use the recorded video or offline rehearsal if necessary. Label the mode before starting. In local mode, describe the recorded Hindsight run and show Hindsight-run.txt.

## Voice-over for the captioned video

Imagine a customer tapping Pay twice after a timeout. Our checkout simulator submits the same order twice. With the receipt check, the gateway gets one call. Remove two lines and it gets two.

In this example, issue forty-one records the duplicate charge. Fix fifty-two introduced the receipt check. OpsDNA connects that fix to the proposed change and prepares a review with a test the developer can run.

Now the check only covers verified orders. Another condition already rejects unverified orders, so the reviewer marks this warning as a false alarm.

In our live Hindsight test, the next review recalled the fix and the vote. That warning stayed quiet. A complete removal still triggered a review.

The next engineer gets the original evidence and a clear test. Retry the same order. Expect one charge.

## Questions from judges

**What changes over time?** The latest matching vote can suppress a narrowly defined, already covered change. We can demonstrate this across a restart. Hindsight retrieves the relevant memory. The application applies the rule. We do not train new model weights.

**Why use memory when Git already has history?** Git records who changed a line. OpsDNA stores the verified reason and a later reviewer's decision for the exact pattern. That second piece of information arrives after the fix.

**What if the old issue is missing?** The reviewer stays quiet. The simulator can still reveal a bug. This is the cost of insisting on historical evidence.

**What would a pilot measure?** Use public PRs independently labeled by two reviewers. Track supported and unsupported cases, missed regressions, false warnings per 100 PRs, precision of issued warnings and time to review. Split related changes by repository and time to avoid leaking outcomes.

**What does Band add?** A teammate or agent can challenge the proposed test. The importer checks both revisions and permitted answer values. The engineer decides whether to give feedback. Only describe a completed Band session after one has actually taken place.
