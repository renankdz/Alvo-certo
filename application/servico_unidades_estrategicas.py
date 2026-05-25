import csv
from pathlib import Path

from adapters.csv_lead_repository import CSVLeadRepository
from domain.entities import LeadIndustria


class ServicoUnidadesEstrategicas:
    def __init__(
        self,
        caminho_unidades: str = "data/unidades_estrategicas.csv",
        lead_repository: CSVLeadRepository | None = None,
    ):
        self.caminho_unidades = Path(caminho_unidades)
        self.lead_repository = lead_repository or CSVLeadRepository()

    def processar_unidades_estrategicas(self) -> dict:
        unidades = self._carregar_unidades()

        leads_estrategicos = [
            self._criar_lead_estrategico(unidade)
            for unidade in unidades
        ]

        leads_estrategicos = self._remover_duplicados(leads_estrategicos)
        self.lead_repository.salvar_leads(leads_estrategicos)

        return {
            "unidades_base": len(unidades),
            "leads_salvos": len(leads_estrategicos),
            "criadas_manualmente": len(leads_estrategicos),
        }

    def _carregar_unidades(self) -> list[dict]:
        if not self.caminho_unidades.exists():
            raise FileNotFoundError(
                f"Arquivo não encontrado: {self.caminho_unidades}"
            )

        unidades = []

        with open(self.caminho_unidades, "r", encoding="utf-8-sig") as arquivo:
            reader = csv.DictReader(arquivo)

            for linha in reader:
                empresa_mae = str(linha.get("empresa_mae", "")).strip()
                nome_unidade = str(linha.get("nome_unidade", "")).strip()
                cidade = str(linha.get("cidade", "")).strip()
                estado = str(linha.get("estado", "")).strip()

                if not empresa_mae or not nome_unidade or not cidade or not estado:
                    continue

                unidades.append(
                    {
                        "empresa_mae": empresa_mae,
                        "tipo_unidade": str(linha.get("tipo_unidade", "")).strip(),
                        "nome_unidade": nome_unidade,
                        "cidade": cidade,
                        "estado": estado,
                        "regional": str(linha.get("regional", "")).strip(),
                        "segmento": str(linha.get("segmento", "")).strip(),
                        "frete_alvo": str(linha.get("frete_alvo", "")).strip(),
                        "potencial_logistico": str(
                            linha.get("potencial_logistico", "")
                        ).strip(),
                        "dificuldade_acesso": str(
                            linha.get("dificuldade_acesso", "")
                        ).strip(),
                        "observacoes": str(linha.get("observacoes", "")).strip(),
                    }
                )

        return unidades

    def _criar_lead_estrategico(self, unidade: dict) -> LeadIndustria:
        score = self._calcular_score_estrategico(unidade)
        detalhes = self._montar_detalhes(unidade)

        return LeadIndustria(
            nome_empresa=f"{unidade['empresa_mae']} - {unidade['nome_unidade']}",
            segmento=self._montar_segmento(unidade),
            cidade=unidade["cidade"].upper().strip(),
            estado=unidade["estado"].upper().strip(),
            latitude=0.0,
            longitude=0.0,
            endereco="",
            telefone="",
            email="",
            site="",
            fonte="Conta Estratégica / Cadastro Direcionado",
            status="Novo",
            score_oportunidade=score,
            probabilidade_fechar=score / 100,
            detalhes=detalhes,
        )

    def _montar_segmento(self, unidade: dict) -> str:
        tipo = unidade.get("tipo_unidade", "").strip()
        segmento = unidade.get("segmento", "").strip()

        if tipo and segmento:
            return f"Conta estratégica - {segmento} / {tipo}"

        if segmento:
            return f"Conta estratégica - {segmento}"

        return "Conta estratégica"

    def _montar_detalhes(self, unidade: dict) -> str:
        partes = [
            f"Empresa mãe: {unidade.get('empresa_mae', '')}",
            f"Unidade: {unidade.get('nome_unidade', '')}",
            f"Tipo: {unidade.get('tipo_unidade', '')}",
            f"Regional: {unidade.get('regional', '')}",
            f"Frete alvo: {unidade.get('frete_alvo', '')}",
            f"Potencial logístico: {unidade.get('potencial_logistico', '')}",
            f"Dificuldade de acesso: {unidade.get('dificuldade_acesso', '')}",
            f"Observações: {unidade.get('observacoes', '')}",
        ]

        return " | ".join([parte for parte in partes if parte])

    def _calcular_score_estrategico(self, unidade: dict) -> float:
        score = 55.0

        potencial = unidade.get("potencial_logistico", "").upper()
        tipo_unidade = unidade.get("tipo_unidade", "").upper()
        frete_alvo = unidade.get("frete_alvo", "").upper()
        dificuldade = unidade.get("dificuldade_acesso", "").upper()

        if potencial == "ALTO":
            score += 25
        elif potencial in {"MÉDIO", "MEDIO"}:
            score += 12

        if tipo_unidade in {"CERVEJARIA", "FÁBRICA", "FABRICA"}:
            score += 12

        if tipo_unidade == "CDD":
            score += 10

        if frete_alvo in {"TRANSFERÊNCIA", "TRANSFERENCIA"}:
            score += 8

        if frete_alvo in {"DISTRIBUIÇÃO URBANA", "DISTRIBUICAO URBANA"}:
            score += 6

        if dificuldade == "ALTA":
            score -= 8
        elif dificuldade in {"MÉDIA", "MEDIA"}:
            score -= 4

        return max(0.0, min(score, 100.0))

    def _remover_duplicados(
        self,
        leads: list[LeadIndustria],
    ) -> list[LeadIndustria]:
        vistos = set()
        unicos = []

        for lead in leads:
            chave = (
                lead.nome_empresa.upper().strip(),
                lead.cidade.upper().strip(),
                lead.estado.upper().strip(),
            )

            if chave in vistos:
                continue

            vistos.add(chave)
            unicos.append(lead)

        return unicos