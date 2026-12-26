from fastapi import APIRouter, Depends
from sqlmodel import Session, select

from src.database import get_session
from src.models.paper_sizes import Paper_Sizes
from src.schemas.paper_sizes import PaperSizeRead

router = APIRouter(tags=["catalog"])


@router.get("/paper_sizes", response_model=list[PaperSizeRead])
def paper_sizes(
    session: Session = Depends(get_session),
) -> list[Paper_Sizes]:
    return list(
        session.exec(
            select(Paper_Sizes)
            .where(Paper_Sizes.is_active == True)  # noqa: E712
            .order_by(Paper_Sizes.id)  # type: ignore[arg-type]
        ).all()
    )
