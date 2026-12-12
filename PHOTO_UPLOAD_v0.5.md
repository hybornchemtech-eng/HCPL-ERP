# Hyborn ERP v0.5 — Photo Upload

## User workflow
- Each department can attach photos while creating its own record.
- Mobile browser opens the device camera/gallery through the file picker (`capture=environment`).
- Up to 10 JPG, PNG or WEBP photos per upload; 10 MB maximum per photo.
- Photos are linked to the saved module record and its batch ID.
- Upload endpoint checks department access, file size, MIME type and basic file signature.
- Photos are stored in a separate persistent Docker volume, not inside the public web directory.
- Authenticated users can list and retrieve photos for modules they are authorized to access.

## API
`POST /documents/photos` multipart form fields:
- `module`: store / production / lab_qc / epr
- `record_id`: optional record ID
- `batch_id`: optional batch reference
- `files`: one or more image files

`GET /documents?module=store&record_id=123` lists attached photo metadata.
`GET /documents/{document_id}/photo` streams a photo after authentication and department authorization.

## Deployment notes
- Configure encrypted private object storage (S3-compatible or cloud provider bucket) for production.
- Set upload retention, backup and access policies.
- Add malware scanning, image metadata/EXIF handling, thumbnails and signed URLs if required.
- Current starter stores original images on a private mounted volume. It does not provide OCR, document classification or cloud object storage integration yet.
