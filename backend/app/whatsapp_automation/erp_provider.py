"""
Real ErpDataProvider — READ-ONLY access to EtexLive via the EXISTING SQLAlchemy
models (Proposal, ProposalDetail, Machine, MachineModel) and buyer contact tables.
No ERP table is written, renamed, or duplicated.

Row → candidate-dict shaping matches the shape documented in `matching.py`. Not
integration-tested here (no live ERP in this environment) — see the tests, which
exercise the orchestrator against a FakeErp implementing the same `ErpDataProvider`
port.
"""
from __future__ import annotations
from datetime import date, timedelta
from typing import Optional
import re
import logging

from sqlalchemy import text, or_
from app.models.proposal import Proposal
from app.models.proposal_detail import ProposalDetail
from app.models.machine import Machine
from app.models.machine_model import MachineModel
from .requirements import parse_year_range, normalize_phone

logger = logging.getLogger(__name__)

_CANDIDATE_LIMIT = 200
_OFFER_LIMIT = 50


class RealErpProvider:
    def __init__(self, session):
        self.session = session

    # ------------------------------------------------------------------ buyers
    def find_buyer_by_phone(self, phone: str) -> Optional[dict]:
        """Match an inbound number to an existing mBuyer via mBuyerDtl contact
        mobiles (last 10 digits). Read-only; never creates a buyer (Phase 5)."""
        digits = normalize_phone(phone)
        if not digits:
            return None
        last10 = digits[-10:]
        row = self.session.execute(
            text(
                "SELECT TOP 1 d.BuyerId AS buyer_id, b.bName AS name "
                "FROM mBuyerDtl d LEFT JOIN mBuyer b ON b.BuyerId = d.BuyerId "
                "WHERE d.contPersonMobile01 LIKE :p OR d.contPersonMobile02 LIKE :p"
            ),
            {"p": f"%{last10}%"},
        ).fetchone()
        if not row:
            return None
        return {"erp_buyer_id": row.buyer_id, "name": row.name}

    # ------------------------------------------------------------------ candidates
    def load_candidates(self, requirement: dict, lookback_days: Optional[int] = None,
                        today: Optional[date] = None) -> list[dict]:
        """Matching machines for a requirement. When `lookback_days` is given, only
        machines with a proposal within that rolling window are returned — so
        categories built from these are guaranteed to have recent offers."""
        mtype = (requirement or {}).get("machine_type")
        model = (requirement or {}).get("model")
        id_filter = self._id_filter(_first_token(mtype), _first_token(model))
        if id_filter is None:
            return []                       # a filter was requested but nothing matched
        q = self._base_query().filter(id_filter)
        if lookback_days is not None:
            if today is None:
                today = date.today()
            q = q.filter(Proposal.propasalDt >= today - timedelta(days=lookback_days))
        return [self._shape(r) for r in q.limit(_CANDIDATE_LIMIT).all()]

    # ------------------------------------------------------------------ offers
    def load_offers_for_category(self, category: str, requirement: dict,
                                 lookback_days: int, today: Optional[date] = None) -> list[dict]:
        """Recent, valid offers (proposals) in a category. Recency uses
        tSupplierPropasal.propasalDt within `lookback_days` (Phase 6/9).

        `category` is matched against machine type (MName) OR model name, so this
        works whether categories are derived from MName (default) or from model.
        """
        if today is None:
            today = date.today()
        cutoff = today - timedelta(days=lookback_days)
        cat = (category or "").strip()
        id_filter = self._id_filter(cat, cat)
        if id_filter is None:
            return []
        q = (self._base_query()
             .filter(Proposal.propasalDt >= cutoff)
             .filter(id_filter)
             .order_by(Proposal.propasalDt.desc())
             .limit(_OFFER_LIMIT))
        return [self._shape(r) for r in q.all()]

    def _id_filter(self, machine_token: str, model_token: str):
        """Resolve text tokens to integer id sets on the small master tables first,
        then build an integer IN() filter on the large detail table. Avoids
        leading-wildcard LIKE across a 51k-row join (which is pathologically slow).

        Returns a SQLAlchemy filter clause, or None if tokens were given but matched
        nothing (so the caller can short-circuit to an empty result).
        """
        machine_ids: list[int] = []
        model_ids: list[int] = []
        if machine_token:
            machine_ids = [r[0] for r in self.session.query(Machine.MachineId)
                           .filter(Machine.MName.like(f"%{machine_token}%")).all()]
        if model_token:
            model_ids = [r[0] for r in self.session.query(MachineModel.mModelId)
                         .filter(MachineModel.modelName.like(f"%{model_token}%")).all()]
        conds = []
        if machine_ids:
            conds.append(ProposalDetail.fkMachineId.in_(machine_ids))
        if model_ids:
            conds.append(ProposalDetail.fkmModelid.in_(model_ids))
        if not conds:
            return None
        return or_(*conds)

    def get_proposal(self, erp_proposal_id: int):
        return (self.session.query(Proposal)
                .filter(Proposal.pkPropasalId == erp_proposal_id).first())

    # ------------------------------------------------------------------ internals
    def _base_query(self):
        # Select only the columns we need (labelled) instead of four full wide ORM
        # entities — avoids loading large varchar(max) description blobs per row.
        return (self.session.query(
                    ProposalDetail.pkPropasalDtlId.label("detail_id"),
                    Proposal.pkPropasalId.label("proposal_id"),
                    Machine.MName.label("mname"),
                    MachineModel.modelName.label("model_name"),
                    ProposalDetail.fkWidthId.label("width"),
                    ProposalDetail.machYear.label("mach_year"),
                    ProposalDetail.Rate.label("rate"),
                    ProposalDetail.Quantity.label("qty"),
                    Proposal.bSold.label("bsold"),
                    Proposal.bCancel.label("bcancel"),
                    Proposal.propasalDt.label("prop_dt"))
                .join(Proposal, Proposal.pkPropasalId == ProposalDetail.fkPropasalId)
                .outerjoin(Machine, Machine.MachineId == ProposalDetail.fkMachineId)
                .outerjoin(MachineModel, MachineModel.mModelId == ProposalDetail.fkmModelid)
                # available only: not cancelled, not sold
                .filter(or_(Proposal.bCancel == None, Proposal.bCancel == False))   # noqa: E711
                .filter(or_(Proposal.bSold == None, Proposal.bSold == 0))           # noqa: E711
                .filter(or_(ProposalDetail.bCancel == None, ProposalDetail.bCancel == False)))  # noqa: E711

    @staticmethod
    def _shape(r) -> dict:
        yf, yt = parse_year_range(r.mach_year)
        return {
            "erp_proposal_id": r.proposal_id,
            "erp_proposal_detail_id": r.detail_id,
            "machine_type": r.mname,
            "model": r.model_name,
            "width": r.width,
            "year_from": yf, "year_to": yt,
            "rate": _parse_rate(r.rate),
            "quantity": _to_int(r.qty),
            "sold": bool(r.bsold),
            "cancelled": bool(r.bcancel),
            "offer_date": r.prop_dt,
        }


def _first_token(text_value: str) -> str:
    tokens = re.split(r"[^A-Za-z0-9]+", str(text_value or "").strip())
    return tokens[0] if tokens and tokens[0] else ""


def _parse_rate(raw) -> Optional[float]:
    """Parse a numeric rate from the ERP varchar Rate column. Returns None if absent."""
    if raw is None:
        return None
    m = re.search(r"\d+(?:\.\d+)?", str(raw).replace(",", ""))
    return float(m.group(0)) if m else None


def _to_int(value) -> Optional[int]:
    if value is None:
        return None
    try:
        return int(float(value))
    except (ValueError, TypeError):
        return None
