from enum import Enum


class UserRole(str, Enum):
    GUEST = "GUEST"
    USER = "USER"
    ADMIN = "ADMIN"


class TransactionType(str, Enum):
    TOPUP = "TOPUP"
    PRINT_PAYMENT = "PRINT_PAYMENT"
    REFUND = "REFUND"
    ADJUSTMENT = "ADJUSTMENT"


class PaymentStatus(str, Enum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    PAID = "PAID"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
    EXPIRED = "EXPIRED"


class PaymentProvider(str, Enum):
    PAYMONGO = "PAYMONGO"


class FileType(str, Enum):
    DOCUMENT = "DOCUMENT"
    IMAGE = "IMAGE"
    ID_PHOTO = "ID_PHOTO"


class ColorMode(str, Enum):
    BLACK_AND_WHITE = "BLACK_AND_WHITE"
    COLOR = "COLOR"


class FileStatus(str, Enum):
    AVAILABLE = "AVAILABLE"
    DELETED = "DELETED"


class PrintRequestStatus(str, Enum):
    DRAFT = "DRAFT"
    READY = "READY"
    PRINTING = "PRINTING"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"


class PrintJobStatus(str, Enum):
    QUEUED = "QUEUED"
    PRINTING = "PRINTING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class PrinterStatus(str, Enum):
    ONLINE = "ONLINE"
    OFFLINE = "OFFLINE"
    ERROR = "ERROR"
    DISABLED = "DISABLED"


class PrinterLogLevel(str, Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"
