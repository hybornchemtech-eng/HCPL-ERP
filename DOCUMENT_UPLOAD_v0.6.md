# Hyborn ERP v0.6 — Photo and PDF Upload

## User workflow
- Store, Production, Lab & QC and EPR users can attach files to records they are authorized to create.
- Uploads are linked to the saved ERP record and its batch ID when supplied.
- Supported images: JPG/JPEG, PNG and WEBP, maximum 10 MB each.
- Supported documents: PDF, maximum 20 MB each.
- Maximum 10 combined files per upload.
- Mobile users can select from camera/gallery or device files using the browser picker; desktop users can select local files.
- Files remain in the private Docker upload volume and are not exposed as public static files.
- Document listing and download require authentication and module authorization.

## API
`POST /documents/upload` (multipart form fields):
- `module`: store / production / lab_qc / epr
- `record_id`: optional record ID
- `batch_id`: optional batch reference
- `files`: one or more images or PDF files

Legacy `POST /documents/photos` remains available for compatibility.

`GET /documents?module=store&record_id=123` lists file metadata.
`GET /documents/{document_id}/file` downloads an attached file after authentication and department authorization. The legacy `/photo` route remains available.

## Important production safeguards
- Current validation checks declared MIME type, file size and basic file signature. This is not a malware scan or a guarantee that a PDF is safe.
- Before live deployment, add antivirus/malware scanning, PDF content sanitization where appropriate, encrypted cloud object storage, backup/restore testing, upload quotas and retention policy.
- Uploads are not OCR-processed and do not automatically update stock, invoices, assay results or EPR claims. A person must verify the source document and enter/approve structured ERP data separately.
