# Hyborn Chemtech Web ERP — implementation starter

This is a cloud-deployable foundation for the Hyborn ERP. It contains a responsive Next.js frontend, FastAPI backend, PostgreSQL database, JWT login, department access checks, basic record workflows and audit logging.

## Run locally
1. Install Docker Desktop / Docker Engine and Docker Compose.
2. Copy `.env.example` to `.env`.
3. Change every sample password and secret in `.env`.
4. Run `docker compose up --build`.
5. Open `http://localhost:3000`; API docs are at `http://localhost:8000/docs`.
6. Sign in using the ADMIN_USERNAME and ADMIN_PASSWORD from `.env`.

## Initial department values
`management`, `store`, `production`, `lab_qc`, `epr`.
Create department users through the management-only `POST /admin/users` endpoint. This endpoint currently accepts username, password and department as query parameters.

## Important scope and controls
- Store, Production, Lab & QC and EPR have separate module permissions.
- Management can view all four modules.
- The API rejects common assay/COA result fields from non-Lab & QC modules.
- Supplier-declared COA and Hyborn actual test results must be implemented as distinct structured Lab & QC records before production use.
- Records are generic JSON payloads in this starter. Do not use it as a validated inventory ledger or statutory EPR filing system yet.
- OCR, approvals, batch split/merge genealogy, metal balance, stock valuation, GST/e-invoice integrations, dispatch workflows, and report exports are defined as next implementation milestones, not represented as completed features.

## Production deployment checklist
- Use a Hyborn-owned cloud account, domain and billing identity.
- Put the app behind HTTPS using a managed reverse proxy/load balancer.
- Set strong unique secrets; never deploy the sample values.
- Restrict database access to the private network; enable encrypted backups and restore tests.
- Configure private object storage for uploaded documents and malware scanning.
- Add Alembic migrations, automated tests, rate limiting, MFA, password reset, session revocation and centralized monitoring.
- Restrict CORS to the production domain.
- Conduct department UAT and EPR/legal review before live transactions.
- Use a managed secrets service; do not store `.env` in source control.

## Architecture
Browser (responsive Next.js) -> FastAPI REST API -> PostgreSQL.
Document/OCR service and private object storage are separate services to be added in the next milestone. OCR values must remain pending human verification until approved.


## Workflow expansion in this build
- Department-specific entry forms for Store, Production, Lab & QC and EPR.
- Store captures receipt, supplier, invoice/challan, source category, weights, GRN and storage.
- Production captures date, shift, circuit, feed, batch IDs, operating parameters, chemicals, outputs, residues and wastewater.
- Lab & QC captures supplier-declared COA separately from Hyborn actual results, sample details, basis, units, methods, instruments and elemental results.
- EPR captures source category, registration/evidence references, eligible quantities, input/output batch links, residues and dispatch.
- Lab & QC can approve/reject QC records; Management can review records.
- API validates module-specific fields and blocks assay/COA fields from Store, Production and EPR.
- These forms save draft records. Full stock ledger posting, OCR verification, batch genealogy, reconciliation calculations and statutory EPR validations remain subsequent implementation work.


## v0.3 transaction engine additions
- Inventory movement ledger with pending approval and management posting.
- Stock balance calculated from posted receipts/issues/adjustments only.
- Issue movements rejected when available material/warehouse stock is insufficient.
- Batch genealogy links for split, merge and reprocess relationships.
- See `API_WORKFLOWS_v0.3.md` for API examples and known limitations.


## v0.4 additions
- Shift production run endpoint records feed, chemicals, product and residue lines.
- Feed and chemical consumption generate pending inventory issue movements; stock is unchanged until Management approval.
- Metal balance calculation for Ni, Co, Li, Cu, Mn and selected impurity elements using mass and approved assay inputs.
- Dry-basis assays require moisture; missing/unapproved assay data marks the report incomplete.
- See `PRODUCTION_METAL_BALANCE_v0.4.md` for request formats and limitations.


## v0.5 photo upload
- Department forms support multiple photo attachments from phone camera/gallery.
- JPG/PNG/WEBP only, maximum 10 files per submission and 10 MB each.
- Photos are linked to module record and batch reference and stored in a private persistent Docker volume.
- Authenticated, department-authorized photo listing and retrieval endpoints.
- See `PHOTO_UPLOAD_v0.5.md`.
