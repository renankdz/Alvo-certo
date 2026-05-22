import csv
from pathlib import Path

from domain.entities import LeadIndustria


class CSVLeadRepository:
    def __init__(self, caminho_csv: str = "data/leads_prospectados.csv"):
        self.caminho_csv = Path(caminho_csv)
        self.caminho_csv.parent.mkdir(parents=True, exist_ok=True)

    def salvar_leads(self, leads: list[LeadIndustria]) -> None:
        leads_existentes = self._filtrar_leads_validos(self.listar_leads())
        todos = leads_existentes + leads
        leads_unicos = self._remover_duplicados_preservando_mais_completo(todos)

        self.salvar_todos(leads_unicos)

    def salvar_todos(self, leads: list[LeadIndustria]) -> None:
        campos = [
            "nome_empresa",
            "segmento",
            "cidade",
            "estado",
            "latitude",
            "longitude",
            "endereco",
            "telefone",
            "email",
            "site",
            "fonte",
            "status",
            "score_oportunidade",
            "probabilidade_fechar",
            "detalhes",
            "data_prospeccao",
        ]

        with open(self.caminho_csv, "w", newline="", encoding="utf-8-sig") as arquivo:
            writer = csv.DictWriter(arquivo, fieldnames=campos)
            writer.writeheader()

            for lead in leads:
                writer.writerow(
                    {
                        "nome_empresa": lead.nome_empresa,
                        "segmento": lead.segmento,
                        "cidade": lead.cidade,
                        "estado": lead.estado,
                        "latitude": lead.latitude,
                        "longitude": lead.longitude,
                        "endereco": lead.endereco,
                        "telefone": lead.telefone,
                        "email": lead.email,
                        "site": lead.site,
                        "fonte": lead.fonte,
                        "status": lead.status,
                        "score_oportunidade": lead.score_oportunidade,
                        "probabilidade_fechar": lead.probabilidade_fechar,
                        "detalhes": lead.detalhes,
                        "data_prospeccao": lead.data_prospeccao,
                    }
                )

    def listar_leads(self) -> list[LeadIndustria]:
        if not self.caminho_csv.exists():
            return []

        leads = []

        with open(self.caminho_csv, "r", encoding="utf-8-sig") as arquivo:
            reader = csv.DictReader(arquivo)

            for linha in reader:
                try:
                    lead = LeadIndustria(
                        nome_empresa=linha.get("nome_empresa", ""),
                        segmento=linha.get("segmento", ""),
                        cidade=linha.get("cidade", ""),
                        estado=linha.get("estado", ""),
                        latitude=float(linha.get("latitude") or 0),
                        longitude=float(linha.get("longitude") or 0),
                        endereco=linha.get("endereco", ""),
                        telefone=linha.get("telefone", ""),
                        email=linha.get("email", ""),
                        site=linha.get("site", ""),
                        fonte=linha.get("fonte", "CSV"),
                        status=linha.get("status", "Novo"),
                        score_oportunidade=float(
                            linha.get("score_oportunidade") or 0
                        ),
                        probabilidade_fechar=float(
                            linha.get("probabilidade_fechar") or 0
                        ),
                        detalhes=linha.get("detalhes", ""),
                        data_prospeccao=linha.get("data_prospeccao", ""),
                    )

                    leads.append(lead)

                except Exception:
                    continue

        return self._filtrar_leads_validos(leads)

    def atualizar_status(self, nome_empresa: str, novo_status: str) -> bool:
        leads = self.listar_leads()
        atualizado = False

        for lead in leads:
            if lead.nome_empresa.strip().upper() == nome_empresa.strip().upper():
                lead.status = novo_status
                atualizado = True

        if atualizado:
            self.salvar_todos(leads)

        return atualizado

    def atualizar_contatos(
        self,
        nome_empresa: str,
        email: str = "",
        telefone: str = "",
        site: str = "",
    ) -> bool:
        leads = self.listar_leads()
        atualizado = False

        for lead in leads:
            if lead.nome_empresa.strip().upper() == nome_empresa.strip().upper():
                if email and not lead.email:
                    lead.email = email

                if telefone and not lead.telefone:
                    lead.telefone = telefone

                if site and not lead.site:
                    lead.site = site

                lead.score_oportunidade = self._recalcular_score_contato(lead)
                lead.probabilidade_fechar = lead.score_oportunidade / 100
                atualizado = True

        if atualizado:
            self.salvar_todos(leads)

        return atualizado

    def _recalcular_score_contato(self, lead: LeadIndustria) -> float:
        score = max(float(lead.score_oportunidade or 0), 35.0)

        if lead.email:
            score += 18

        if lead.telefone:
            score += 12

        if lead.site:
            score += 10

        return min(score, 100.0)

    def _filtrar_leads_validos(
        self,
        leads: list[LeadIndustria],
    ) -> list[LeadIndustria]:
        validos = []

        for lead in leads:
            if not lead.nome_empresa:
                continue

            if not lead.cidade:
                continue

            if lead.score_oportunidade <= 0:
                continue

            validos.append(lead)

        return validos

    def _remover_duplicados_preservando_mais_completo(
        self,
        leads: list[LeadIndustria],
    ) -> list[LeadIndustria]:
        por_chave = {}

        for lead in leads:
            chave = (
                lead.nome_empresa.upper().strip(),
                round(lead.latitude, 5),
                round(lead.longitude, 5),
            )

            atual = por_chave.get(chave)

            if atual is None:
                por_chave[chave] = lead
                continue

            por_chave[chave] = self._escolher_lead_mais_completo(atual, lead)

        return list(por_chave.values())

    def _escolher_lead_mais_completo(
        self,
        lead_a: LeadIndustria,
        lead_b: LeadIndustria,
    ) -> LeadIndustria:
        score_a = self._score_completude(lead_a)
        score_b = self._score_completude(lead_b)

        return lead_b if score_b > score_a else lead_a

    def _score_completude(self, lead: LeadIndustria) -> int:
        score = 0

        campos = [
            lead.nome_empresa,
            lead.segmento,
            lead.cidade,
            lead.estado,
            lead.endereco,
            lead.telefone,
            lead.email,
            lead.site,
        ]

        for campo in campos:
            if str(campo).strip():
                score += 1

        return score