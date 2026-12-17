# The two lines that stopped a second charge

A developer opens a pull request to simplify checkout. Two lines disappear. If the order already has a receipt, those lines return it before the payment gateway can run again.

The change looks small. The consequence is easy to measure. We submitted one order twice to a simulated gateway. With the check in place, we counted one call. After the cleanup, we counted two.

That is the starting point for OpsDNA AI, our hackathon project about preserving the reasoning behind a bug fix.

## How a code review gets its memory

In our example, issue 41 describes the duplicate charge and fix 52 introduced the receipt check. OpsDNA parses the Python code, identifies the changed early exit and checks its Git history. The engineer can inspect the evidence and save the connection.

Hindsight gives that connection a life beyond the current review. Retain saves a short lesson and a regression test. Recall retrieves the specific fix and any matching feedback. Reflect summarizes the incident for the reviewer. The application checks the issue reference and supplies the evidence links.

We deliberately kept the decision rules small. A generated explanation can help an engineer read the finding. It cannot create the missing link between an issue and a commit.

## A useful warning can become noise

Consider a different change. The receipt check now applies only to verified orders. That sounds risky until you read the previous line. The function already returns before an unverified order can reach the gateway.

A reviewer marks the warning as a false alarm. In our live Hindsight run with synthetic checkout data, the next review recalled two matching records, the original fix and the vote. The covered change stayed quiet. Removing the entire guard still produced a review.

That distinction matters. A dismissal for one situation should travel only as far as the supporting evidence does.

## What the next shift gets

A handover contains the issue, the fix, both revisions and a test the next engineer can run. The reviewer can ask for a second opinion in Band AI Desktop and import a structured reply. The developer retains control of the feedback.

There is a hard case we show deliberately. When the historical link is missing, the simulator still counts two calls, yet OpsDNA stays quiet. That is a missed warning. It illustrates why we need a pilot on independently reviewed pull requests before making accuracy claims.

For now, the most useful thing we can hand another engineer is a concrete question. If the same order reaches checkout twice, how many times should we call the gateway?
