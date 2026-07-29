import uuid
from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from db.models import Prediction, Profile

# backend_service (the role this module's connection authenticates as) has
# BYPASSRLS -- Postgres enforces nothing here. Every function that's meant to
# be scoped to a specific user takes that user_id explicitly and filters on
# it below; that WHERE clause is the entire safety net for this connection,
# so don't drop it. See backend/migrations/0001_init.sql for the RLS this
# role deliberately bypasses.


async def insert_prediction(session: AsyncSession, **fields) -> Prediction:
    prediction = Prediction(**fields)
    session.add(prediction)
    await session.commit()
    await session.refresh(prediction)
    return prediction


async def fetch_prediction(session: AsyncSession, prediction_id: str) -> Prediction | None:
    try:
        pid = uuid.UUID(prediction_id)
    except ValueError:
        return None
    return await session.get(Prediction, pid)


async def is_admin(session: AsyncSession, user_id: str) -> bool:
    profile = await session.get(Profile, uuid.UUID(user_id))
    return bool(profile and profile.is_admin)


async def fetch_profile(session: AsyncSession, user_id: str) -> Profile | None:
    return await session.get(Profile, uuid.UUID(user_id))


async def update_ground_truth(
    session: AsyncSession, prediction_id: str, user_id: str, ground_truth_class_index: int
) -> Prediction | None:
    """Records a clinician's optional correction of a prediction, for later
    use in evaluating/retraining the model. Only the scan's own owner may
    submit this -- not admins, not other users -- hence the user_id check."""
    prediction = await fetch_prediction(session, prediction_id)
    if not prediction or str(prediction.user_id) != user_id:
        return None

    prediction.ground_truth_class_index = ground_truth_class_index
    prediction.ground_truth_submitted_at = datetime.now(timezone.utc)
    await session.commit()
    await session.refresh(prediction)
    return prediction
