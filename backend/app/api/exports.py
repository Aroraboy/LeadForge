from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional
import pandas as pd
import io

from app.db.database import get_db
from app.models.models import Lead, LeadStatus

router = APIRouter()


@router.get("/leads.csv")
async def export_leads_csv(
    db: AsyncSession = Depends(get_db),
    status: Optional[LeadStatus] = None,
    min_score: Optional[float] = Query(None, ge=0, le=10),
):
    """Export leads as CSV."""
    leads = await _get_leads(db, status, min_score)
    df = _leads_to_df(leads)

    output = io.StringIO()
    df.to_csv(output, index=False)
    output.seek(0)

    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=leads.csv"},
    )


@router.get("/leads.xlsx")
async def export_leads_excel(
    db: AsyncSession = Depends(get_db),
    status: Optional[LeadStatus] = None,
    min_score: Optional[float] = Query(None, ge=0, le=10),
):
    """Export leads as Excel."""
    leads = await _get_leads(db, status, min_score)
    df = _leads_to_df(leads)

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, sheet_name="Leads", index=False)
        # Auto-size columns
        worksheet = writer.sheets["Leads"]
        for col in worksheet.columns:
            max_len = max(len(str(cell.value or "")) for cell in col) + 2
            worksheet.column_dimensions[col[0].column_letter].width = min(max_len, 50)

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=leads.xlsx"},
    )


async def _get_leads(db, status, min_score):
    query = select(Lead)
    if status:
        query = query.where(Lead.status == status)
    if min_score is not None:
        query = query.where(Lead.lead_score >= min_score)
    query = query.order_by(Lead.lead_score.desc().nullslast())
    result = await db.execute(query)
    return result.scalars().all()


def _leads_to_df(leads) -> pd.DataFrame:
    rows = []
    for lead in leads:
        notes = lead.analysis_notes or {}
        rows.append({
            "Business Name": lead.business_name,
            "Website": lead.website or "",
            "Email": lead.email or "",
            "Phone": lead.phone or "",
            "Address": lead.address or "",
            "City": lead.city or "",
            "Country": lead.country or "",
            "Business Type": lead.business_type or "",
            "Rating": lead.rating or "",
            "Reviews": lead.review_count or 0,
            "Has Website": "Yes" if lead.has_website else "No",
            "Lead Score": lead.lead_score or "",
            "Website Score": lead.website_score or "",
            "Status": lead.status.value if lead.status else "",
            "Issues": "; ".join(notes.get("issues", [])),
            "Opportunities": "; ".join(notes.get("opportunities", [])),
            "Source": lead.source or "",
            "Email Confidence": f"{int((lead.email_confidence or 0) * 100)}%",
            "Created": lead.created_at.strftime("%Y-%m-%d") if lead.created_at else "",
        })

    return pd.DataFrame(rows)
