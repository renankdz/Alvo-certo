from datetime import datetime, timedelta
from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    DateTime,
    ForeignKey,
    Text,
    Numeric,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class Role(Base):
    """User roles/profiles with permissions."""

    __tablename__ = "roles"

    id = Column(Integer, primary_key=True)
    name = Column(String(50), nullable=False, unique=True, index=True)
    description = Column(String(255), nullable=True)
    permissions = Column(Text, nullable=True)  # JSON: ["export:csv", "leads:view", etc]
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    users = relationship("User", back_populates="role_obj")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=False, unique=True, index=True)
    password_hash = Column(String(255), nullable=False)
    role_id = Column(Integer, ForeignKey("roles.id"), nullable=True)
    is_active = Column(Boolean, nullable=False, default=True)
    mfa_enabled = Column(Boolean, nullable=False, default=False)
    mfa_secret = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_login_at = Column(DateTime, nullable=True)
    password_updated_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    role_obj = relationship("Role", back_populates="users")
    leads = relationship("Lead", back_populates="owner")
    refresh_tokens = relationship(
        "RefreshToken", back_populates="user", cascade="all, delete-orphan"
    )
    login_attempts = relationship(
        "LoginAttempt", back_populates="user", cascade="all, delete-orphan"
    )


class RefreshToken(Base):
    """Refresh tokens for extending sessions without re-authenticating."""

    __tablename__ = "refresh_tokens"

    id = Column(Integer, primary_key=True)
    user_id = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    token_hash = Column(String(255), nullable=False, unique=True, index=True)
    expires_at = Column(DateTime, nullable=False)
    revoked_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    ip_address = Column(String(50), nullable=True)
    user_agent = Column(String(512), nullable=True)

    user = relationship("User", back_populates="refresh_tokens")


class LoginAttempt(Base):
    """Track login attempts for rate limiting and security."""

    __tablename__ = "login_attempts"

    id = Column(Integer, primary_key=True)
    email = Column(String(255), nullable=False, index=True)
    success = Column(Boolean, nullable=False, default=False)
    ip_address = Column(String(50), nullable=True)
    user_agent = Column(String(512), nullable=True)
    failure_reason = Column(String(255), nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="login_attempts")


class Company(Base):
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True)
    cnpj = Column(String(20), nullable=False, index=True, unique=True)
    razao_social = Column(String(512), nullable=False)
    nome_fantasia = Column(String(512), nullable=True)
    cnae_principal = Column(String(50), nullable=True)
    porte = Column(String(50), nullable=True)
    situacao_cadastral = Column(String(100), nullable=True)
    municipio = Column(String(200), nullable=True)
    uf = Column(String(4), nullable=True)
    endereco = Column(Text, nullable=True)
    telefone_receita = Column(String(50), nullable=True)
    source = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    leads = relationship("Lead", back_populates="company")


class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True)
    company_id = Column(
        Integer, ForeignKey("companies.id", ondelete="CASCADE"), nullable=True
    )
    segmento = Column(String(200), nullable=True)
    score_final = Column(Numeric(5, 2), nullable=True)
    prioridade = Column(String(50), nullable=True)
    qualidade_contato = Column(String(50), nullable=True)
    status = Column(String(50), nullable=False, default="novo")
    owner_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    company = relationship("Company", back_populates="leads")
    owner = relationship("User", back_populates="leads")
    contacts = relationship(
        "LeadContact", back_populates="lead", cascade="all, delete-orphan"
    )
    events = relationship(
        "LeadEvent", back_populates="lead", cascade="all, delete-orphan"
    )


class LeadContact(Base):
    __tablename__ = "lead_contacts"

    id = Column(Integer, primary_key=True)
    lead_id = Column(
        Integer, ForeignKey("leads.id", ondelete="CASCADE"), nullable=False
    )
    tipo = Column(String(50), nullable=False)
    valor = Column(String(512), nullable=False)
    fonte = Column(String(100), nullable=True)
    validado = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    lead = relationship("Lead", back_populates="contacts")


class LeadEvent(Base):
    __tablename__ = "lead_events"

    id = Column(Integer, primary_key=True)
    lead_id = Column(
        Integer, ForeignKey("leads.id", ondelete="CASCADE"), nullable=False
    )
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    event_type = Column(String(100), nullable=False)
    old_value = Column(Text, nullable=True)
    new_value = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    lead = relationship("Lead", back_populates="events")


class StrategicAccount(Base):
    __tablename__ = "strategic_accounts"

    id = Column(Integer, primary_key=True)
    nome = Column(String(512), nullable=False)
    grupo = Column(String(200), nullable=True)
    cidade = Column(String(200), nullable=True)
    uf = Column(String(4), nullable=True)
    tipo_unidade = Column(String(100), nullable=True)
    potencial_logistico = Column(String(50), nullable=True)


class ExportAudit(Base):
    __tablename__ = "export_audit"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    resource = Column(String(100), nullable=False)
    filters = Column(Text, nullable=True)
    file_path = Column(String(1024), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
