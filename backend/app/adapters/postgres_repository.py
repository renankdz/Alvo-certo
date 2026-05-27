from typing import Optional

from ..db import get_engine, get_session_factory
from ..models import User, Company, Lead, LeadContact, LeadEvent, ExportAudit
import csv
from pathlib import Path
from datetime import datetime


EXPORT_DIR = Path(__file__).resolve().parents[2] / "data" / "exports"
EXPORT_DIR.mkdir(parents=True, exist_ok=True)


class PostgreSQLRepository:
    def __init__(self, engine=None):
        self.engine = engine or get_engine()
        self.Session = get_session_factory(self.engine)

    def create_user(
        self,
        name: str,
        email: str,
        password_hash: str,
        role_id: Optional[int] = None,
    ) -> User:
        with self.Session() as session:
            user = User(
                name=name,
                email=email,
                password_hash=password_hash,
                role_id=role_id,
            )
            session.add(user)
            session.commit()
            session.refresh(user)
            return user

    def get_user_by_email(self, email: str) -> Optional[User]:
        with self.Session() as session:
            return session.query(User).filter(User.email == email).one_or_none()

    def create_company(self, **kwargs) -> Company:
        with self.Session() as session:
            company = Company(**kwargs)
            session.add(company)
            session.commit()
            session.refresh(company)
            return company

    def get_company_by_cnpj(self, cnpj: str) -> Optional[Company]:
        with self.Session() as session:
            return session.query(Company).filter(Company.cnpj == cnpj).one_or_none()

    def create_lead(
        self,
        company_id: Optional[int] = None,
        owner_user_id: Optional[int] = None,
        **kwargs,
    ) -> Lead:
        with self.Session() as session:
            lead = Lead(company_id=company_id, owner_user_id=owner_user_id, **kwargs)
            session.add(lead)
            session.commit()
            session.refresh(lead)
            return lead

    def add_contact(
        self,
        lead_id: int,
        tipo: str,
        valor: str,
        fonte: Optional[str] = None,
        validado: bool = False,
    ) -> LeadContact:
        with self.Session() as session:
            contact = LeadContact(
                lead_id=lead_id, tipo=tipo, valor=valor, fonte=fonte, validado=validado
            )
            session.add(contact)
            session.commit()
            session.refresh(contact)
            return contact

    def add_event(
        self,
        lead_id: int,
        user_id: Optional[int],
        event_type: str,
        old_value: Optional[str],
        new_value: Optional[str],
    ):
        with self.Session() as session:
            event = LeadEvent(
                lead_id=lead_id,
                user_id=user_id,
                event_type=event_type,
                old_value=old_value,
                new_value=new_value,
            )
            session.add(event)
            session.commit()
            session.refresh(event)
            return event

    def record_export(
        self,
        user_id: Optional[int],
        resource: str,
        filters: Optional[str],
        file_path: Optional[str] = None,
    ) -> ExportAudit:
        with self.Session() as session:
            audit = ExportAudit(
                user_id=user_id,
                resource=resource,
                filters=filters or "",
                file_path=file_path,
            )
            session.add(audit)
            session.commit()
            session.refresh(audit)
            return audit

    def query_leads_for_export(self, filters: dict) -> list[Lead]:
        # Basic filter implementation: supports filtering by status and cidade
        with self.Session() as session:
            q = session.query(Lead).join(Company, isouter=True)
            status = filters.get("status")
            cidade = filters.get("cidade")
            if status:
                q = q.filter(Lead.status == status)
            if cidade:
                q = q.filter(Lead.company.has(Company.municipio == cidade))
            return q.all()

    def export_leads_csv(self, user_id: Optional[int], filters: dict) -> str:
        leads = self.query_leads_for_export(filters)
        timestamp = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")
        filename = f"leads_export_{timestamp}.csv"
        file_path = EXPORT_DIR / filename

        with file_path.open("w", newline="", encoding="utf-8") as csvfile:
            writer = csv.writer(csvfile)
            writer.writerow(
                [
                    "id",
                    "company_id",
                    "segmento",
                    "score_final",
                    "prioridade",
                    "qualidade_contato",
                    "status",
                    "owner_user_id",
                    "created_at",
                ]
            )
            for lead in leads:
                writer.writerow(
                    [
                        lead.id,
                        lead.company_id,
                        lead.segmento,
                        float(lead.score_final) if lead.score_final is not None else "",
                        lead.prioridade,
                        lead.qualidade_contato,
                        lead.status,
                        lead.owner_user_id,
                        lead.created_at.isoformat() if lead.created_at else "",
                    ]
                )

        self.record_export(
            user_id=user_id,
            resource="leads",
            filters=str(filters),
            file_path=str(file_path),
        )
        return str(file_path)
