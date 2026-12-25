These adapters let two unmodified, checksum-pinned upstream glibc regression
programs run against the packaged libc without rebuilding that libc or adding
development tools to the application image.

Assertions fail immediately, allocation and filesystem wrappers check their
results, and the driver returns `do_test()`'s status. Temporary-file cleanup is
provided by the disposable container. The regex test retains upstream's full
allocation-failure injection. The catopen test retains every rejection,
positive control, C-locale fallback and NL_CAT_LOCALE case. Catalogs use the
upstream `test2.msg`; the test-only German locale is generated on the runner.
No test condition is skipped. Neither test contacts a network or uses app data.

These are installed-binary regression checks, not a reproducible rebuild of
Chainguard's package recipe. Signed image/SPDX provenance and exact native
fingerprints remain separate requirements.
