from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models import Feedback
from app.schemas import ConfidenceOut


def get_confidence_map(
    db: Session, price_ids: list[int]
) -> dict[int, ConfidenceOut]:
    """Compute report counts, success rate (>= 5 reports), and sample flag per price_id."""
    if not price_ids:
        return {}

    stmt = (
        select(
            Feedback.price_id,
            func.count(Feedback.id),
            func.sum(case((Feedback.worked.is_(True), 1), else_=0)),
            func.sum(case((Feedback.is_sample.is_(True), 1), else_=0)),
        )
        .where(Feedback.price_id.in_(price_ids))
        .group_by(Feedback.price_id)
    )
    result: dict[int, ConfidenceOut] = {}
    for price_id, total_reports, worked_count, sample_count in db.execute(stmt).all():
        reports = int(total_reports or 0)
        worked = int(worked_count or 0)
        is_sample = int(sample_count or 0) > 0
        success_rate = round(worked / reports, 4) if reports >= 5 else None
        result[price_id] = ConfidenceOut(
            reports=reports,
            success_rate=success_rate,
            is_sample=is_sample,
        )
    return result
