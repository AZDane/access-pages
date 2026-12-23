# Wall Tablet operational fixes — retained image review

Version 0.1.200 changes only `wall_tablet.py` and `schedule_routes.py` in the
runtime inventory compared with reviewed 0.1.199. An already-inactive projection
skips an unchanged durable write; active renewals and the first clear retain
existing persistence and the 15-second freshness lease. Guest email captures an
authorized current invitation under page/access locks, then releases both locks
before SMTP. Concurrent expiry or revocation still invalidates the URL; delivery
cannot restore or extend authorization.

The actual amd64 and arm64 artifacts retained by Security run
[51382815648](https://github.com/AZDane/access-pages/actions/runs/51382815648)
were compared with the reviewed 0.1.199 inventories. Both changed source hashes
match this checkout. Application import/call observations, all non-application
runtime observations and the complete native inventory are unchanged. The
existing SQLite, glibc and Expat structural guards and complete exact-image
verifier pass for both architectures. Only the two runtime inventory hashes are
updated; no decision, guard, collector identity or review deadline changes.
The existing review deadline remains 2027-02-26T00:00:00Z.

| Architecture | Reviewed runtime.json | Unchanged native.json |
| --- | --- | --- |
| amd64 | `5f33263303fa4986e31f98990cf521c2253b0dadc31b8ceac29c6ffbe420314d` | `346aaebb5a8c939c829e573ebd16390643f35079d843d091748ee273969181ff` |
| arm64 | `af96c39c7ef242e6652395823c5d8f44518a69ee61034ad60c66748d972525fe` | `846c474ee116c1b280832d75c4e69c5f1ff02ea95575378632db4ccad7a56e39` |
