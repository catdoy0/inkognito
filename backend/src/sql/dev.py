from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, func, select

from src.database import engine
from src.models.enums import ColorMode, PrinterStatus, TransactionType
from src.models.paper_sizes import Paper_Sizes
from src.models.print_prices import Print_Prices
from src.models.printers import Printers
from src.models.users import Users
from src.models.wallet_transactions import Wallet_Transactions
from src.modules.auth.passwords import hash_password
from src.modules.printer_auth import generate_device_token, hash_device_token
from src.schemas.dev import PaperSizeCreate, PrintPriceCreate
from src.schemas.printers import PrinterCreateRequest

_UNBOUNDED_UPPER = Decimal(101)


class DevConflictError(ValueError):
    """Raised when a dev operation conflicts with existing data."""


class DevValidationError(ValueError):
    """Raised when a dev operation is invalid after merging fields."""


class InsufficientCreditsError(ValueError):
    """Raised when a credit adjustment would make a balance negative."""


def create_printer(data: PrinterCreateRequest) -> tuple[Printers, str]:
    device_token = generate_device_token()
    with Session(engine) as session:
        printer = Printers(
            name=data.name.strip(),
            cups_printer_name=data.cups_printer_name.strip(),
            manufacturer=data.manufacturer,
            model=data.model,
            device_token=device_token,
            device_token_hash=hash_device_token(device_token),
        )
        session.add(printer)
        session.commit()
        session.refresh(printer)
        return printer, device_token


def list_printers() -> list[Printers]:
    with Session(engine) as session:
        return list(session.exec(select(Printers).order_by(Printers.id)).all()) # type: ignore


def get_printer(printer_id: int) -> Printers | None:
    with Session(engine) as session:
        return session.get(Printers, printer_id)


def update_printer(printer_id: int, fields: dict) -> Printers | None:
    with Session(engine) as session:
        printer = session.get(Printers, printer_id)
        if printer is None:
            return None

        for key, value in fields.items():
            if key in {"name", "cups_printer_name", "is_active"} and value is None:
                raise DevValidationError(f"{key} must not be null")
            setattr(printer, key, value)

        if "is_active" in fields:
            if printer.is_active and printer.status == PrinterStatus.DISABLED:
                printer.status = PrinterStatus.OFFLINE
            elif not printer.is_active:
                printer.status = PrinterStatus.DISABLED

        printer.updated_at = datetime.now(timezone.utc)
        session.add(printer)
        session.commit()
        session.refresh(printer)
        return printer


def deactivate_printer(printer_id: int) -> bool:
    with Session(engine) as session:
        printer = session.get(Printers, printer_id)
        if printer is None:
            return False
        printer.is_active = False
        printer.status = PrinterStatus.DISABLED
        printer.updated_at = datetime.now(timezone.utc)
        session.add(printer)
        session.commit()
        return True


def rotate_printer_device_token(printer_id: int) -> tuple[Printers, str] | None:
    with Session(engine) as session:
        printer = session.get(Printers, printer_id)
        if printer is None:
            return None

        device_token = generate_device_token()
        printer.device_token = device_token
        printer.device_token_hash = hash_device_token(device_token)
        printer.updated_at = datetime.now(timezone.utc)
        session.add(printer)
        session.commit()
        session.refresh(printer)
        return printer, device_token


def list_paper_sizes() -> list[Paper_Sizes]:
    with Session(engine) as session:
        return list(session.exec(select(Paper_Sizes).order_by(Paper_Sizes.id)).all()) # type: ignore


def create_paper_size(data: PaperSizeCreate) -> Paper_Sizes:
    with Session(engine) as session:
        existing = session.exec(
            select(Paper_Sizes).where(func.lower(Paper_Sizes.name) == data.name.lower())
        ).first()
        if existing is not None:
            raise DevConflictError(f"Paper size {data.name!r} already exists")

        row = Paper_Sizes(**data.model_dump())
        session.add(row)
        try:
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise DevConflictError(f"Paper size {data.name!r} already exists") from exc
        session.refresh(row)
        return row


def update_paper_size(paper_size_id: int, fields: dict) -> Paper_Sizes | None:
    with Session(engine) as session:
        row = session.get(Paper_Sizes, paper_size_id)
        if row is None:
            return None

        if "name" in fields:
            name = str(fields["name"]).strip()
            if not name:
                raise DevValidationError("name must not be blank")
            existing = session.exec(
                select(Paper_Sizes).where(
                    func.lower(Paper_Sizes.name) == name.lower(),
                    Paper_Sizes.id != paper_size_id,
                )
            ).first()
            if existing is not None:
                raise DevConflictError(f"Paper size {name!r} already exists")
            fields["name"] = name

        for key, value in fields.items():
            if value is None:
                raise DevValidationError(f"{key} must not be null")
            setattr(row, key, value)

        try:
            session.add(row)
            session.commit()
        except IntegrityError as exc:
            session.rollback()
            raise DevConflictError("Paper size conflicts with existing data") from exc
        session.refresh(row)
        return row


def list_print_prices(color_mode: ColorMode | None = None) -> list[Print_Prices]:
    with Session(engine) as session:
        statement = select(Print_Prices).order_by(
            Print_Prices.color_mode,
            Print_Prices.min_coverage, # type: ignore
            Print_Prices.id, # type: ignore
        )
        if color_mode is not None:
            statement = statement.where(Print_Prices.color_mode == color_mode)
        return list(session.exec(statement).all())


def _validate_print_price_band(
    min_coverage: Decimal,
    max_coverage: Decimal | None,
) -> None:
    if min_coverage < 0 or min_coverage > 100:
        raise DevValidationError("min_coverage must be between 0 and 100")
    if max_coverage is not None:
        if max_coverage < 0 or max_coverage > 100:
            raise DevValidationError("max_coverage must be between 0 and 100")
        if max_coverage <= min_coverage:
            raise DevValidationError("max_coverage must be greater than min_coverage")


def _ensure_no_price_overlap(
    session: Session,
    color_mode: ColorMode,
    min_coverage: Decimal,
    max_coverage: Decimal | None,
    exclude_id: int | None = None,
) -> None:
    rows = session.exec(
        select(Print_Prices).where(Print_Prices.color_mode == color_mode)
    ).all()
    new_upper = _UNBOUNDED_UPPER if max_coverage is None else max_coverage

    for row in rows:
        if exclude_id is not None and row.id == exclude_id:
            continue
        existing_upper = (
            _UNBOUNDED_UPPER if row.max_coverage is None else row.max_coverage
        )
        if min_coverage < existing_upper and row.min_coverage < new_upper:
            raise DevConflictError(
                f"Coverage band overlaps existing price band id={row.id} "
                f"([{row.min_coverage}, {row.max_coverage if row.max_coverage is not None else '∞'}] "
                f"for {color_mode.value})"
            )


def create_print_price(data: PrintPriceCreate) -> Print_Prices:
    _validate_print_price_band(data.min_coverage, data.max_coverage)

    with Session(engine) as session:
        _ensure_no_price_overlap(
            session,
            data.color_mode,
            data.min_coverage,
            data.max_coverage,
        )
        row = Print_Prices(**data.model_dump())
        session.add(row)
        session.commit()
        session.refresh(row)
        return row


def update_print_price(price_id: int, fields: dict) -> Print_Prices | None:
    with Session(engine) as session:
        row = session.get(Print_Prices, price_id)
        if row is None:
            return None

        merged = {
            "color_mode": fields.get("color_mode", row.color_mode),
            "min_coverage": fields.get("min_coverage", row.min_coverage),
            "max_coverage": (
                fields["max_coverage"]
                if "max_coverage" in fields
                else row.max_coverage
            ),
            "price_per_page_centavos": fields.get(
                "price_per_page_centavos", row.price_per_page_centavos
            ),
            "is_active": fields.get("is_active", row.is_active),
        }

        for key in ("color_mode", "min_coverage", "price_per_page_centavos", "is_active"):
            if merged[key] is None:
                raise DevValidationError(f"{key} must not be null")

        _validate_print_price_band(
            merged["min_coverage"],
            merged["max_coverage"],
        )
        _ensure_no_price_overlap(
            session,
            merged["color_mode"],
            merged["min_coverage"],
            merged["max_coverage"],
            exclude_id=price_id,
        )

        for key, value in merged.items():
            setattr(row, key, value)
        row.updated_at = datetime.now(timezone.utc)
        session.add(row)
        session.commit()
        session.refresh(row)
        return row


def delete_print_price(price_id: int) -> bool:
    with Session(engine) as session:
        row = session.get(Print_Prices, price_id)
        if row is None:
            return False
        session.delete(row)
        session.commit()
        return True


def list_users() -> list[Users]:
    with Session(engine) as session:
        return list(session.exec(select(Users).order_by(Users.id)).all()) # type: ignore


def set_user_password(user_id: int, new_password: str) -> Users | None:
    with Session(engine) as session:
        user = session.get(Users, user_id)
        if user is None:
            return None
        user.password_hash = hash_password(new_password)
        user.updated_at = datetime.now(timezone.utc)
        session.add(user)
        session.commit()
        session.refresh(user)
        return user


def adjust_user_credits(
    user_id: int,
    amount_centavos: int,
    description: str | None = None,
) -> tuple[Users, Wallet_Transactions] | None:
    with Session(engine) as session:
        user = session.exec(
            select(Users).where(Users.id == user_id).with_for_update()
        ).first()
        if user is None:
            return None

        new_balance = user.credits_centavos + amount_centavos
        if new_balance < 0:
            raise InsufficientCreditsError(
                f"User {user_id} has {user.credits_centavos} centavos; "
                f"adjustment of {amount_centavos} would make the balance negative"
            )

        user.credits_centavos = new_balance
        user.updated_at = datetime.now(timezone.utc)
        transaction = Wallet_Transactions(
            user_id=user.id, # type: ignore
            amount_centavos=amount_centavos,
            transaction_type=TransactionType.ADJUSTMENT,
            description=description or "Dev credit adjustment",
        )
        session.add(user)
        session.add(transaction)
        session.commit()
        session.refresh(user)
        session.refresh(transaction)
        return user, transaction


_DEFAULT_PAPER_SIZES = (
    {
        "name": "US Letter",
        "price_increase_centavos": 0,
        "width_in": Decimal("8.50"),
        "height_in": Decimal("11.00"),
        "is_active": True,
    },
    {
        "name": "A4",
        "price_increase_centavos": 0,
        "width_in": Decimal("8.27"),
        "height_in": Decimal("11.69"),
        "is_active": False,
    },
)

# (min_coverage, max_coverage, B&W price per page, color price per page)
_DEFAULT_PRICE_BANDS = (
    (Decimal(0), Decimal(5), 400, 700),
    (Decimal(5), Decimal(10), 500, 1000),
    (Decimal(10), Decimal(25), 800, 1500),
    (Decimal(25), Decimal(50), 1200, 2000),
    (Decimal(50), Decimal(75), 1600, 2500),
    (Decimal(75), None, 2000, 3000),
)


def seed_dev_defaults() -> tuple[int, int]:
    papers_created = 0
    prices_created = 0

    with Session(engine) as session:
        existing_names = {
            name.lower()
            for name in session.exec(select(Paper_Sizes.name)).all()
        }
        for paper in _DEFAULT_PAPER_SIZES:
            if paper["name"].lower() in existing_names:
                continue
            session.add(Paper_Sizes(**paper))
            papers_created += 1

        existing_price_count = session.exec(
            select(func.count()).select_from(Print_Prices)
        ).one()
        if existing_price_count == 0:
            for min_cov, max_cov, bw_price, color_price in _DEFAULT_PRICE_BANDS:
                for color_mode, price in (
                    (ColorMode.BLACK_AND_WHITE, bw_price),
                    (ColorMode.COLOR, color_price),
                ):
                    session.add(
                        Print_Prices(
                            color_mode=color_mode,
                            min_coverage=min_cov,
                            max_coverage=max_cov,
                            price_per_page_centavos=price,
                            is_active=True,
                        )
                    )
                    prices_created += 1

        session.commit()

    return papers_created, prices_created
