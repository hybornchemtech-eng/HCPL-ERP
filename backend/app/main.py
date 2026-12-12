import os
import json
import uuid
from pathlib import Path
from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import FastAPI, Depends, HTTPException, status, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import jwt, JWTError
from passlib.context import CryptContext
from pydantic import BaseModel, Field
from sqlalchemy import create_engine, String, DateTime, Float, Boolean, ForeignKey, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker, Session
from fastapi.responses import FileResponse

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./hyborn.db")
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

class Base(DeclarativeBase): pass

class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    department: Mapped[str] = mapped_column(String(30), default="management")
    active: Mapped[bool] = mapped_column(Boolean, default=True)

class Record(Base):
    __tablename__ = "records"
    id: Mapped[int] = mapped_column(primary_key=True)
    module: Mapped[str] = mapped_column(String(30), index=True)
    batch_id: Mapped[Optional[str]] = mapped_column(String(80), index=True, nullable=True)
    title: Mapped[str] = mapped_column(String(200))
    payload: Mapped[str] = mapped_column(Text, default="{}")
    status: Mapped[str] = mapped_column(String(30), default="draft")
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(80))
    action: Mapped[str] = mapped_column(String(100))
    module: Mapped[str] = mapped_column(String(30))
    record_id: Mapped[Optional[int]] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))


class StockMovement(Base):
    __tablename__ = "stock_movements"
    id: Mapped[int] = mapped_column(primary_key=True)
    material: Mapped[str] = mapped_column(String(160), index=True)
    batch_id: Mapped[Optional[str]] = mapped_column(String(80), index=True, nullable=True)
    movement_type: Mapped[str] = mapped_column(String(20))  # receipt, issue, adjustment
    quantity_kg: Mapped[float] = mapped_column(Float)
    warehouse: Mapped[str] = mapped_column(String(120), default="Main Store")
    reference: Mapped[str] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(20), default="pending")
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    approved_by: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    posted_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

class BatchGenealogy(Base):
    __tablename__ = "batch_genealogy"
    id: Mapped[int] = mapped_column(primary_key=True)
    parent_batch_id: Mapped[str] = mapped_column(String(80), index=True)
    child_batch_id: Mapped[str] = mapped_column(String(80), index=True)
    relationship: Mapped[str] = mapped_column(String(20))  # split, merge, reprocess
    allocated_quantity_kg: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    reference: Mapped[str] = mapped_column(String(160), default="")
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))


class ProductionRun(Base):
    __tablename__ = "production_runs"
    id: Mapped[int] = mapped_column(primary_key=True)
    production_batch_id: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    production_date: Mapped[str] = mapped_column(String(20))
    shift: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(20), default="draft")
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

class ProductionRunLine(Base):
    __tablename__ = "production_run_lines"
    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("production_runs.id"))
    line_type: Mapped[str] = mapped_column(String(20))  # feed, chemical, product, residue
    material: Mapped[str] = mapped_column(String(160))
    quantity_kg: Mapped[float] = mapped_column(Float)
    batch_id: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    reference: Mapped[str] = mapped_column(String(160), default="")

class MetalBalanceReport(Base):
    __tablename__ = "metal_balance_reports"
    id: Mapped[int] = mapped_column(primary_key=True)
    report_name: Mapped[str] = mapped_column(String(160))
    report_json: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="calculated")
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))


class Document(Base):
    __tablename__ = "documents"
    id: Mapped[int] = mapped_column(primary_key=True)
    module: Mapped[str] = mapped_column(String(30), index=True)
    record_id: Mapped[Optional[int]] = mapped_column(nullable=True, index=True)
    batch_id: Mapped[Optional[str]] = mapped_column(String(80), nullable=True, index=True)
    original_name: Mapped[str] = mapped_column(String(255))
    stored_name: Mapped[str] = mapped_column(String(255), unique=True)
    content_type: Mapped[str] = mapped_column(String(100))
    size_bytes: Mapped[int] = mapped_column()
    uploaded_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))

Base.metadata.create_all(bind=engine)
pwd = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2 = OAuth2PasswordBearer(tokenUrl="/auth/token")
SECRET = os.getenv("JWT_SECRET", "development-only-secret-change-before-deployment")
ALGORITHM = "HS256"
DEPARTMENTS = {"store", "production", "lab_qc", "epr", "management"}
MODULES = {"store", "production", "lab_qc", "epr"}
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "/app/private_uploads"))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
MAX_IMAGE_BYTES = 10 * 1024 * 1024
MAX_PDF_BYTES = 20 * 1024 * 1024
ALLOWED_UPLOAD_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "application/pdf": ".pdf"}


app = FastAPI(title="Hyborn Chemtech ERP API", version="0.1.0")
origins = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])

def db_session():
    db = SessionLocal()
    try: yield db
    finally: db.close()

def get_user(token: str = Depends(oauth2), db: Session = Depends(db_session)):
    try:
        data = jwt.decode(token, SECRET, algorithms=[ALGORITHM])
        username = data.get("sub")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user = db.query(User).filter_by(username=username, active=True).first()
    if not user: raise HTTPException(status_code=401, detail="User not active")
    return user

def require_module(module: str, user: User):
    if user.department not in (module, "management"):
        raise HTTPException(status_code=403, detail="Your department cannot access this module")

def log(db, user, action, module, record_id=None):
    db.add(AuditLog(username=user.username, action=action, module=module, record_id=record_id))
    db.commit()

class RecordIn(BaseModel):
    batch_id: Optional[str] = None
    title: str = Field(min_length=1, max_length=200)
    data: dict = {}
    status: str = "draft"

MODULE_FIELDS = {
    "store": {
        "receipt_date", "supplier", "invoice_number", "challan_number",
        "material", "source_category", "gross_weight_kg", "tare_weight_kg",
        "net_weight_kg", "vehicle_number", "warehouse", "grn_number",
        "document_reference", "remarks"
    },
    "production": {
        "production_date", "shift", "line_or_circuit", "feed_material",
        "feed_quantity_kg", "batch_ids", "process_temperature_c", "process_ph",
        "process_duration_hours", "chemical_name", "chemical_quantity_kg",
        "output_product", "output_quantity_kg", "residue_type",
        "residue_quantity_kg", "wastewater_quantity_l", "dispatch_reference",
        "remarks"
    },
    "lab_qc": {
        "sample_id", "sample_date", "sample_type", "batch_id",
        "analysis_basis", "unit", "test_method", "instrument",
        "supplier_declared_coa", "hyborn_actual_result", "moisture_pct",
        "ni_pct", "co_pct", "mn_pct", "li_pct", "cu_pct", "fe_pct",
        "al_pct", "ca_pct", "mg_pct", "zn_pct", "cd_pct",
        "approval_status", "approved_by", "remarks"
    },
    "epr": {
        "source_category", "source_entity", "recycler_registration_ref",
        "source_evidence_ref", "input_batch_id", "input_quantity_kg",
        "eligible_quantity_kg", "linked_output_batch_ids", "product_type",
        "recovered_quantity_kg", "residue_reference", "dispatch_reference",
        "buyer", "dispatch_date", "epr_review_status", "review_notes"
    }
}


class StockMovementIn(BaseModel):
    material: str = Field(min_length=1, max_length=160)
    batch_id: Optional[str] = None
    movement_type: str
    quantity_kg: float = Field(gt=0)
    warehouse: str = "Main Store"
    reference: str = Field(min_length=1, max_length=160)

class GenealogyIn(BaseModel):
    parent_batch_id: str = Field(min_length=1, max_length=80)
    child_batch_id: str = Field(min_length=1, max_length=80)
    relationship: str
    allocated_quantity_kg: Optional[float] = Field(default=None, gt=0)
    reference: str = ""


class ProductionLineIn(BaseModel):
    line_type: str
    material: str = Field(min_length=1, max_length=160)
    quantity_kg: float = Field(gt=0)
    batch_id: Optional[str] = None
    reference: str = ""

class ProductionRunIn(BaseModel):
    production_batch_id: str = Field(min_length=1, max_length=80)
    production_date: str
    shift: str
    lines: list[ProductionLineIn] = Field(min_length=1)

class MetalStreamIn(BaseModel):
    stream_name: str
    stream_type: str  # input, product, residue, wip, wastewater
    wet_mass_kg: float = Field(ge=0)
    moisture_pct: Optional[float] = Field(default=None, ge=0, le=100)
    assay_wt_pct: dict[str, float] = {}
    assay_basis: str = "dry_basis"  # dry_basis or as_received
    approved_lab_result: bool = False

class MetalBalanceIn(BaseModel):
    report_name: str
    streams: list[MetalStreamIn] = Field(min_length=1)
    metals: list[str] = ["Ni", "Co", "Li", "Cu", "Mn"]

@app.on_event("startup")
def seed_admin():
    with SessionLocal() as db:
        username = os.getenv("ADMIN_USERNAME", "admin")
        password = os.getenv("ADMIN_PASSWORD", "ChangeMe-Immediately-123!")
        if not db.query(User).filter_by(username=username).first():
            db.add(User(username=username, password_hash=pwd.hash(password), department="management"))
            db.commit()

@app.get("/health")
def health(): return {"status": "ok", "service": "hyborn-erp-api"}

@app.post("/auth/token")
def token(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(db_session)):
    user = db.query(User).filter_by(username=form.username, active=True).first()
    if not user or not pwd.verify(form.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect username or password")
    encoded = jwt.encode({"sub": user.username, "exp": datetime.now(timezone.utc) + timedelta(hours=10)},
                         SECRET, algorithm=ALGORITHM)
    return {"access_token": encoded, "token_type": "bearer", "username": user.username,
            "department": user.department}

@app.get("/auth/me")
def me(user: User = Depends(get_user)):
    return {"username": user.username, "department": user.department}

@app.post("/admin/users")
def create_user(username: str, password: str, department: str,
                db: Session = Depends(db_session), user: User = Depends(get_user)):
    if user.department != "management": raise HTTPException(403, "Management only")
    if department not in DEPARTMENTS: raise HTTPException(400, "Unknown department")
    if db.query(User).filter_by(username=username).first(): raise HTTPException(409, "Username exists")
    new_user = User(username=username, password_hash=pwd.hash(password), department=department)
    db.add(new_user); db.commit(); log(db, user, "create_user", "admin")
    return {"created": True, "username": username, "department": department}

@app.get("/records/{module}")
def list_records(module: str, db: Session = Depends(db_session), user: User = Depends(get_user)):
    if module not in MODULES: raise HTTPException(404, "Unknown module")
    require_module(module, user)
    rows = db.query(Record).filter_by(module=module).order_by(Record.id.desc()).limit(300).all()
    import json
    return [{"id": r.id, "batch_id": r.batch_id, "title": r.title, "data": json.loads(r.payload),
             "status": r.status, "created_at": r.created_at.isoformat()} for r in rows]

@app.post("/records/{module}")
def create_record(module: str, body: RecordIn, db: Session = Depends(db_session),
                  user: User = Depends(get_user)):
    if module not in MODULES: raise HTTPException(404, "Unknown module")
    require_module(module, user)
    # Assays are exclusively Lab & QC owned. Reject assay-like fields elsewhere.
    assay_keys = {"assay", "ni_pct", "co_pct", "mn_pct", "li_pct", "cu_pct", "fe_pct",
                  "moisture_pct", "coa_result", "lab_result"}
    if module != "lab_qc" and assay_keys.intersection(k.lower() for k in body.data):
        raise HTTPException(400, "Assay and COA result fields can only be entered by Lab & QC")
    import json
    row = Record(module=module, batch_id=body.batch_id, title=body.title,
                 payload=json.dumps(body.data), status=body.status, created_by=user.id)
    db.add(row); db.commit(); db.refresh(row)
    log(db, user, "create_record", module, row.id)
    return {"id": row.id, "module": module, "batch_id": row.batch_id, "status": row.status}

@app.post("/records/{module}/{record_id}/review")
def review_record(module: str, record_id: int, decision: str,
                  db: Session = Depends(db_session), user: User = Depends(get_user)):
    if module not in MODULES: raise HTTPException(404, "Unknown module")
    if module == "lab_qc" and user.department not in ("lab_qc", "management"):
        raise HTTPException(403, "Only Lab & QC or Management can review QC records")
    if module != "lab_qc" and user.department != "management":
        raise HTTPException(403, "Management approval only for this module")
    if decision not in ("approved", "rejected"):
        raise HTTPException(400, "Decision must be approved or rejected")
    row = db.query(Record).filter_by(id=record_id, module=module).first()
    if not row: raise HTTPException(404, "Record not found")
    row.status = decision
    db.commit()
    log(db, user, f"review_{decision}", module, row.id)
    return {"id": row.id, "status": row.status}


@app.post("/inventory/movements")
def create_stock_movement(body: StockMovementIn, db: Session = Depends(db_session),
                          user: User = Depends(get_user)):
    if user.department not in ("store", "management"):
        raise HTTPException(403, "Store or Management access required")
    if body.movement_type not in ("receipt", "issue", "adjustment"):
        raise HTTPException(400, "movement_type must be receipt, issue or adjustment")
    row = StockMovement(material=body.material, batch_id=body.batch_id,
                        movement_type=body.movement_type, quantity_kg=body.quantity_kg,
                        warehouse=body.warehouse, reference=body.reference, created_by=user.id)
    db.add(row); db.commit(); db.refresh(row)
    log(db, user, "create_stock_movement", "store", row.id)
    return {"id": row.id, "status": row.status, "message": "Pending approval; stock has not changed yet."}

@app.post("/inventory/movements/{movement_id}/approve")
def approve_stock_movement(movement_id: int, db: Session = Depends(db_session),
                           user: User = Depends(get_user)):
    if user.department != "management":
        raise HTTPException(403, "Only Management can post stock movements")
    row = db.query(StockMovement).filter_by(id=movement_id).first()
    if not row: raise HTTPException(404, "Movement not found")
    if row.status != "pending": raise HTTPException(409, "Movement is already reviewed")
    if row.movement_type == "issue":
        current = db.query(StockMovement).filter_by(material=row.material, warehouse=row.warehouse, status="posted").all()
        balance = sum(m.quantity_kg if m.movement_type in ("receipt", "adjustment") else -m.quantity_kg for m in current)
        if row.quantity_kg > balance:
            raise HTTPException(400, f"Insufficient stock. Available: {balance:.3f} kg")
    row.status = "posted"; row.approved_by = user.username
    row.posted_at = datetime.now(timezone.utc)
    db.commit(); log(db, user, "approve_stock_movement", "store", row.id)
    return {"id": row.id, "status": row.status, "posted_at": row.posted_at.isoformat()}

@app.get("/inventory/stock")
def inventory_stock(db: Session = Depends(db_session), user: User = Depends(get_user)):
    movements = db.query(StockMovement).filter_by(status="posted").all()
    totals = {}
    for m in movements:
        key = (m.material, m.warehouse)
        totals[key] = totals.get(key, 0.0) + (m.quantity_kg if m.movement_type in ("receipt", "adjustment") else -m.quantity_kg)
    return [{"material": k[0], "warehouse": k[1], "balance_kg": round(v, 3)} for k, v in sorted(totals.items())]

@app.get("/inventory/movements")
def inventory_movements(db: Session = Depends(db_session), user: User = Depends(get_user)):
    if user.department not in ("store", "management"):
        raise HTTPException(403, "Store or Management access required")
    rows = db.query(StockMovement).order_by(StockMovement.id.desc()).limit(500).all()
    return [{"id": r.id, "material": r.material, "batch_id": r.batch_id, "movement_type": r.movement_type,
             "quantity_kg": r.quantity_kg, "warehouse": r.warehouse, "reference": r.reference,
             "status": r.status, "approved_by": r.approved_by} for r in rows]

@app.post("/batches/genealogy")
def add_batch_genealogy(body: GenealogyIn, db: Session = Depends(db_session),
                        user: User = Depends(get_user)):
    if user.department not in ("production", "management"):
        raise HTTPException(403, "Production or Management access required")
    if body.relationship not in ("split", "merge", "reprocess"):
        raise HTTPException(400, "relationship must be split, merge or reprocess")
    if body.parent_batch_id == body.child_batch_id:
        raise HTTPException(400, "A batch cannot be its own parent")
    row = BatchGenealogy(parent_batch_id=body.parent_batch_id, child_batch_id=body.child_batch_id,
                         relationship=body.relationship, allocated_quantity_kg=body.allocated_quantity_kg,
                         reference=body.reference, created_by=user.id)
    db.add(row); db.commit(); db.refresh(row)
    log(db, user, "create_batch_genealogy", "production", row.id)
    return {"id": row.id, "parent_batch_id": row.parent_batch_id, "child_batch_id": row.child_batch_id}

@app.get("/batches/{batch_id}/genealogy")
def get_batch_genealogy(batch_id: str, db: Session = Depends(db_session), user: User = Depends(get_user)):
    rows = db.query(BatchGenealogy).filter(
        (BatchGenealogy.parent_batch_id == batch_id) | (BatchGenealogy.child_batch_id == batch_id)
    ).order_by(BatchGenealogy.id.asc()).all()
    return [{"parent_batch_id": r.parent_batch_id, "child_batch_id": r.child_batch_id,
             "relationship": r.relationship, "allocated_quantity_kg": r.allocated_quantity_kg,
             "reference": r.reference} for r in rows]


@app.post("/production/runs")
def create_production_run(body: ProductionRunIn, db: Session = Depends(db_session),
                          user: User = Depends(get_user)):
    if user.department not in ("production", "management"):
        raise HTTPException(403, "Production or Management access required")
    if any(x.line_type not in ("feed", "chemical", "product", "residue") for x in body.lines):
        raise HTTPException(400, "line_type must be feed, chemical, product or residue")
    if db.query(ProductionRun).filter_by(production_batch_id=body.production_batch_id).first():
        raise HTTPException(409, "Production batch ID already exists")
    # Feed lines create pending inventory issues. They do not reduce stock until management posts them.
    run=ProductionRun(production_batch_id=body.production_batch_id, production_date=body.production_date,
                      shift=body.shift, created_by=user.id)
    db.add(run); db.flush()
    pending_movements=[]
    for line in body.lines:
        db.add(ProductionRunLine(run_id=run.id, line_type=line.line_type, material=line.material,
                                 quantity_kg=line.quantity_kg, batch_id=line.batch_id, reference=line.reference))
        if line.line_type in ("feed", "chemical"):
            mv=StockMovement(material=line.material, batch_id=line.batch_id, movement_type="issue",
                             quantity_kg=line.quantity_kg, warehouse="Main Store",
                             reference=f"Production {body.production_batch_id}", created_by=user.id)
            db.add(mv); db.flush(); pending_movements.append(mv.id)
    db.commit(); db.refresh(run)
    log(db,user,"create_production_run","production",run.id)
    return {"run_id":run.id,"production_batch_id":run.production_batch_id,
            "status":run.status,"pending_inventory_movement_ids":pending_movements,
            "note":"Feed and chemical issues remain pending; Management must approve stock posting."}

@app.get("/production/runs")
def list_production_runs(db: Session = Depends(db_session), user: User = Depends(get_user)):
    if user.department not in ("production","management"):
        raise HTTPException(403,"Production or Management access required")
    runs=db.query(ProductionRun).order_by(ProductionRun.id.desc()).limit(300).all()
    result=[]
    for r in runs:
        lines=db.query(ProductionRunLine).filter_by(run_id=r.id).all()
        result.append({"production_batch_id":r.production_batch_id,"production_date":r.production_date,
                       "shift":r.shift,"status":r.status,
                       "lines":[{"type":x.line_type,"material":x.material,"quantity_kg":x.quantity_kg,
                                 "batch_id":x.batch_id} for x in lines]})
    return result

@app.post("/metal-balance/calculate")
def calculate_metal_balance(body: MetalBalanceIn, db: Session = Depends(db_session),
                             user: User = Depends(get_user)):
    if user.department not in ("lab_qc","management"):
        raise HTTPException(403,"Lab & QC or Management access required")
    allowed_types={"input","product","residue","wip","wastewater"}
    if any(x.stream_type not in allowed_types for x in body.streams):
        raise HTTPException(400,"Invalid stream type")
    if any(x.assay_basis not in ("dry_basis","as_received") for x in body.streams):
        raise HTTPException(400,"assay_basis must be dry_basis or as_received")
    metals=[m for m in body.metals if m in {"Ni","Co","Li","Cu","Mn","Fe","Al","Zn","Ca","Mg"}]
    if not metals: raise HTTPException(400,"Select at least one supported metal")
    results={}
    missing=[]
    for metal in metals:
        input_kg=0.0; output_kg=0.0; detail=[]
        for stream in body.streams:
            assay=stream.assay_wt_pct.get(metal)
            if assay is None:
                missing.append(f"{stream.stream_name}: missing {metal} assay")
                continue
            if not stream.approved_lab_result:
                missing.append(f"{stream.stream_name}: {metal} assay not marked as approved Lab & QC result")
                continue
            if assay < 0 or assay > 100:
                raise HTTPException(400,f"Invalid {metal} assay for {stream.stream_name}")
            dry_mass=stream.wet_mass_kg
            if stream.assay_basis=="dry_basis":
                if stream.moisture_pct is None:
                    missing.append(f"{stream.stream_name}: moisture required for dry-basis assay")
                    continue
                dry_mass=stream.wet_mass_kg*(1-stream.moisture_pct/100)
            metal_kg=dry_mass*assay/100
            if stream.stream_type=="input": input_kg+=metal_kg
            else: output_kg+=metal_kg
            detail.append({"stream":stream.stream_name,"type":stream.stream_type,
                           "dry_mass_kg":round(dry_mass,4),"assay_wt_pct":assay,"metal_kg":round(metal_kg,4)})
        results[metal]={"input_metal_kg":round(input_kg,4),"accounted_output_metal_kg":round(output_kg,4),
                        "difference_kg":round(input_kg-output_kg,4),
                        "closure_pct":round(output_kg/input_kg*100,3) if input_kg>0 else None,
                        "streams":detail}
    complete=len(missing)==0
    payload={"report_name":body.report_name,"status":"complete" if complete else "incomplete",
             "metals":results,"missing_or_unapproved_data":sorted(set(missing)),
             "methodology":"Dry mass x approved elemental assay wt%. Inputs are compared with products, residues, WIP and wastewater streams. Difference is unaccounted within the declared boundary, not automatically process loss.",
             "warning":"Do not use as a statutory or commercial reconciliation until source records, boundaries, sampling and approvals are independently validated."}
    db.add(MetalBalanceReport(report_name=body.report_name,report_json=json.dumps(payload),
                              status=payload["status"],created_by=user.id))
    db.commit()
    log(db,user,"calculate_metal_balance","lab_qc")
    return payload

@app.get("/metal-balance/reports")
def metal_balance_reports(db: Session = Depends(db_session), user: User = Depends(get_user)):
    if user.department not in ("lab_qc","management"):
        raise HTTPException(403,"Lab & QC or Management access required")
    rows=db.query(MetalBalanceReport).order_by(MetalBalanceReport.id.desc()).limit(100).all()
    return [{"id":r.id,"report_name":r.report_name,"status":r.status,"created_at":r.created_at.isoformat(),
             "report":json.loads(r.report_json)} for r in rows]


@app.post("/documents/photos")
@app.post("/documents/upload")
async def upload_photo(
    module: str = Form(...),
    record_id: Optional[int] = Form(default=None),
    batch_id: Optional[str] = Form(default=None),
    files: list[UploadFile] = File(...),
    db: Session = Depends(db_session),
    user: User = Depends(get_user)
):
    if module not in MODULES:
        raise HTTPException(400, "Unknown module")
    require_module(module, user)
    if len(files) > 10:
        raise HTTPException(400, "Maximum 10 files per upload")
    if record_id is not None:
        record = db.query(Record).filter_by(id=record_id, module=module).first()
        if not record:
            raise HTTPException(404, "Linked record not found in this module")
        if batch_id and record.batch_id and batch_id != record.batch_id:
            raise HTTPException(400, "Batch ID does not match linked record")
        batch_id = batch_id or record.batch_id
    saved = []
    for upload in files:
        if upload.content_type not in ALLOWED_UPLOAD_TYPES:
            raise HTTPException(415, f"Unsupported file type: {upload.content_type}. Use JPG, PNG, WEBP or PDF.")
        is_pdf = upload.content_type == "application/pdf"
        limit = MAX_PDF_BYTES if is_pdf else MAX_IMAGE_BYTES
        content = await upload.read(limit + 1)
        if not content:
            raise HTTPException(400, "Empty file")
        if len(content) > limit:
            raise HTTPException(413, "Each PDF must be 20 MB or smaller; each photo must be 10 MB or smaller")
        # Basic file signature validation; MIME header supplied by the browser is not trusted.
        signatures = {
            "image/jpeg": content.startswith(b"\xff\xd8\xff"),
            "image/png": content.startswith(b"\x89PNG\r\n\x1a\n"),
            "image/webp": len(content) > 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP",
            "application/pdf": content.startswith(b"%PDF-")
        }
        if not signatures.get(upload.content_type, False):
            raise HTTPException(415, "File content does not match the declared file type")
        stored = f"{uuid.uuid4().hex}{ALLOWED_UPLOAD_TYPES[upload.content_type]}"
        destination = UPLOAD_DIR / stored
        destination.write_bytes(content)
        doc = Document(module=module, record_id=record_id, batch_id=batch_id,
                       original_name=(upload.filename or "photo")[:255], stored_name=stored,
                       content_type=upload.content_type, size_bytes=len(content), uploaded_by=user.id)
        db.add(doc); db.flush()
        saved.append({"id": doc.id, "module": module, "record_id": record_id,
                      "batch_id": batch_id, "filename": doc.original_name,
                      "content_type": doc.content_type, "size_bytes": doc.size_bytes})
    db.commit()
    log(db, user, "upload_documents", module, record_id)
    return {"uploaded": saved}

@app.get("/documents")
def list_documents(module: str, record_id: Optional[int] = None, batch_id: Optional[str] = None,
                   db: Session = Depends(db_session), user: User = Depends(get_user)):
    if module not in MODULES: raise HTTPException(400, "Unknown module")
    require_module(module, user)
    query=db.query(Document).filter_by(module=module)
    if record_id is not None: query=query.filter_by(record_id=record_id)
    if batch_id is not None: query=query.filter_by(batch_id=batch_id)
    rows=query.order_by(Document.id.desc()).limit(300).all()
    return [{"id":d.id,"module":d.module,"record_id":d.record_id,"batch_id":d.batch_id,
             "filename":d.original_name,"content_type":d.content_type,"size_bytes":d.size_bytes,
             "uploaded_at":d.created_at.isoformat()} for d in rows]

@app.get("/documents/{document_id}/file")
@app.get("/documents/{document_id}/photo")
def get_photo(document_id: int, db: Session = Depends(db_session), user: User = Depends(get_user)):
    doc=db.query(Document).filter_by(id=document_id).first()
    if not doc: raise HTTPException(404, "Document not found")
    require_module(doc.module, user)
    path=UPLOAD_DIR / doc.stored_name
    if not path.exists(): raise HTTPException(404, "Photo file is missing from storage")
    return FileResponse(path, media_type=doc.content_type, filename=doc.original_name, content_disposition_type="attachment")

@app.get("/dashboard")
def dashboard(db: Session = Depends(db_session), user: User = Depends(get_user)):
    counts = {m: db.query(Record).filter_by(module=m).count() for m in MODULES}
    return {"company": "Hyborn Chemtech Pvt Ltd", "record_counts": counts,
            "total_records": sum(counts.values()),
            "note": "KPIs and metal recovery must be calculated only from approved, complete source records."}

@app.get("/audit")
def audit(db: Session = Depends(db_session), user: User = Depends(get_user)):
    if user.department != "management": raise HTTPException(403, "Management only")
    rows = db.query(AuditLog).order_by(AuditLog.id.desc()).limit(500).all()
    return [{"username": r.username, "action": r.action, "module": r.module,
             "record_id": r.record_id, "created_at": r.created_at.isoformat()} for r in rows]
