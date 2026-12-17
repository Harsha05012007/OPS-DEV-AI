# OpsDNA validation · 17 December 2026

## What ran

| Check | Result | Scope |
| --- | --- | --- |
| Python suite | 62 passed | Local Git history, syntax, feedback, session controls, provider contracts and simulated GitHub responses |
| Dashboard | 63 in-memory HTTP requests passed | Shipped JavaScript and Python handler with a simulated DOM, private temporary database and service fixtures |
| Offline HTML | Interaction checks passed | Simulated DOM, reload, dismissal, undo, moved guard, missing evidence and reset |
| Checkout | Two submissions gave one call with the guard and two after removal | Fake gateway and synthetic orders only |
| Hindsight Cloud | Retain, Recall, Reflect and feedback replay passed | Previously recorded live synthetic run with OpenAI off. The bank identifier was removed from Hindsight-run.txt |
| Public source example | A case-insensitive filename edit preserved the guard. A separate planted removal was detected | [Flask PR 6013 commit](https://github.com/pallets/flask/commit/dcbede0cb00df32e7f1895e19e37d5f40a75d1f6). Analyzer only. See Flask-check.txt |
| Video | 1280 × 720, H.264, 57.5 seconds | Captioned reconstruction of the simulator and recorded log. Silent. No live screen capture |

## Why Hindsight changes a decision

The recorded live test began with an empty repository bank. A narrowed guard produced **No memory**. Capturing its earlier fix led to **Review**. A false-alarm vote for that exact covered condition was retained. Recall then matched the fix and the vote, producing **Quiet**. The complete removal still produced **Review**. The original dashboard also reported a successful cloud check with OpenAI off.

This run predates the final history panel, payment counters and visible reflection text. Offline tests cover those additions. The live result applies to the recorded memory loop.

## Remaining external checks

- The execution environment denied local TCP access and could not resolve the GitHub and provider API hosts. The final dashboard was exercised through its HTTP handler. A live browser run of the final build, the GitHub REST flow and hosted Actions remain unverified.
- No OpenAI API key was configured. The two-pass draft and verification path used simulated service responses. The working Hindsight-only mode can display a filtered reflection.
- No personal Band Desktop session was available. The importer accepted a matching test response and rejected a mismatched revision. A real Band review still requires sign-in and a room interaction.
- GitHub posting is disabled. There was no deployment, publication, external submission or live presentation to judges.

The numerical results describe controlled examples and software tests. We have no field estimate of false-positive rate, recall or time saved. Missing evidence can hide real bugs, including the planted missing-evidence case.
