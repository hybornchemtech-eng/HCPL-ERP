# Hyborn ERP v0.4 — Production Integration & Metal Balance

## Production runs
`POST /production/runs` — Production/Management creates a shift run and its lines.
Allowed line types: `feed`, `chemical`, `product`, `residue`.
Feed and chemical lines create pending inventory issue movements. They do not affect stock until Management approves each movement through `POST /inventory/movements/{id}/approve`.

Example:
```json
{
  "production_batch_id": "PB-2026-001",
  "production_date": "2026-12-13",
  "shift": "Night",
  "lines": [
    {"line_type":"feed","material":"NMC Black Mass","quantity_kg":1200,"batch_id":"RM-2026-008"},
    {"line_type":"chemical","material":"Sulphuric Acid","quantity_kg":250},
    {"line_type":"product","material":"MHP","quantity_kg":310,"batch_id":"MHP-2026-001"},
    {"line_type":"residue","material":"Leach Residue","quantity_kg":480,"batch_id":"RES-2026-001"}
  ]
}
```

This creates operational run lines and pending inventory issues. The sample is a technical payload only; quantities are not Hyborn production facts.

## Metal balance
`POST /metal-balance/calculate` — Lab & QC or Management only.

Rules:
- Mass values are kg.
- Elemental assays are wt%.
- For `dry_basis`, moisture is required and dry mass = wet mass × (1 − moisture%/100).
- For `as_received`, the supplied assay is applied to wet mass.
- Every assay must be explicitly marked `approved_lab_result: true`.
- Input streams are compared with product, residue, WIP and wastewater streams.
- Closure = accounted output metal / input metal × 100.
- Difference is not automatically called process loss.
- Any missing or unapproved assay makes the overall report `incomplete`; missing stream assays are listed, and users must not treat the closure as final.

Example:
```json
{
  "report_name": "PB-2026-001 Ni-Co balance",
  "metals": ["Ni","Co","Li"],
  "streams": [
    {"stream_name":"Black mass feed","stream_type":"input","wet_mass_kg":1000,"moisture_pct":5,"assay_basis":"dry_basis","assay_wt_pct":{"Ni":15,"Co":5,"Li":3},"approved_lab_result":true},
    {"stream_name":"MHP","stream_type":"product","wet_mass_kg":300,"moisture_pct":20,"assay_basis":"dry_basis","assay_wt_pct":{"Ni":30,"Co":20,"Li":0.01},"approved_lab_result":true},
    {"stream_name":"Leach residue","stream_type":"residue","wet_mass_kg":400,"moisture_pct":25,"assay_basis":"dry_basis","assay_wt_pct":{"Ni":2,"Co":0.5,"Li":0.2},"approved_lab_result":true}
  ]
}
```

This example deliberately omits other streams and therefore should not be considered a complete plant balance. Include every relevant output, residue, WIP/solution and wastewater stream, with approved results, before using the closure.

## Known limitations / required production hardening
- This version records production feed/chemical issues as pending movements, but the API does not yet automatically approve them or enforce batch-specific inventory allocation.
- Inventory issue posting still needs transactional row locking/idempotency to prevent simultaneous over-issue under load.
- Metal balance currently accepts assay values supplied in the request and a user confirmation flag; production release must replace this with foreign-key references to immutable approved Lab & QC result records.
- No automated EPR statutory calculations, accounting ledger, GST/e-invoice integration or OCR verification is claimed complete.
- Run Alembic migrations before upgrading an existing production database; `create_all` only creates missing tables and does not migrate existing schemas.
