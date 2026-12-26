from datetime import datetime, timezone

from sqlmodel import Field, SQLModel

from src.models.enums import ColorMode, FileStatus, FileType


class File_Records(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    print_requests_id: int = Field(foreign_key="print_requests.id", index=True)

    original_filename: str = Field(max_length=255)

    file_path: str | None = Field(default=None, max_length=500)
    mime_type: str | None = Field(default=None, max_length=100)
    file_type: FileType
    file_size: int | None = None

    copies: int = Field(default=1)
    page_count: int = Field(default=1)

    paper_size_id: int = Field(foreign_key="paper_sizes.id")
    color_mode: ColorMode

    subtotal_cost_centavos: int = Field(default=0)

    status: FileStatus = Field(default=FileStatus.AVAILABLE)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    deleted_at: datetime | None = None
