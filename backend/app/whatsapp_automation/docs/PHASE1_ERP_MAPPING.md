# Phase 1 — ERP & Codebase Analysis (EtexLive)

> Source of truth: existing SQLAlchemy models in `backend/app/models/`, raw SQL already used in
> `whatsapp_router.py`, and the schema dump in `analysis_report.md`. **No ERP table was modified,
> renamed, or seeded.** Fields that do not exist in ERP are marked **NOT FOUND IN ERP**.

## 1. Architecture understanding (existing system)

| Layer | Detail |
|---|---|
| Frontend | React 18 + Vite + Bootstrap 5 + PrimeReact + Axios. Entry `main.jsx` → `App.jsx` → `ProposalFilter`. Bearer token attached from `localStorage` by `axiosConfig.js`. |
| Backend | FastAPI `Supplier Proposal Management API`. Layers: Router → Service → Repository → Model. Envelope via `responses.py` (`success_response` / `error_response`). |
| ERP DB | **Microsoft SQL Server `EtexLive`** via `app/db/database.py` (`get_db`, `SessionLocal`, pyodbc/Trusted_Connection). **Read-only master data.** |
| App DB | **MySQL `EtexHistory`** via `app/db/mysql_database.py` (`get_mysql_db`, `MySQLSessionLocal`, `MySQLBase`). Today holds only `history_logs`. Provisioned by `MySQLBase.metadata.create_all` (`create_mysql_tables.py`). **This is where all new automation tables go.** |
| Auth | JWT (`core/security.py`, `deps.get_current_user`). Mock users `admin/admin123`, `viewer/viewer123`. Currently **not enforced** on most routers. |
| WhatsApp | `services/whatsapp_service.py` → Meta Cloud API `graph.facebook.com/v19.0`. Sends **document** messages; `mock` token → mock mode. Webhook verify + status receiver in `whatsapp_router.py`. |
| PDF | `services/pdf_service.py` `PdfService.generate_proposal_pdf(proposal)` → `io.BytesIO`. **Reused as-is** for offers. |
| Unused | `backend/whatsapp_logs.db` (SQLite) — no code references it. Left untouched. |

## 2. Required-field → ERP mapping

Legend: PK = primary key, FK = foreign key (logical unless stated). Rate/price columns are **varchar** in ERP.

| Required field | ERP Table | ERP Column | Key | Notes |
|---|---|---|---|---|
| Customer / Buyer | `mBuyer` | `BuyerId` (PK), `bName`, `bCode`, `bActive` | PK `BuyerId` | Customers are modelled as buyers. |
| Buyer contact / Phone | `mBuyerDtl` | `contPersonMobile01`, `contPersonMobile02`, `eMail`, `bCity`, `countryId` | `BuyerId` (FK→mBuyer) | Phone lookup already used in `whatsapp_router.get_contact_phone`. |
| **WhatsApp Number** | — | — | — | **NOT FOUND IN ERP** as a dedicated column. Reuse `contPersonMobile01/02`; normalise to digits. |
| Supplier | `mSupplier` | `SupplierId` (PK), `sName`, `sCode`, `bActive` | PK `SupplierId` | |
| Supplier contact / Phone | `mSupplierDtl` | `contPersonMobile01/02` | `SupplierId` | Queried by raw SQL in `whatsapp_router`; **not** an ORM model. |
| Machine | `mmachine` | `MachineId` (PK), `MName`, `MCode`, `fkMakeId`, `bActive` | PK `MachineId` | `MName` e.g. "Sulzer Rapier", "Somet Terry". Acts as **machine type/name**. |
| **Machine Category** | — | (`mmachine.MName` / `mmachinemodel.modelName` closest) | — | **NOT FOUND IN ERP** as a distinct category taxonomy/table. `fkMakeId` → make/brand master (not modelled). Category is **derived** from `MName` (+ model) at the application level. |
| Machine Model | `mmachinemodel` | `mModelId` (PK), `modelName`, `Macmodel`, `mMCode` | PK `mModelId` | e.g. "Dobby", "Cam", "Jacquard", "Rappier", "Projectile". |
| Machine Type | `mmachine` | `MName` | — | Same as Machine; no separate "type" column. |
| Machine Specification | `tSupplierPropasalDtl` / `tSupplierPropasal` | `machColor`, `machYear`, `fkWidthId`, `remarks`, `accessories` | — | Specs live on the proposal line + proposal remarks. Free-text. |
| Width (reed space) | `tSupplierPropasalDtl` | `fkWidthId` | FK → width master | Width master table **NOT modelled** (id only). |
| Year of manufacture | `tSupplierPropasalDtl` | `machYear` (varchar, e.g. "1986-1989") | — | Ranges stored as text. |
| Colours | `tSupplierPropasalDtl` | `machColor` (id/text) | — | |
| **Capacity** | — | — | — | **NOT FOUND IN ERP.** Textile looms are described by width/colours/year, not "capacity". The excavator/"500 bottles per hour" example does not map to this ERP. |
| **Location (of machine)** | — | — | — | **NOT FOUND IN ERP** on machine/proposal. Buyer location: `mBuyerDtl.bCity`,`countryId`. Company/supplier: `sCompanyDetail`. Machine has no location column. |
| **Availability** | `tSupplierPropasal` | `bSold`, `bCancel` | — | Partial: `bSold`/`bCancel` imply not-available. No explicit "available/reserved" status field. |
| Price / Rate | `tSupplierPropasalDtl` | `Rate` (**varchar**), `fkCurrencyId`, `PriceTerm`; `tSupplierPropasal.finalPrice` (varchar) | — | Must parse strings defensively; currency is an id. |
| Proposal | `tSupplierPropasal` | `pkPropasalId` (PK), `propasalNo`, `propasalDt`, `fkSupplierId`, `remarks`, `bSold`, `bCancel`, `finalPrice` | PK `pkPropasalId` | **Proposals ARE the "offers".** |
| Proposal Detail | `tSupplierPropasalDtl` | `pkPropasalDtlId` (PK), `fkPropasalId` (FK→proposal), `fkMachineId`, `fkmModelid`, `Quantity`, `Rate` | PK / FK | Line items. |
| Quotation | `tQuotation` | `pkQuotationid` (PK), `Quotno`, `QuotDt`, `fkEnquiryId`, `bCancel` | PK | |
| Quotation Detail | `tQuotationDtl` | `pkQuotationDtlid` (PK), `fkQuotationid`, `fkPropasalDtlId`, `Qty`, `Rate` | PK / FK | Links quotation → proposal detail. |
| **Offer (as entity)** | `tSupplierPropasal` | (= proposal) | — | No separate `Offer` table. Offer = proposal. |
| Offer Date | `tSupplierPropasal` | `propasalDt` (and `createDt`) | — | Used for the "last 3 months" window. |
| **Offer Validity / Expiry** | — | — | — | **NOT FOUND IN ERP.** No validity/expiry column. "Recent/valid" is approximated by `propasalDt` within lookback window AND `bCancel=0` AND (optionally) `bSold=0`. |
| **Offer Status** | `tSupplierPropasal` | `bSold`, `bCancel` | — | Only these flags; no status enum. |
| Enquiry | `tBuyerEnquiry` | `pkbEnquiryId` (PK), `fkBuyerId`, `MachineSpecification`, `CPMobileNo`, `CPEmail`, `MachinePreference` | PK | Existing enquiry table (buyer-linked). **Not** auto-written by automation (see Phase 5). |
| Attachments | `tblAttachements` | `AttachmentId` (PK), `MessageId`, `Filename` | PK | |
| Follow-up / Pending work | `tPendingWork` | `pkPendWorkid` (PK), `pendingWork`, `AssignTo`, `Status`, `DueDateCompletion`, `fkbuyerid`, `fksupplierid` | PK | Existing "waiting list"/follow-up concept (read by `waiting_list_router`). |

## 3. NOT FOUND IN ERP — consolidated

These do not exist in `EtexLive` and are handled **only at the application level** (MySQL), never by inventing ERP columns:

1. **WhatsApp number** as a field → reuse `contPersonMobile01/02`, normalised.
2. **Machine Category taxonomy** → derived from `mmachine.MName` (+ model) by an application-level classifier/config.
3. **Capacity** → not applicable to this ERP; questionnaire uses real loom attributes instead.
4. **Machine Location** → not on machine/proposal; only buyer/company location exists.
5. **Explicit Availability status** → approximated from `bSold` / `bCancel`.
6. **Offer Validity/Expiry & Offer Status enum** → approximated from `propasalDt` window + `bCancel`/`bSold`.
7. **Inbound customer / lead entity** → new application table (never auto-create an ERP `mBuyer`).
8. **Conversation state, questionnaire, answers, message log** → new application tables.

## 4. Resolved business rules (from the spec, made explicit)

| Rule | Decision | Where |
|---|---|---|
| "Last 3 months" ambiguity | Configurable `OFFER_LOOKBACK_DAYS` (default **90**, rolling days). Single source of truth in config. | Phase 9 |
| Unknown customer | **Do NOT create an ERP customer.** Create an application-level `wa_lead` and flag for sales. | Phase 5/12 |
| Category is not in ERP | Derive/group from `MName`+`modelName` at application level; keep mapping configurable. | Phase 7/8 |
| Message logging | New `wa_message` table (needs conversation_id/direction/media_id/status not present in `history_logs`); `history_logs` kept for the existing proposal flow. | Phase 16 |

## 5. Domain note (important)

The spec's worked example ("20-ton excavator near Chennai, budget 45 lakhs") is generic. **`EtexLive`
contains used textile weaving machinery** (Sulzer, Picanol, Somet, Dornier looms; models Dobby / Cam /
Jacquard / Rapier / Projectile). The questionnaire, requirement extraction, and matching are therefore
built around **real loom attributes** — machine type (`MName`), model (`modelName`), width, year, colours,
quantity, and budget — not capacity/location. The engines are data-driven so the exact question set stays
configurable without code changes.
