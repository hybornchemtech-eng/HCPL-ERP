# Hyborn ERP v0.3 — Transaction Engine API Notes

Base URL: `http://localhost:8000`. Authenticate at `/auth/token`, then send `Authorization: Bearer <token>`.

## Inventory ledger
- `POST /inventory/movements` — Store or Management creates a pending movement.
- `POST /inventory/movements/{id}/approve` — Management approves and posts it.
- `GET /inventory/stock` — returns balances calculated from posted movements only.
- `GET /inventory/movements` — Store/Management movement register.

Example receipt:
```json
{
  "material": "NMC Black Mass",
  "batch_id": "HCPL-RM-2026-001",
  "movement_type": "receipt",
  "quantity_kg": 12500,
  "warehouse": "Black Mass Store",
  "reference": "GRN-2026-001"
}
```

Example issue:
```json
{
  "material": "NMC Black Mass",
  "batch_id": "HCPL-RM-2026-001",
  "movement_type": "issue",
  "quantity_kg": 500,
  "warehouse": "Black Mass Store",
  "reference": "Production Batch PB-2026-001"
}
```

Stock does not change until Management approves. An issue is rejected if posted stock is insufficient. This starter checks stock by material and warehouse; production-grade batch-level allocation and concurrency locking are still required.

## Batch genealogy
- `POST /batches/genealogy` — Production/Management links parent and child batches.
- `GET /batches/{batch_id}/genealogy` — returns links where the batch is parent or child.

Example:
```json
{
  "parent_batch_id": "HCPL-RM-2026-001",
  "child_batch_id": "HCPL-PROD-2026-004",
  "relationship": "split",
  "allocated_quantity_kg": 2500,
  "reference": "Shift report SR-2026-004"
}
```

For a merge, create one parent link for each source batch pointing to the merged child batch. These links document genealogy; they do not yet validate quantity conservation or automatically transfer inventory.

## Safety and accounting boundaries
- Only posted movements affect on-hand stock.
- Pending/rejected movements do not affect stock.
- No automatic EPR eligibility is inferred from material name. EPR classification must be verified against source documents and applicable rules.
- Do not treat generic record drafts as approved financial, stock or compliance records.
- Metal balance and recovery reporting are intentionally not fabricated in this version. They require approved assay results on a consistent basis, measured outputs/residues, WIP and wastewater data, and documented calculation boundaries.
