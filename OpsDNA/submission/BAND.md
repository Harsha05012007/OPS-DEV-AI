# Band AI Desktop · Reviewer handover

The hackathon calls for personal use of Band AI Desktop. The included workflow uses a private room and a checked JSON reply. It does not log into Band, post a message, or manufacture a review.

1. Use [Band’s official setup guide](https://docs.band.ai/band-desktop/install). On macOS, choose the package for your chip, open the disk image and drag Band into Applications. Sign in and enable a reviewer available on your account. The optional `zsh Band-Review.command` launcher opens the app if installed or opens the guide.
2. In the running OpsDNA desk, select **Removed check** and save the verified fix. Open **View handover** and inspect the brief. The bundled Band-review.txt shows the same synthetic case. Never share the dashboard session URL or credentials.
3. Create a private Band room. Mention the reviewer and paste the synthetic brief. Ask it to consider whether a retry could cause a second gateway call. The brief requests a JSON object.
4. Paste the returned object into **Band Desktop review** in the same OpsDNA handover. Click **Check and save reply**. If the IDs differ, verify the selected PR and request a fresh response. Avoid manually changing an ID to force acceptance.
5. Open **Recent decisions**. The imported suggestion appears separately. The operator can rate the original warning with **Useful** or **False alarm**. Export history to keep a local record.

The response has exactly four fields. The two full commit IDs bind the reply to a review. This does not authenticate its author.

| Field | Accepted value |
| --- | --- |
| commit | 40-character introducing commit from the brief |
| head | 40-character reviewed revision |
| verdict | review, covered or uncertain |
| test | retry, precondition or original_issue |

For evidence of actual use, record the private room interaction with permission, hide identifiers and credentials, and show the resulting decision in OpsDNA. The supplied offline tests cover validation only.
