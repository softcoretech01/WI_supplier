# ERP Database Analysis Report

## 1. Database Summary
- **SQL Server Name**: `SACHIN\LOCALDB#A626731D`
- **Database Name**: `EtexLive`
- **SQL Server Version**: `Microsoft SQL Server 2025 (RC1) - 17.0.925.4 (X64) 
	Sep  9 2025 17:31:28 
	Copyright (C) 2025 Microsoft Corporation
	Express Edition (64-bit) on Windows 10 Home 10.0 <X64> (Build 26200: ) (Hypervisor)
`
- **Current User**: `dbo`

## 2. ERP Business Tables
Here are the identified business tables matching your criteria:

| Entity | Closest Matching Table | Reason |
|---|---|---|
| Supplier | `mSupplier` | Exists in ERP with name matching the entity |
| Buyer | `mBuyer` | Exists in ERP with name matching the entity |
| Proposal | `tSupplierPropasal` | Exists in ERP with name matching the entity |
| Proposal Details | `tSupplierPropasalDtl` | Exists in ERP with name matching the entity |
| Quotation | `tQuotation` | Exists in ERP with name matching the entity |
| Machine | `mmachine` | Exists in ERP with name matching the entity |
| Model | `mmachinemodel` | Exists in ERP with name matching the entity |
| Customer | `mBuyer` | Exists in ERP with name matching the entity |
| Company | `sCompanyDetail` | Exists in ERP with name matching the entity |
| Waiting List | `tPendingWork` | Exists in ERP with name matching the entity |
| Attachments | `tblAttachements` | Exists in ERP with name matching the entity |
| Documents | `tbl_DocumentList` | Exists in ERP with name matching the entity |

## 3. Missing Tables
Based on the ERP schema, all requested entities have a matching table, except 'Customer' which is natively handled via the `mBuyer` table in this ERP system.

## 4. Tables to Reuse
| Existing Table | Why reuse? | Frontend Screen | API Endpoint |
|---|---|---|---|
| `mSupplier` | Master list of suppliers | Supplier Selection | `GET /api/suppliers` |
| `mBuyer` | Master list of buyers | Buyer Selection | `GET /api/buyers` |
| `tSupplierPropasal` | Core proposal headers | Proposal Filter/Grid | `GET /api/proposals` |
| `tSupplierPropasalDtl` | Proposal line items | Rate Editing Dialog | `PUT /api/proposals/{id}/rates` |
| `mmachinemodel` | Available models | Proposal Filter | `GET /api/models` |

## 5. Suggested FastAPI Models
```python
from pydantic import BaseModel
from typing import List, Optional

class SupplierProposalBase(BaseModel):
    proposal_no: str
    supplier_name: str
    model_name: str
    rate: Optional[float]

class BuyerBase(BaseModel):
    buyer_id: int
    buyer_name: str
    whatsapp_no: str
```

## 6. Suggested API Endpoints
- `GET /api/proposals`: Fetch list of proposals from `tSupplierPropasal`
- `PUT /api/proposals/{id}/rate`: Update rate in `tSupplierPropasalDtl`
- `GET /api/buyers`: Fetch buyers from `mBuyer`
- `POST /api/whatsapp/send`: Trigger WhatsApp integration (business logic only, no new tables)

## Detailed Table Analysis (Identified Business Tables)
### `tQuotation`
#### Structure
| Column | Type | Length | Null | Identity | Default | PK | FK |
|---|---|---|---|---|---|---|---|
| pkQuotationid | bigint | 8 | False | True |  | PK |  |
| Quotno | varchar | 50 | True | False |  |  |  |
| QuotCode | varchar | 50 | True | False |  |  |  |
| fkEnquiryId | bigint | 8 | True | False |  |  |  |
| QuotDt | datetime | 8 | True | False |  |  |  |
| Remarks | varchar | 255 | True | False |  |  |  |
| bCancel | bit | 1 | True | False | ((0)) |  |  |
| CancelBy | int | 4 | True | False |  |  |  |
| cancelDt | datetime | 8 | True | False |  |  |  |
| Creason | varchar | 250 | True | False |  |  |  |
| CreateBy | int | 4 | True | False |  |  |  |
| CreateDt | datetime | 8 | True | False |  |  |  |
| bGenerate | bit | 1 | True | False |  |  |  |
| bulkQuotation | bit | 1 | True | False |  |  |  |
| RptFile | varchar | 150 | True | False |  |  |  |

#### Sample Data (TOP 5)
| pkQuotationid | Quotno | QuotCode | fkEnquiryId | QuotDt | Remarks | bCancel | CancelBy | cancelDt | Creason | CreateBy | CreateDt | bGenerate | bulkQuotation | RptFile |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 11324 | 11815 | 11815 | 2311 | 2011-03-01 00:00:00 |  | None | None | None | None | 1 | 2011-02-24 17:40:15.617000 | False | None | None |
| 11325 | 11816 | 11816 | 2311 | 2011-03-01 00:00:00 |  | None | None | None | None | 1 | 2011-02-24 17:40:15.617000 | None | None | None |
| 11341 | 11832 | 11832 | 863 | 2011-03-03 00:00:00 |  | None | None | None | None | 1 | 2011-02-24 17:40:15.617000 | None | None | None |
| 11342 | 11833 | 11833 | 1035 | 2011-03-03 00:00:00 |  | None | None | None | None | 1 | 2011-02-24 17:40:15.617000 | None | None | None |
| 11345 | 11836 | 11836 | 863 | 2011-03-06 00:00:00 |  | None | None | None | None | 1 | 2011-02-24 17:40:15.617000 | None | None | None |

### `tQuotationDtl`
#### Structure
| Column | Type | Length | Null | Identity | Default | PK | FK |
|---|---|---|---|---|---|---|---|
| pkQuotationDtlid | bigint | 8 | False | True |  | PK |  |
| fkQuotationid | bigint | 8 | True | False |  |  |  |
| fkEnquiryDtlId | bigint | 8 | True | False |  |  |  |
| fkPropasalDtlId | bigint | 8 | True | False |  |  |  |
| Qty | numeric | 9 | True | False |  |  |  |
| Rate | numeric | 9 | True | False |  |  |  |
| bCancel | bit | 1 | True | False | ((0)) |  |  |
| bSalConfig | bit | 1 | True | False |  |  |  |

#### Sample Data (TOP 5)
| pkQuotationDtlid | fkQuotationid | fkEnquiryDtlId | fkPropasalDtlId | Qty | Rate | bCancel | bSalConfig |
|---|---|---|---|---|---|---|---|
| 14977 | 11324 | 2311 | 3514 | 8 | 19000.00 | None | False |
| 15229 | 11324 | 2311 | 2584 | 8 | 13650.00 | None | None |
| 15230 | 11324 | 2311 | 3369 | 21 | 18000.00 | None | None |
| 15231 | 11324 | 2311 | 3539 | 12 | 20000.00 | None | False |
| 15232 | 11324 | 2311 | 3586 | 18 | 27000.00 | None | None |

### `tSupplierPropasal`
#### Structure
| Column | Type | Length | Null | Identity | Default | PK | FK |
|---|---|---|---|---|---|---|---|
| pkPropasalId | bigint | 8 | False | True |  | PK |  |
| propasalNo | varchar | 50 | True | False |  |  |  |
| propasalCode | int | 4 | True | False |  |  |  |
| propasalDt | datetime | 8 | True | False |  |  |  |
| fkSupplierId | int | 4 | True | False |  |  |  |
| through | int | 4 | True | False |  |  |  |
| Payterm | int | 4 | True | False |  |  |  |
| remarks | nvarchar | 600 | True | False |  |  |  |
| photo | varchar | -1 | True | False |  |  |  |
| bSold | int | 4 | True | False | ((0)) |  |  |
| accessories | varchar | -1 | True | False |  |  |  |
| bCancel | bit | 1 | True | False | ((0)) |  |  |
| CancelBy | int | 4 | True | False |  |  |  |
| CancelDt | datetime | 8 | True | False |  |  |  |
| cReason | nvarchar | 510 | True | False |  |  |  |
| createDt | datetime | 8 | True | False | (getdate()) |  |  |
| createBy | int | 4 | True | False |  |  |  |
| confidential | varchar | 1500 | True | False |  |  |  |
| waitinglist | varchar | 1500 | True | False |  |  |  |
| finalPrice | varchar | 200 | True | False |  |  |  |
| PurchasedBy | int | 4 | True | False |  |  |  |

#### Sample Data (TOP 5)
| pkPropasalId | propasalNo | propasalCode | propasalDt | fkSupplierId | through | Payterm | remarks | photo | bSold | accessories | bCancel | CancelBy | CancelDt | cReason | createDt | createBy | confidential | waitinglist | finalPrice | PurchasedBy |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 5 | 5 | 2003-10-31 00:00:00 | 37 | 1 | 0 | None | None | 1 | 40 Picanol " GTM -2-R" Weaving Machines, Yoc 1986-1989, reed space 1900mm, 2 colours, Mechanical Dobby Staubli 2232 S, Each warp Beam + 1 cloth roll | None | None | None | None | 2011-02-24 10:34:03.573000 | None | None | None | None | None |
| 2 | 6 | 6 | 2003-10-31 00:00:00 | 43 | 1 | 0 | 12 Sulzer Looms, Model TW-11 130 MW 105 E10 D1 F,    12 - Sulzer  TW-11 130 ES 105 E10 D1,    5  sulzer PU, 153", VSK, 110 E10 D1R, 1981-82 | None | 1 | 12 Sulzer Looms, Model TW-11 130 MW 105 E10 D1 F,  S/No 62000, Type Projectile, 130" wide, 6 cams,  1 single beam, warp beam diameter 800mm or 940 mm,  6 heald frames,  1 cloth roll,  1 weft accumulator, 5 drop bars,  15 projectiles,  6000 heald wire & droppers, 85% guide teeth,  8 to 10 harness lever   PRICE: $ 9500/= EACH C&F  | None | None | None | None | 2011-02-24 10:34:03.573000 | None | None | None | None | None |
| 3 | 7 | 7 | 2003-11-06 00:00:00 | 38 | 1 | 0 | None | None | 1 | 2 x PICANOL rapier looms type GTM-4R-AS, year 1992 190cm wide, Staubli 2660 electronic dobby each machine with :- 1.5 x warp beams, 800mm flange 1.5 x cloth rollers 4 x warp stop bars 4 x Picanol Galaxy weft feeders 4000 x drop/heald wires  Price : GBP 11,500 each C&F.  | None | None | None | None | 2011-02-24 10:34:03.573000 | None | None | None | None | None |
| 4 | 8 | 8 | 2003-11-09 00:00:00 | 39 | 1 | 0 | 08   SULZER     P7100 S390 N4 SP D1  | None | 1 | 6   SULZER  projectiles   P7100  S390 N4 SP D1 year  1988,  working width 3900mm, 4 colours, mechanical STAUBLI dobby  2035  with 18 shaft levers installed,  with side tucking device  without centre tucking device,  Each loom equipped with: 3  weft feeder TECNOMATEX,  14  heald frames,  looms able to work with half beams,  3 looms with 1 pair of half beams and  5 looms with 1 full beam Ø  700mm,  1.5 cloth roller ,  4.000 droppers and healds.  Price :  28.500  EURO  Each  Mill Floor     | None | None | None | None | 2011-02-24 10:34:03.573000 | None | None | None | None | None |
| 5 | 10 | 10 | 2003-10-23 00:00:00 | 44 | 1 | 0 | None | None | 1 | Rapier Weaving Looms, SM 92/93, with mechanical STÄUBLI dobby, Type 2232, ROJ and IRO weft accumulators, Warp beam, Cloth beam, Shafts, Reeds, Drop-wires  14 machines 340 cm wide, made in 1986-1989 5  machines 230 cm wide, made in 1987-1988    | None | None | None | None | 2011-02-24 10:34:03.573000 | None | None | None | None | None |

### `mmachine`
#### Structure
| Column | Type | Length | Null | Identity | Default | PK | FK |
|---|---|---|---|---|---|---|---|
| MachineId | int | 4 | False | True |  | PK |  |
| MCode | nvarchar | 100 | True | False |  |  |  |
| MName | nvarchar | 400 | True | False |  |  |  |
| fkMakeId | int | 4 | True | False |  |  |  |
| Remarks | nvarchar | 2000 | True | False |  |  |  |
| CreateDt | datetime | 8 | True | False | (getdate()) |  |  |
| Createby | int | 4 | True | False |  |  |  |
| bActive | bit | 1 | True | False | ((1)) |  |  |
| bSink | bit | 1 | True | False | ((0)) |  |  |

#### Sample Data (TOP 5)
| MachineId | MCode | MName | fkMakeId | Remarks | CreateDt | Createby | bActive | bSink |
|---|---|---|---|---|---|---|---|---|
| 1 | 7 | Somet Terry | 32 |  | 2011-02-22 13:03:22.917000 | 1 | True | False |
| 2 | 8 | Sulzer Rapier | 1 |  | 2011-02-22 13:03:22.917000 | 1 | True | False |
| 3 | 9 | Sulzer Projectile | 1 |  | 2011-02-22 13:03:22.917000 | 1 | True | False |
| 4 | 13 | Dornier Jacquard | 2 |  | 2011-02-22 13:03:22.917000 | 1 | True | False |
| 5 | 14 | Picanol Jacquard | 4 |  | 2011-02-22 13:03:22.917000 | 1 | True | False |

### `tbl_PendingWorkStatus`
#### Structure
| Column | Type | Length | Null | Identity | Default | PK | FK |
|---|---|---|---|---|---|---|---|
| Id | int | 4 | False | True |  | PK |  |
| WorkDate | int | 4 | True | False |  |  |  |
| PendingWork | int | 4 | True | False |  |  |  |
| AssignedBy | int | 4 | True | False |  |  |  |
| AssignedTo | int | 4 | True | False |  |  |  |
| DueDate | datetime | 8 | True | False |  |  |  |
| DueStatus | int | 4 | True | False |  |  |  |
| PendingWorkStatus | varchar | -1 | True | False |  |  |  |
| WorkDone | varchar | -1 | True | False |  |  |  |
| CreatedDate | datetime | 8 | True | False |  |  |  |
| CreatedBy | int | 4 | True | False |  |  |  |
| ModifyBy | int | 4 | True | False |  |  |  |
| ModifyDate | datetime | 8 | True | False |  |  |  |

#### Sample Data (TOP 5)
*No data found.*

### `mmachinemodel`
#### Structure
| Column | Type | Length | Null | Identity | Default | PK | FK |
|---|---|---|---|---|---|---|---|
| mModelId | bigint | 8 | False | True |  | PK |  |
| mMCode | nvarchar | 200 | True | False |  |  |  |
| modelName | nvarchar | 400 | True | False |  |  |  |
| Macmodel | varchar | 100 | True | False |  |  |  |
| Remarks | nvarchar | 2000 | True | False |  |  |  |
| CreateDt | datetime | 8 | True | False | (getdate()) |  |  |
| Createby | int | 4 | True | False |  |  |  |
| bActive | bit | 1 | True | False | ((1)) |  |  |

#### Sample Data (TOP 5)
| mModelId | mMCode | modelName | Macmodel | Remarks | CreateDt | Createby | bActive |
|---|---|---|---|---|---|---|---|
| 1 | 1 | Dobby | None | None | 2011-02-16 12:21:08.310000 | 1 | True |
| 2 | 2 | Cam | None | None | 2011-02-16 12:21:08.310000 | 1 | True |
| 3 | 3 | Jacquard | None | None | 2011-02-16 12:21:08.310000 | 1 | True |
| 4 | 4 | Rappier | None |  | 2011-02-16 12:21:08.310000 | 1 | True |
| 5 | 5 | Projectile | None | None | 2011-02-16 12:21:08.310000 | 1 | True |

### `mBuyerDtl`
#### Structure
| Column | Type | Length | Null | Identity | Default | PK | FK |
|---|---|---|---|---|---|---|---|
| pkBuyerId | bigint | 8 | False | True |  | PK |  |
| BuyerId | bigint | 8 | False | False |  |  |  |
| bofficeAddress01 | nvarchar | 600 | True | False |  |  |  |
| bofficeAddress02 | nvarchar | 600 | True | False |  |  |  |
| bfactoryAddress01 | nvarchar | 600 | True | False |  |  |  |
| bfactoryAddress02 | nvarchar | 600 | True | False |  |  |  |
| bCity | nvarchar | 200 | True | False |  |  |  |
| countryId | int | 4 | True | False |  |  |  |
| contPersonName01 | nvarchar | 200 | True | False |  |  |  |
| contPersonMobile01 | nvarchar | 200 | True | False |  |  |  |
| contPersonPPort01 | nvarchar | 200 | True | False |  |  |  |
| contPersonName02 | nvarchar | 200 | True | False |  |  |  |
| contPersonMobile02 | nvarchar | 200 | True | False |  |  |  |
| contPersonPPort02 | nvarchar | 200 | True | False |  |  |  |
| bStaffContact | bit | 1 | True | False | ((1)) |  |  |
| reference | varchar | 200 | True | False |  |  |  |
| stdCode | nvarchar | 200 | True | False |  |  |  |
| officePhone | nvarchar | 200 | True | False |  |  |  |
| resPhone | nvarchar | 200 | True | False |  |  |  |
| fax | nvarchar | 200 | True | False |  |  |  |
| eMail | nvarchar | 1000 | True | False |  |  |  |
| website | nvarchar | 500 | True | False |  |  |  |
| remarks | nvarchar | 800 | True | False |  |  |  |
| createDt | datetime | 8 | True | False | (getdate()) |  |  |
| createBy | int | 4 | True | False |  |  |  |

#### Sample Data (TOP 5)
| pkBuyerId | BuyerId | bofficeAddress01 | bofficeAddress02 | bfactoryAddress01 | bfactoryAddress02 | bCity | countryId | contPersonName01 | contPersonMobile01 | contPersonPPort01 | contPersonName02 | contPersonMobile02 | contPersonPPort02 | bStaffContact | reference | stdCode | officePhone | resPhone | fax | eMail | website | remarks | createDt | createBy |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | 18/8, P.R.K. Nagar Irugur Coimbatore 641 103 |  |  |  | 1 | 1 | Shanker | 98422-18232 |  | Jayaram | 94432 89210 |  | False |  |  |  |  | 2545831 | sankararputha@gmail.com |  | TW 11 / rapiers | 2011-02-24 16:51:05.743000 | 1 |
| 2 | 2 |  | None |  | None | 0 | 1 | RAJENDRAN ARUMUGAM |  |  |  |  |  | True | None |  |  |  |  | rajendranca@hotmail.com |  |  | 2011-02-24 16:51:05.743000 | 1 |
| 3 | 3 |  | None |  | None | 0 | 1 | Viswanathan | 98422 - 34546 |  |  |  |  | False |  |  | 98422 - 34546 |  |  |  |  |  | 2011-02-24 16:51:05.743000 | 1 |
| 4 | 4 | DELHI | None | None | None | 0 | 1 | MOHINDRA-DELHI |  |  | None | None |  | True | None | None | 011-26104940 | 011-26104940 | 011-26104940 |  | None | None | 2011-02-24 16:51:05.743000 | 1 |
| 5 | 5 | UTHUKULI | None | None | None | 0 | 1 | PALANISAMY |  |  | None | None |  | True | None | None | 04294-261842 |  |  |  | None | None | 2011-02-24 16:51:05.743000 | 1 |

### `tbl_DocumentList`
#### Structure
| Column | Type | Length | Null | Identity | Default | PK | FK |
|---|---|---|---|---|---|---|---|
| DocumentListID | bigint | 8 | False | True |  | PK |  |
| DocumentIssedBy | varchar | 50 | True | False |  |  |  |
| NatureOfDocument | varchar | 50 | True | False |  |  |  |
| DocumentName | varchar | 50 | True | False |  |  |  |
| Documents | int | 4 | True | False |  |  |  |
| Location | varchar | 50 | True | False |  |  |  |
| DateOfMovement | datetime | 8 | True | False |  |  |  |
| PresentHolderName | varchar | 50 | True | False |  |  |  |
| CreatedDate | datetime | 8 | False | False |  |  |  |
| CreatedBy | int | 4 | False | False |  |  |  |
| ModifiedDate | datetime | 8 | True | False |  |  |  |
| ModifiedBy | int | 4 | True | False |  |  |  |
| IsActive | bit | 1 | False | False |  |  |  |
| IsClear | int | 4 | True | False |  |  |  |

#### Sample Data (TOP 5)
| DocumentListID | DocumentIssedBy | NatureOfDocument | DocumentName | Documents | Location | DateOfMovement | PresentHolderName | CreatedDate | CreatedBy | ModifiedDate | ModifiedBy | IsActive | IsClear |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | New India Insurance Co. Ltd | Wind Mill HTSC No. 1633 & 1635 Insurance Policy | Policy No.72160036190600000005 | 1 | Office (04/04/2019 -03/04/2020) | None |  | 2020-02-25 17:04:30.390000 | 85 | 2020-02-25 17:11:57.840000 | 85 | True | 0 |
| 2 | United India Insurance Company Limited | Wind Mill HTSC No. 1520 & 1521 Insurance Policy | Policy No.1704001119P10563268 | 1 | Office (08/07/19 - 07/07/2020) | None |  | 2020-02-25 17:11:48.780000 | 85 | None | None | True | 0 |

### `Tbl_amCompany`
#### Structure
| Column | Type | Length | Null | Identity | Default | PK | FK |
|---|---|---|---|---|---|---|---|
| Companyid | int | 4 | False | True |  |  |  |
| CompanyName | varchar | 250 | True | False |  |  |  |
| Active | bit | 1 | True | False |  |  |  |
| CreatedDate | datetime | 8 | True | False |  |  |  |
| CreatedBy | int | 4 | True | False |  |  |  |
| ModifyDate | datetime | 8 | True | False |  |  |  |
| ModifyBy | int | 4 | True | False |  |  |  |
| Isclose | int | 4 | True | False |  |  |  |

#### Sample Data (TOP 5)
| Companyid | CompanyName | Active | CreatedDate | CreatedBy | ModifyDate | ModifyBy | Isclose |
|---|---|---|---|---|---|---|---|
| 1 | Fine Weeave Textiles | False | 2019-08-06 13:21:53.300000 | 85 | None | None | 0 |
| 2 | Vision Global | True | 2019-08-12 11:52:10.840000 | 85 | None | None | 0 |
| 3 | VISION TEXTILES | False | 2019-09-26 15:14:45.997000 | 85 | None | None | 0 |
| 4 | New Vision Wind Power Pvt.Ltd | True | 2019-10-09 11:30:40.943000 | 85 | None | None | 0 |
| 5 | M.Sathishkumaar (Individual) | True | 2019-10-16 17:23:08.923000 | 85 | 2019-12-13 15:54:00.680000 | 85 | 0 |

### `tPendingWork`
#### Structure
| Column | Type | Length | Null | Identity | Default | PK | FK |
|---|---|---|---|---|---|---|---|
| pkPendWorkid | bigint | 8 | False | True |  | PK |  |
| fkuserid | bigint | 8 | True | False |  |  |  |
| pendingWork | varchar | -1 | True | False |  |  |  |
| CreateDt | datetime | 8 | True | False |  |  |  |
| CreateBy | int | 4 | True | False |  |  |  |
| bComplete | bit | 1 | True | False |  |  |  |
| bactive | bit | 1 | True | False | ((1)) |  |  |
| fkbuyerid | int | 4 | True | False |  |  |  |
| fksupplierid | int | 4 | True | False |  |  |  |
| AssignTo | varchar | 500 | True | False |  |  |  |
| WorkDate | varchar | 100 | True | False |  |  |  |
| DueDateCompletion | varchar | 100 | True | False |  |  |  |
| AssignBy | int | 4 | True | False |  |  |  |
| AllocateUSer | int | 4 | True | False |  |  |  |
| Status | varchar | 100 | True | False |  |  |  |
| DateOfCompletion | varchar | 100 | True | False |  |  |  |
| DocName | varchar | -1 | True | False |  |  |  |
| ClosedByMD | bit | 1 | True | False |  |  |  |
| ModifyDate | datetime | 8 | True | False |  |  |  |
| ModifyBy | int | 4 | True | False |  |  |  |

#### Sample Data (TOP 5)
| pkPendWorkid | fkuserid | pendingWork | CreateDt | CreateBy | bComplete | bactive | fkbuyerid | fksupplierid | AssignTo | WorkDate | DueDateCompletion | AssignBy | AllocateUSer | Status | DateOfCompletion | DocName | ClosedByMD | ModifyDate | ModifyBy |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 2 | test | 2011-06-09 15:06:13.403000 | 2 | True | False | None | None | None | None | None | None | None | None | None | None | None | None | None |
| 2 | 1 | Test 123 | 2011-06-10 18:33:11.380000 | 1 | None | False | 2263 | 0 | None | None | None | None | None | None | None | None | None | None | None |
| 3 | 2 | Contact person : Balu need Pu 153" 8looms he asked to send the offer - test | 2011-06-11 12:38:38.403000 | 2 | True | False | 12442 | 0 | None | None | None | None | None | None | None | None | None | None | None |
| 4 | 2 | test | 2011-06-11 12:39:04.153000 | 2 | True | False | 0 | 0 | None | None | None | None | None | None | None | None | None | None | None |
| 5 | 13 | 94432 49895 - Palanisamy - TW 11 -12 looms requirement - he came with MK textiles - he said he will call later,   06.07.11 - he will finalise after 10 days, he is waiting for the bank process | 2011-07-04 10:55:37.920000 | 13 | True | False | 7404 | 0 | None | None | None | None | None | None | None | None | None | None | None |

### `tBuyerEnquiry`
#### Structure
| Column | Type | Length | Null | Identity | Default | PK | FK |
|---|---|---|---|---|---|---|---|
| pkbEnquiryId | bigint | 8 | False | True |  | PK |  |
| enquiryNo | varchar | 50 | True | False |  |  |  |
| enqCode | int | 4 | True | False |  |  |  |
| enquiryDt | datetime | 8 | True | False |  |  |  |
| fkBuyerId | int | 4 | True | False |  |  |  |
| Remarks | varchar | 255 | True | False |  |  |  |
| bBuildingRdy | int | 4 | True | False |  |  |  |
| bCancel | bit | 1 | True | False | ((0)) |  |  |
| CancelBy | int | 4 | True | False |  |  |  |
| CancelDt | datetime | 8 | True | False |  |  |  |
| CReason | varchar | 250 | True | False |  |  |  |
| CreateDt | datetime | 8 | True | False | (getdate()) |  |  |
| Createby | int | 4 | True | False |  |  |  |
| bGenerate | bit | 1 | True | False |  |  |  |
| LivepkbEnquiryId | int | 4 | True | False |  |  |  |
| bLive | bit | 1 | True | False |  |  |  |
| MOREnquiry | int | 4 | True | False |  |  |  |
| MachineSpecification | varchar | -1 | True | False |  |  |  |
| StationCode | int | 4 | True | False |  |  |  |
| NOCPerson | varchar | 150 | True | False |  |  |  |
| CPMobileNo | varchar | 20 | True | False |  |  |  |
| CPEmail | varchar | 50 | True | False |  |  |  |
| MachinePreference | int | 4 | True | False |  |  |  |
| BuyerRefDetails | varchar | -1 | True | False |  |  |  |
| CurrencyCode | int | 4 | True | False |  |  |  |
| MailSend | int | 4 | True | False |  |  |  |
| ModifyDate | varchar | -1 | True | False |  |  |  |

#### Sample Data (TOP 5)
| pkbEnquiryId | enquiryNo | enqCode | enquiryDt | fkBuyerId | Remarks | bBuildingRdy | bCancel | CancelBy | CancelDt | CReason | CreateDt | Createby | bGenerate | LivepkbEnquiryId | bLive | MOREnquiry | MachineSpecification | StationCode | NOCPerson | CPMobileNo | CPEmail | MachinePreference | BuyerRefDetails | CurrencyCode | MailSend | ModifyDate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 4 | 5592 | 5592 | 2008-03-12 00:00:00 | 262 | blow roOm tru LVSA CONDENSOR | 1 | None | None | None | None | 2011-02-24 15:39:52.960000 | 1 | None | None | None | None | None | None | None | None | None | None | None | None | None | None |
| 6 | 16 | 16 | 2007-04-13 00:00:00 | 1924 | 12.10.10 the proposal no:12337 &12304 Sulzer projectile.8.10.10 proposal no:12337 &12304 Sulzer projectile.7.10.10 he didn’t receive our mail - he gave other email id offer forwarded again6.10.10 he informed us to  | 0 | None | None | None | None | 2011-02-24 15:39:52.960000 | 1 | None | None | None | None | None | None | None | None | None | None | None | None | None | None |
| 7 | 17 | 17 | 2007-04-19 00:00:00 | 1378 | 28.10.10 Contact person : Balamurugan he want P7100 he asked to send the offer with photos 6 looms requriment he feel price is high 18.8.10 not required presently  | 0 | None | None | None | None | 2011-02-24 15:39:52.960000 | 1 | None | None | None | None | None | None | None | None | None | None | None | None | None | None |
| 8 | 18 | 18 | 2003-11-11 00:00:00 | 499 | Building not ready | 0 | None | None | None | None | 2011-02-24 15:39:52.960000 | 1 | None | None | None | None | None | None | None | None | None | None | None | None | None | None |
| 9 | 19 | 19 | 2007-03-19 00:00:00 | 352 | 1.12.10  Dornier rapier machines- Proposal no:1261825.11.10  Sulzer and Dornier Rapier machines24.11.10 Sulzer  TW11,PU of single width and Dornier rapier of 220cm17.11.10 Dornier rapier machines- 26 | 0 | None | None | None | None | 2011-02-24 15:39:52.960000 | 9 | None | None | None | None | None | None | None | None | None | None | None | None | None | None |

### `tblAttachements`
#### Structure
| Column | Type | Length | Null | Identity | Default | PK | FK |
|---|---|---|---|---|---|---|---|
| AttachmentId | int | 4 | False | True |  | PK |  |
| MessageId | int | 4 | False | False |  |  |  |
| Filename | varchar | 250 | False | False |  |  |  |

#### Sample Data (TOP 5)
| AttachmentId | MessageId | Filename |
|---|---|---|
| 1 | 1 |  |

### `sCompanyDetail`
#### Structure
| Column | Type | Length | Null | Identity | Default | PK | FK |
|---|---|---|---|---|---|---|---|
| sId | int | 4 | False | True |  |  |  |
| sCompanyName | varchar | 100 | True | False |  |  |  |
| sCompanySubName | varchar | 100 | True | False |  |  |  |
| sAddress1 | varchar | 100 | True | False |  |  |  |
| sAddress2 | varchar | 100 | True | False |  |  |  |
| sCity | varchar | 50 | True | False |  |  |  |
| sCountry | varchar | 50 | True | False |  |  |  |
| sPhone | varchar | 100 | True | False |  |  |  |
| sMobile | varchar | 100 | True | False |  |  |  |
| sFax | varchar | 100 | True | False |  |  |  |
| sEmail | varchar | 100 | True | False |  |  |  |
| sOthers | varchar | 100 | True | False |  |  |  |
| sCreateBy | int | 4 | True | False |  |  |  |
| sCreateDate | datetime | 8 | True | False |  |  |  |
| bActive | bit | 1 | True | False |  |  |  |

#### Sample Data (TOP 5)
| sId | sCompanyName | sCompanySubName | sAddress1 | sAddress2 | sCity | sCountry | sPhone | sMobile | sFax | sEmail | sOthers | sCreateBy | sCreateDate | bActive |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | SHARANYA TEXMACH | USED IMPORTED TEXTILE MACHINERY | No 12B, 1ST Floor, Ranagasamy Naidu Street Opp : Coimbatore Stock Exchange, | Above of Bank Of Baroda,  Trichy Road, | Coimbatore – 641 005 | India | +91-422 -2311849 / 2323618 | +91-98433-15849 / 93871 15849 | +91-422-2316839 | sharanya@etexusa.com |  | 1 | 2011-01-14 12:41:14.807000 | True |

### `mSupplier`
#### Structure
| Column | Type | Length | Null | Identity | Default | PK | FK |
|---|---|---|---|---|---|---|---|
| SupplierId | bigint | 8 | False | True |  | PK |  |
| sCode | nvarchar | 100 | True | False |  |  |  |
| sName | nvarchar | 300 | True | False |  |  |  |
| rateId | int | 4 | True | False |  |  |  |
| bActive | bit | 1 | True | False |  |  |  |

#### Sample Data (TOP 5)
| SupplierId | sCode | sName | rateId | bActive |
|---|---|---|---|---|
| 1 | 5236 | Sea Bridge Shipping CO (LLC) | 1 | True |
| 2 | 9772 | SKT/ Kumar Textile 4/Vanithia Textile | 1 | True |
| 3 | 5190 | Mei International srl | 1 | True |
| 4 | 7402 | Ari Fabrics India | 1 | True |
| 5 | 11596 | Ekart Textile | 1 | True |

### `tSupplierPropasalDtl`
#### Structure
| Column | Type | Length | Null | Identity | Default | PK | FK |
|---|---|---|---|---|---|---|---|
| pkPropasalDtlId | bigint | 8 | False | True |  | PK |  |
| fkPropasalId | bigint | 8 | True | False |  |  |  |
| fkMachineId | int | 4 | True | False |  |  |  |
| fkmModelid | int | 4 | True | False |  |  |  |
| fkWidthId | int | 4 | True | False |  |  |  |
| machColor | varchar | 50 | True | False |  |  |  |
| machYear | varchar | 50 | True | False |  |  |  |
| Quantity | numeric | 9 | True | False |  |  |  |
| Rate | varchar | 50 | True | False |  |  |  |
| PriceTerm | int | 4 | True | False |  |  |  |
| fkCurrencyId | int | 4 | True | False |  |  |  |
| fkPriorityId | int | 4 | True | False |  |  |  |
| Ratetype | int | 4 | True | False |  |  |  |
| Macmodel | int | 4 | True | False |  |  |  |
| bCancel | bit | 1 | True | False | ((0)) |  |  |
| bQuotation | bit | 1 | True | False | ((0)) |  |  |

#### Sample Data (TOP 5)
| pkPropasalDtlId | fkPropasalId | fkMachineId | fkmModelid | fkWidthId | machColor | machYear | Quantity | Rate | PriceTerm | fkCurrencyId | fkPriorityId | Ratetype | Macmodel | bCancel | bQuotation |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 1 | 12 | 1 | 11 | 2 | 1986-1989 | 40.00 | 0.00 | 0 | 2 | None | None | None | None | None |
| 4 | 2 | 3 | 2 | 1 | 4 | 1981-82 | 5.00 | 16500.00 | 1 | 1 | None | 1 | None | None | None |
| 5 | 3 | 12 | 1 | 11 | 4 | 1992 | 2.00 | 11500.00 | 1 | 3 | None | 1 | None | None | None |
| 6 | 4 | 3 | 1 | 1 | 4 | 1988 | 6.00 | 28500.00 | 2 | 2 | None | 1 | None | None | None |
| 10 | 5 | 4 | 1 | 0 |  |  | 0.00 | 0.00 | 0 | None | None | None | None | None | None |

### `mBuyer`
#### Structure
| Column | Type | Length | Null | Identity | Default | PK | FK |
|---|---|---|---|---|---|---|---|
| BuyerId | bigint | 8 | False | True |  | PK |  |
| bCode | nvarchar | 100 | True | False |  |  |  |
| bName | nvarchar | 300 | True | False |  |  |  |
| rateId | int | 4 | True | False |  |  |  |
| bActive | bit | 1 | True | False | ((1)) |  |  |
| bSink | bit | 1 | True | False |  |  |  |

#### Sample Data (TOP 5)
| BuyerId | bCode | bName | rateId | bActive | bSink |
|---|---|---|---|---|---|
| 1 | 1 | AG SHANKER K. Erector- DO NOT CALL | 1 | True | False |
| 2 | 2 | RAJENDRAN ARUMUGAM-2 | 1 | True | False |
| 3 | 3 | VISWANATHAN | 1 | True | False |
| 4 | 4 | MOHINDRA-DELHI-4 | 1 | True | False |
| 5 | 5 | PALANISAMY-5 | 1 | True | False |

## ERP Relationship Diagram
```mermaid
erDiagram
    mSupplier ||--o{ tSupplierPropasal : "submits"
    tSupplierPropasal ||--|{ tSupplierPropasalDtl : "contains"
    mBuyer ||--o{ tBuyerEnquiry : "makes"
    mmachine ||--o{ mmachinemodel : "has"
```
