# KSP Copilot — Synthetic Data Generator

Generates **realistic, anonymized** FIR data conforming to `../Police_FIR_ER_Diagram.pdf`, to seed the
Catalyst Data Store. KSP provides **no real data** — data quality here drives demo quality.

## Targets
- **1–2 lakh** `CaseMaster` records (100k–200k).
- Real **Karnataka districts / units** and a plausible station hierarchy.
- Realistic **crime-type distributions**, dates, and **lat/long clustered into hotspots**.
- **Deliberate co-offender networks** (shared accused across cases via `ArrestSurrender` +
  `inv_arrestsurrenderaccused`) so network-expansion + graph features light up.
- Consistent master tables (Act/Section, CrimeHead/SubHead, Court, Rank, Employee, lookups).

## Suggested approach
Python (Faker + numpy) → emit CSV/SQL → bulk-load into Data Store (or a seed Job Function).
Keep a fixed random seed for reproducible demos.
