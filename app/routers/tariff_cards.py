from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from app.core.database import get_db
from app.models.base import TariffCard, Feedback
from app.schemas.tariff_card import TariffCardSummary, FeedbackCreate, FeedbackResponse, TariffCardUpdate
from app.services.audit_service import log_audit


router = APIRouter(tags=["Tariff Cards"])


@router.get("/", response_model=list[TariffCardSummary])
async def list_recent_tariff_cards(db: AsyncSession = Depends(get_db)):
    """Return tariff cards created in the last 24 hours."""
    cutoff = datetime.utcnow() - timedelta(hours=24)
    result = await db.execute(
        select(TariffCard)
        .where(TariffCard.created_at >= cutoff)
        .order_by(TariffCard.created_at.desc())
    )
    return result.scalars().all()


@router.post("/{tariff_card_uuid}/feedback", response_model=FeedbackResponse, status_code=status.HTTP_201_CREATED)
async def submit_tariff_feedback(
    tariff_card_uuid: str,
    payload: FeedbackCreate,
    db: AsyncSession = Depends(get_db),
):
    """Save user feedback for a tariff card."""
    result = await db.execute(select(TariffCard).where(TariffCard.uuid == tariff_card_uuid))
    tariff_card = result.scalars().first()
    if not tariff_card:
        raise HTTPException(status_code=404, detail="Tariff card not found")

    feedback = Feedback(
        tariff_card_id=tariff_card.id,
        feedback_text=payload.feedback_text,
        system_error_ref=payload.system_error_ref,
    )
    db.add(feedback)
    await db.commit()
    await db.refresh(feedback)
    
    # Log audit trail for feedback submission
    await log_audit(
        db=db,
        action="FEEDBACK",
        performed_by="user",
        entity_type="feedback",
        entity_id=feedback.id
    )
    
    return feedback


@router.get("/{tariff_card_uuid}", response_model=TariffCardSummary)
async def get_tariff_card(
    tariff_card_uuid: str,
    db: AsyncSession = Depends(get_db),
):
    """Get a single tariff card by UUID."""
    result = await db.execute(
        select(TariffCard).where(TariffCard.uuid == tariff_card_uuid)
    )
    tariff_card = result.scalars().first()
    if not tariff_card:
        raise HTTPException(status_code=404, detail="Tariff card not found")
    return tariff_card


@router.patch("/{tariff_card_uuid}", response_model=TariffCardSummary)
async def update_tariff_card(
    tariff_card_uuid: str,
    payload: TariffCardUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update a tariff card."""
    result = await db.execute(
        select(TariffCard).where(TariffCard.uuid == tariff_card_uuid)
    )
    tariff_card = result.scalars().first()
    if not tariff_card:
        raise HTTPException(status_code=404, detail="Tariff card not found")
    
    update_data = payload.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(tariff_card, key, value)
    
    db.add(tariff_card)
    await db.commit()
    await db.refresh(tariff_card)
    return tariff_card


@router.delete("/{tariff_card_uuid}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_tariff_card(
    tariff_card_uuid: str,
    db: AsyncSession = Depends(get_db),
):
    """Delete a tariff card."""
    result = await db.execute(
        select(TariffCard).where(TariffCard.uuid == tariff_card_uuid)
    )
    tariff_card = result.scalars().first()
    if not tariff_card:
        raise HTTPException(status_code=404, detail="Tariff card not found")
    
    await db.execute(
        delete(TariffCard).where(TariffCard.uuid == tariff_card_uuid)
    )
    await db.commit()
    return


@router.get("/{tariff_card_uuid}/feedback", response_model=List[FeedbackResponse])
async def get_tariff_card_feedback(
    tariff_card_uuid: str,
    db: AsyncSession = Depends(get_db),
):
    """Get all feedback for a tariff card."""
    result = await db.execute(
        select(TariffCard).where(TariffCard.uuid == tariff_card_uuid)
    )
    tariff_card = result.scalars().first()
    if not tariff_card:
        raise HTTPException(status_code=404, detail="Tariff card not found")
    
    feedback_result = await db.execute(
        select(Feedback).where(Feedback.tariff_card_id == tariff_card.id)
        .order_by(Feedback.submitted_at.desc())
    )
    feedbacks = feedback_result.scalars().all()
    return feedbacks
