from enum import Enum
from fastapi import APIRouter
from sqlalchemy import func, distinct

from db.database import SessionLocal
from db.models import Segment, UserSegment, User

router = APIRouter(prefix='/segments', tags=['segments'])


class FreelancerTypes(Enum):
    WANT = "WANT"
    WILL = "WILL"
    IN = "IN"


@router.get('')
async def get_segments():
    with SessionLocal() as session:
        segments = session.query(
            Segment,
            func.count(distinct(UserSegment.user_id)).label('users_count')
        ).outerjoin(
            UserSegment,
            Segment.id == UserSegment.segment_id
        ).group_by(
            Segment.id
        ).all()
        
        return [
            {
                "id": segment.id,
                "name": segment.name,
                "users": users_count
            }
            for segment, users_count in segments
        ]


@router.get("/freelancer_type/{segment}")
async def get_freelancer_type(freelancer_type: FreelancerTypes, segment: str, token: str):
    with SessionLocal() as session:
        query = session.query(UserSegment, User) \
            .join(User, UserSegment.user_id == User.id) \
            .join(Segment, UserSegment.segment_id == Segment.id) \
            .filter(Segment.name == segment)

        if freelancer_type == FreelancerTypes.WANT:
            return [{"segment": i[0], "user": i[1]} for i in query.filter(
                UserSegment.completed_tasks == 0,
                UserSegment.claimed_tasks == 0).all()]
        elif freelancer_type == FreelancerTypes.WILL:
            return [{"segment": i[0], "user": i[1]} for i in query.filter(
                UserSegment.completed_tasks < 3,
                UserSegment.claimed_tasks > 0).all()]
        elif freelancer_type == FreelancerTypes.IN:
            return [{"segment": i[0], "user": i[1]} for i in query.filter(
                UserSegment.completed_tasks >= 3).all()]
