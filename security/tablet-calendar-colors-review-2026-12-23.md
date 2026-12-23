# Guest calendar presentation review — Preview 0.1.198

The authenticated owner availability response now includes the existing schedule
and guest identifiers alongside its existing labels and time windows. These
identifiers confer no authorization. Guest/tablet responses, invitation lifetime,
overlap validation, enrollment and session authorization are unchanged.

The UI uses these identities for guest colors and highlighting. Names are rendered
with textContent; CSS colors come exclusively from a local palette or numeric hue.
No new imports, dependencies, SQL statements, native consumers or listeners were
introduced. The 194 constant/bound SQL calls pass the existing SQLite verifier.

Runtime evidence is derived from the 0.1.197 inventories validated by publication
run 51276000863, replacing only wall_tablet.py source evidence. Identical AST call
expressions retain the image collector formatting. Native evidence, advisory
records, deadlines and checks remain unchanged. CI must verify actual final-image
evidence against the updated fingerprints before publication.

| Architecture | Expected runtime.json | Unchanged native.json |
| --- | --- | --- |
| amd64 | `94588b193263557dd5dea5fcc9c10dad62ea34d201ea299ceae900693a41b759` | `346aaebb5a8c939c829e573ebd16390643f35079d843d091748ee273969181ff` |
| arm64 | `e66572a243c49432f373db410fa1ceee399d812f633b10d991ab8b98ba71a5dd` | `846c474ee116c1b280832d75c4e69c5f1ff02ea95575378632db4ccad7a56e39` |
