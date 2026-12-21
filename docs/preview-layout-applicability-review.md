# Preview layout source review

The layout candidate changes only `/app/admin.py` among installed Python
sources, compared with the previously reviewed Items 1–3 runtime inventory.
The new owner-only route validates an exact resource permutation and layout
settings under the existing page action lock, preserves all current resource
permissions and grants, and uses the existing policy publisher and rollback.
It adds no imports, network client, XML parser, cookie handling, TLS helper,
subprocess, or native-library use. New source call names are `all`, `isinstance`, `runtime.PageConfigError`,
and the chained path `removesuffix` call.

Expected runtime inventories below reuse the reviewed architecture-specific
runtime evidence and update only the source hash and AST call inventory for
`admin.py`. These are source-derived expectations, not newly collected image
evidence. CI must reproduce them from each actual final image before the
preview is published. Native inventories, vendor fixes, advisory decisions,
collector hashes, and review deadline remain unchanged.

- arm64: `e9df5e9c2bae784f1c58aea669646406bbb5a72f0e3225828ad9394aa2e89701`
- amd64: `bfd2f7f0014d24f6a704642484f854df5cbbed80cfcded8110e5c3a426efc958`
