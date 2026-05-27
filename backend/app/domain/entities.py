"""Domain entities for B2B prospecting."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import StrEnum

from backend.app.domain.value_objects import Address, Cnpj, GeoPoint


class CompanyStatus(StrEnum):
    ACTIVE = "ativa"
    INACTIVE = "inativa"
    UNKNOWN = "desconhecida"


class LeadStatus(StrEnum):
    NEW = "Novo"
    VALIDATED = "Validado"
    CONTACT_FOUND = "Contato encontrado"
    EMAIL_SENT = "E-mail enviado"
    NEGOTIATION = "Em negociacao"
    QUOTE_SENT = "Cotacao enviada"
    WON = "Fechado"
    LOST = "Perdido"


class LeadPriority(StrEnum):
    HIGH = "Alta"
    MEDIUM = "Media"
    LOW = "Baixa"
    DISCARD = "Descartar"


class ContactType(StrEnum):
    EMAIL = "email"
    PHONE = "telefone"
    WEBSITE = "website"


@dataclass
class Company:
    """Registered company independent from a sales opportunity."""

    cnpj: Cnpj
    legal_name: str
    trade_name: str = ""
    main_cnae: str = ""
    size: str = ""
    registration_status: CompanyStatus = CompanyStatus.UNKNOWN
    address: Address = field(default_factory=Address)
    phone_from_registry: str = ""
    source: str = ""
    raw_source_id: str = ""

    @property
    def display_name(self) -> str:
        return self.trade_name or self.legal_name


@dataclass
class LeadScore:
    """Deterministic score with explanatory reasons."""

    value: int
    priority: LeadPriority
    reasons: list[str] = field(default_factory=list)
    penalties: list[str] = field(default_factory=list)


@dataclass
class LeadContact:
    """Public contact attached to a lead."""

    type: ContactType
    value: str
    source: str = ""
    validated: bool = False


@dataclass
class LeadEvent:
    """Auditable event in the lead lifecycle."""

    event_type: str
    old_value: str = ""
    new_value: str = ""
    user_id: int | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class Lead:
    """Sales opportunity generated from a company."""

    company: Company
    segment: str = ""
    status: LeadStatus = LeadStatus.NEW
    owner_user_id: int | None = None
    score: LeadScore | None = None
    contacts: list[LeadContact] = field(default_factory=list)
    events: list[LeadEvent] = field(default_factory=list)
    geo_point: GeoPoint = field(default_factory=GeoPoint)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def has_contact(self) -> bool:
        return bool(self.contacts or self.company.phone_from_registry)

    @property
    def primary_phone(self) -> str:
        for contact in self.contacts:
            if contact.type == ContactType.PHONE:
                return contact.value
        return self.company.phone_from_registry

    @property
    def primary_email(self) -> str:
        for contact in self.contacts:
            if contact.type == ContactType.EMAIL:
                return contact.value
        return ""

    @property
    def website(self) -> str:
        for contact in self.contacts:
            if contact.type == ContactType.WEBSITE:
                return contact.value
        return ""


@dataclass(frozen=True)
class ProspectingFilters:
    """Filters used to query company providers."""

    uf: str
    municipio: str = ""
    termo: str = ""
    cnaes: tuple[str, ...] = ()
    limite: int = 50
    somente_ativas: bool = True
    score_minimo: int = 40
