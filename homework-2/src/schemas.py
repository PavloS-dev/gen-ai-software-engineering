from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class Category(str, Enum):
    account_access = "account_access"
    technical_issue = "technical_issue"
    billing_question = "billing_question"
    feature_request = "feature_request"
    bug_report = "bug_report"
    other = "other"


class Priority(str, Enum):
    urgent = "urgent"
    high = "high"
    medium = "medium"
    low = "low"


class Status(str, Enum):
    new = "new"
    in_progress = "in_progress"
    waiting_customer = "waiting_customer"
    resolved = "resolved"
    closed = "closed"


class Source(str, Enum):
    web_form = "web_form"
    email = "email"
    api = "api"
    chat = "chat"
    phone = "phone"


class DeviceType(str, Enum):
    desktop = "desktop"
    mobile = "mobile"
    tablet = "tablet"


class TicketMetadata(BaseModel):
    source: Optional[Source] = None
    browser: Optional[str] = None
    device_type: Optional[DeviceType] = None


class TicketBase(BaseModel):
    customer_id: str = Field(min_length=1, max_length=120)
    customer_email: EmailStr
    customer_name: str = Field(min_length=1, max_length=255)
    subject: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=10, max_length=2000)
    category: Optional[Category] = None
    priority: Optional[Priority] = None
    status: Status = Status.new
    assigned_to: Optional[str] = None
    tags: List[str] = Field(default_factory=list)
    metadata: Optional[TicketMetadata] = None


class TicketCreate(TicketBase):
    pass


class TicketUpdate(BaseModel):
    customer_id: Optional[str] = Field(default=None, min_length=1, max_length=120)
    customer_email: Optional[EmailStr] = None
    customer_name: Optional[str] = Field(default=None, min_length=1, max_length=255)
    subject: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = Field(default=None, min_length=10, max_length=2000)
    category: Optional[Category] = None
    priority: Optional[Priority] = None
    status: Optional[Status] = None
    assigned_to: Optional[str] = None
    tags: Optional[List[str]] = None
    metadata: Optional[TicketMetadata] = None


class TicketResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    customer_id: str
    customer_email: str
    customer_name: str
    subject: str
    description: str
    category: Category
    priority: Priority
    status: Status
    created_at: datetime
    updated_at: datetime
    resolved_at: Optional[datetime] = None
    assigned_to: Optional[str] = None
    tags: List[str]
    metadata: TicketMetadata
    classification_confidence: Optional[float] = None
    classification_reasoning: Optional[str] = None
    classification_keywords: Optional[List[str]] = None
    classification_source: Optional[str] = None


class ClassificationResult(BaseModel):
    category: Category
    priority: Priority
    confidence: float
    reasoning: str
    keywords_found: List[str]


class BulkImportErrorDetail(BaseModel):
    index: int
    error: str
    record: Optional[dict] = None


class BulkImportSummary(BaseModel):
    total: int
    successful: int
    failed: int
    errors: List[BulkImportErrorDetail]
    tickets: List[TicketResponse]
