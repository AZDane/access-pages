# Assessment expiry alerts

The weekly Monday 08:23 UTC workflow previews bounded hardened runtime, qURL,
and both Python backport reviews. Fourteen days before a deadline it creates
or updates one assigned issue per deadline; overdue reviews stay visible.
When a review moves beyond the alert window or is retired, the workflow closes
its old managed issue. It leaves other issues alone.
The workflow never extends dates or approves findings. PRs run a read-only
preview; issue writes are confined to the scheduled or explicitly dispatched
main-branch job.

Routine green builds and harmless advisory metadata changes need no owner action.
New findings or material changes fail the build immediately and require review
before promotion. At the 90-day deadline, the owner checks current upstream
fixes and the fresh image-bound evidence from both architectures, then either
adopts an updated vendor image, updates an exact backport, or renews the bounded
assessment with evidence. Expired reviews block promotion even if an alert was
missed.
