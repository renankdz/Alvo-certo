import csv
import hashlib
import inspect
import re
import sqlite3
import unicodedata
from pathlib import Path

from domain.entities import LeadIndustria


class CSVLeadRepository:
    """
    Repositório principal de leads.

    O nome foi mantido como CSVLeadRepository para não quebrar os imports atuais.
    Internamente, a persistência principal agora é SQLite.
    """

    def __init__(
        self,
        caminho_csv: str = "data/leads_prospectados.csv",
        caminho_db: str = "data/alvo_certo.db",
    ):
        self.caminho_csv = Path(caminho_csv)
        self.caminho_db = Path(caminho_db)
        self.caminho_db.parent.mkdir(parents=True, exist_ok=True)

        self._inicializar_banco()
        self._migrar_csv_legado_se_necessario()

    def salvar_leads(self, leads: list[LeadIndustria]) -> None:
        for lead in self._filtrar_leads_validos(leads):
            self._upsert_lead(lead)

    def salvar_todos(self, leads: list[LeadIndustria]) -> None:
        with sqlite3.connect(self.caminho_db) as conn:
            conn.execute("DELETE FROM leads")

        self.salvar_leads(leads)

    def listar_leads(self) -> list[LeadIndustria]:
        with sqlite3.connect(self.caminho_db) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute(
                """
                SELECT *
                FROM leads
                ORDER BY score_oportunidade DESC, nome_empresa ASC
                """
            )
            linhas = cursor.fetchall()

        leads = []

        for linha in linhas:
            try:
                leads.append(self._linha_para_lead(linha))
            except Exception:
                continue

        return self._filtrar_leads_validos(leads)

    def listar_filtrado(
        self,
        status: str | None = None,
        cidade: str | None = None,
        estado: str | None = None,
        segmento: str | None = None,
        prioridade_minima: float | None = None,
        com_contato: bool | None = None,
        com_cnpj: bool | None = None,
        limite: int = 100,
        offset: int = 0,
    ) -> list[LeadIndustria]:
        leads = self.listar_leads()

        if status:
            leads = [lead for lead in leads if self._normalizar_texto(lead.status) == self._normalizar_texto(status)]

        if cidade:
            leads = [lead for lead in leads if self._normalizar_texto(lead.cidade) == self._normalizar_texto(cidade)]

        if estado:
            leads = [lead for lead in leads if self._normalizar_texto(lead.estado) == self._normalizar_texto(estado)]

        if segmento:
            segmento_normalizado = self._normalizar_texto(segmento)
            leads = [
                lead
                for lead in leads
                if segmento_normalizado in self._normalizar_texto(lead.segmento)
            ]

        if prioridade_minima is not None:
            leads = [
                lead
                for lead in leads
                if float(getattr(lead, "score_oportunidade", 0) or 0) >= prioridade_minima
            ]

        if com_contato is not None:
            leads = [
                lead
                for lead in leads
                if self._lead_tem_contato(lead) is com_contato
            ]

        if com_cnpj is not None:
            leads = [
                lead
                for lead in leads
                if self._texto_valido(getattr(lead, "cnpj", "")) is com_cnpj
            ]

        return leads[max(offset, 0) : max(offset, 0) + max(limite, 1)]

    def obter_por_id(self, lead_id: str) -> LeadIndustria | None:
        return self._buscar_por_id(lead_id)

    def obter_id_publico(self, lead: LeadIndustria) -> str:
        return self._gerar_id_lead(lead)

    def atualizar_status_por_id(self, lead_id: str, novo_status: str) -> bool:
        lead = self._buscar_por_id(lead_id)
        if not lead:
            return False

        lead.status = novo_status
        self._upsert_lead(lead)
        return True

    def atualizar_status(self, nome_empresa: str, novo_status: str) -> bool:
        nome_normalizado = self._normalizar_texto(nome_empresa)
        atualizado = False

        for lead in self.listar_leads():
            if self._normalizar_texto(getattr(lead, "nome_empresa", "")) == nome_normalizado:
                lead.status = novo_status
                self._upsert_lead(lead)
                atualizado = True

        return atualizado

    def atualizar_contatos(
        self,
        nome_empresa: str,
        email: str = "",
        telefone: str = "",
        site: str = "",
    ) -> bool:
        return self.atualizar_dados_enriquecidos(
            nome_empresa=nome_empresa,
            email=email,
            telefone=telefone,
            site=site,
            origem_enriquecimento="Site público",
        )

    def atualizar_dados_enriquecidos(
        self,
        nome_empresa: str,
        cnpj: str = "",
        razao_social: str = "",
        nome_fantasia: str = "",
        telefone: str = "",
        email: str = "",
        site: str = "",
        cnae: str = "",
        porte: str = "",
        situacao_cadastral: str = "",
        origem_enriquecimento: str = "",
        observacoes_comerciais: str = "",
    ) -> bool:
        cnpj_limpo = self._limpar_cnpj(cnpj)
        nome_normalizado = self._normalizar_texto(nome_empresa)
        atualizado = False

        for lead in self.listar_leads():
            mesmo_cnpj = bool(cnpj_limpo and self._limpar_cnpj(getattr(lead, "cnpj", "")) == cnpj_limpo)
            mesmo_nome = self._normalizar_texto(getattr(lead, "nome_empresa", "")) == nome_normalizado

            if not mesmo_cnpj and not mesmo_nome:
                continue

            self._atribuir_se_vazio(lead, "cnpj", cnpj)
            self._atribuir_se_vazio(lead, "razao_social", razao_social)
            self._atribuir_se_vazio(lead, "nome_fantasia", nome_fantasia)
            self._atribuir_se_vazio(lead, "telefone", telefone)
            self._atribuir_se_vazio(lead, "email", email)
            self._atribuir_se_vazio(lead, "site", site)
            self._atribuir_se_vazio(lead, "cnae", cnae)
            self._atribuir_se_vazio(lead, "porte", porte)
            self._atribuir_se_vazio(lead, "situacao_cadastral", situacao_cadastral)

            if origem_enriquecimento and hasattr(lead, "origem_enriquecimento"):
                lead.origem_enriquecimento = origem_enriquecimento

            if observacoes_comerciais and hasattr(lead, "observacoes_comerciais"):
                lead.observacoes_comerciais = observacoes_comerciais

            lead.score_oportunidade = self._recalcular_score_enriquecido(lead)
            lead.probabilidade_fechar = lead.score_oportunidade / 100

            self._upsert_lead(lead)
            atualizado = True

        return atualizado

    def _inicializar_banco(self) -> None:
        with sqlite3.connect(self.caminho_db) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS leads (
                    id TEXT PRIMARY KEY,
                    nome_empresa TEXT NOT NULL,
                    segmento TEXT,
                    cidade TEXT,
                    estado TEXT,
                    latitude REAL,
                    longitude REAL,
                    endereco TEXT,
                    telefone TEXT,
                    email TEXT,
                    site TEXT,
                    cnpj TEXT,
                    razao_social TEXT,
                    nome_fantasia TEXT,
                    cnae TEXT,
                    porte TEXT,
                    situacao_cadastral TEXT,
                    origem_enriquecimento TEXT,
                    observacoes_comerciais TEXT,
                    fonte TEXT,
                    status TEXT,
                    score_oportunidade REAL,
                    probabilidade_fechar REAL,
                    detalhes TEXT,
                    data_prospeccao TEXT
                )
                """
            )

            conn.execute("CREATE INDEX IF NOT EXISTS idx_leads_nome ON leads (nome_empresa)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_leads_cnpj ON leads (cnpj)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_leads_cidade ON leads (cidade)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_leads_segmento ON leads (segmento)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_leads_score ON leads (score_oportunidade)")

    def _migrar_csv_legado_se_necessario(self) -> None:
        if not self.caminho_csv.exists():
            return

        if self._quantidade_leads_no_banco() > 0:
            return

        leads = []

        with open(self.caminho_csv, "r", encoding="utf-8-sig") as arquivo:
            reader = csv.DictReader(arquivo)

            for linha in reader:
                try:
                    lead = self._criar_lead(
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
                        cnpj=linha.get("cnpj", ""),
                        razao_social=linha.get("razao_social", ""),
                        nome_fantasia=linha.get("nome_fantasia", ""),
                        cnae=linha.get("cnae", ""),
                        porte=linha.get("porte", ""),
                        situacao_cadastral=linha.get("situacao_cadastral", ""),
                        origem_enriquecimento=linha.get("origem_enriquecimento", ""),
                        observacoes_comerciais=linha.get("observacoes_comerciais", ""),
                        fonte=linha.get("fonte", "CSV legado"),
                        status=linha.get("status", "Novo"),
                        score_oportunidade=float(linha.get("score_oportunidade") or 0),
                        probabilidade_fechar=float(linha.get("probabilidade_fechar") or 0),
                        detalhes=linha.get("detalhes", ""),
                        data_prospeccao=linha.get("data_prospeccao", ""),
                    )
                    leads.append(lead)
                except Exception:
                    continue

        self.salvar_leads(leads)

    def _quantidade_leads_no_banco(self) -> int:
        with sqlite3.connect(self.caminho_db) as conn:
            cursor = conn.execute("SELECT COUNT(*) FROM leads")
            return int(cursor.fetchone()[0])

    def _upsert_lead(self, lead: LeadIndustria) -> None:
        lead_id = self._gerar_id_lead(lead)
        existente = self._buscar_por_id(lead_id)

        if existente:
            lead = self._mesclar_leads(existente, lead)

        dados = self._lead_para_dict(lead)
        dados["id"] = lead_id

        campos = list(dados.keys())
        colunas = ", ".join(campos)
        placeholders = ", ".join(["?"] * len(campos))

        sql = f"""
            INSERT OR REPLACE INTO leads ({colunas})
            VALUES ({placeholders})
        """

        with sqlite3.connect(self.caminho_db) as conn:
            conn.execute(sql, [dados[campo] for campo in campos])

    def _buscar_por_id(self, lead_id: str) -> LeadIndustria | None:
        with sqlite3.connect(self.caminho_db) as conn:
            conn.row_factory = sqlite3.Row
            cursor = conn.execute("SELECT * FROM leads WHERE id = ?", (lead_id,))
            linha = cursor.fetchone()

        if not linha:
            return None

        return self._linha_para_lead(linha)

    def _linha_para_lead(self, linha: sqlite3.Row) -> LeadIndustria:
        return self._criar_lead(
            nome_empresa=linha["nome_empresa"] or "",
            segmento=linha["segmento"] or "",
            cidade=linha["cidade"] or "",
            estado=linha["estado"] or "",
            latitude=float(linha["latitude"] or 0),
            longitude=float(linha["longitude"] or 0),
            endereco=linha["endereco"] or "",
            telefone=linha["telefone"] or "",
            email=linha["email"] or "",
            site=linha["site"] or "",
            cnpj=linha["cnpj"] or "",
            razao_social=linha["razao_social"] or "",
            nome_fantasia=linha["nome_fantasia"] or "",
            cnae=linha["cnae"] or "",
            porte=linha["porte"] or "",
            situacao_cadastral=linha["situacao_cadastral"] or "",
            origem_enriquecimento=linha["origem_enriquecimento"] or "",
            observacoes_comerciais=linha["observacoes_comerciais"] or "",
            fonte=linha["fonte"] or "SQLite",
            status=linha["status"] or "Novo",
            score_oportunidade=float(linha["score_oportunidade"] or 0),
            probabilidade_fechar=float(linha["probabilidade_fechar"] or 0),
            detalhes=linha["detalhes"] or "",
            data_prospeccao=linha["data_prospeccao"] or "",
        )

    def _criar_lead(self, **kwargs) -> LeadIndustria:
        parametros = inspect.signature(LeadIndustria).parameters
        dados_validos = {
            chave: valor
            for chave, valor in kwargs.items()
            if chave in parametros
        }
        return LeadIndustria(**dados_validos)

    def _lead_para_dict(self, lead: LeadIndustria) -> dict:
        return {
            "nome_empresa": getattr(lead, "nome_empresa", ""),
            "segmento": getattr(lead, "segmento", ""),
            "cidade": getattr(lead, "cidade", ""),
            "estado": getattr(lead, "estado", ""),
            "latitude": float(getattr(lead, "latitude", 0) or 0),
            "longitude": float(getattr(lead, "longitude", 0) or 0),
            "endereco": getattr(lead, "endereco", ""),
            "telefone": getattr(lead, "telefone", ""),
            "email": getattr(lead, "email", ""),
            "site": getattr(lead, "site", ""),
            "cnpj": getattr(lead, "cnpj", ""),
            "razao_social": getattr(lead, "razao_social", ""),
            "nome_fantasia": getattr(lead, "nome_fantasia", ""),
            "cnae": getattr(lead, "cnae", ""),
            "porte": getattr(lead, "porte", ""),
            "situacao_cadastral": getattr(lead, "situacao_cadastral", ""),
            "origem_enriquecimento": getattr(lead, "origem_enriquecimento", ""),
            "observacoes_comerciais": getattr(lead, "observacoes_comerciais", ""),
            "fonte": getattr(lead, "fonte", ""),
            "status": getattr(lead, "status", "Novo"),
            "score_oportunidade": float(getattr(lead, "score_oportunidade", 0) or 0),
            "probabilidade_fechar": float(getattr(lead, "probabilidade_fechar", 0) or 0),
            "detalhes": getattr(lead, "detalhes", ""),
            "data_prospeccao": getattr(lead, "data_prospeccao", ""),
        }

    def _gerar_id_lead(self, lead: LeadIndustria) -> str:
        cnpj_limpo = self._limpar_cnpj(getattr(lead, "cnpj", ""))

        if cnpj_limpo:
            chave = f"CNPJ:{cnpj_limpo}"
        else:
            chave = (
                f"NOME:{self._normalizar_texto(getattr(lead, 'nome_empresa', ''))}|"
                f"CIDADE:{self._normalizar_texto(getattr(lead, 'cidade', ''))}|"
                f"ESTADO:{self._normalizar_texto(getattr(lead, 'estado', ''))}|"
                f"LAT:{round(float(getattr(lead, 'latitude', 0) or 0), 5)}|"
                f"LON:{round(float(getattr(lead, 'longitude', 0) or 0), 5)}"
            )

        return hashlib.sha1(chave.encode("utf-8")).hexdigest()

    def _mesclar_leads(
        self,
        lead_a: LeadIndustria,
        lead_b: LeadIndustria,
    ) -> LeadIndustria:
        base = lead_a

        campos = [
            "segmento",
            "cidade",
            "estado",
            "endereco",
            "telefone",
            "email",
            "site",
            "cnpj",
            "razao_social",
            "nome_fantasia",
            "cnae",
            "porte",
            "situacao_cadastral",
            "origem_enriquecimento",
            "observacoes_comerciais",
            "fonte",
            "status",
            "detalhes",
            "data_prospeccao",
        ]

        for campo in campos:
            if not hasattr(base, campo) or not hasattr(lead_b, campo):
                continue

            valor_atual = getattr(base, campo)
            valor_novo = getattr(lead_b, campo)

            if not self._texto_valido(valor_atual) and self._texto_valido(valor_novo):
                setattr(base, campo, valor_novo)

        if float(getattr(base, "latitude", 0) or 0) == 0 and float(getattr(lead_b, "latitude", 0) or 0) != 0:
            base.latitude = lead_b.latitude

        if float(getattr(base, "longitude", 0) or 0) == 0 and float(getattr(lead_b, "longitude", 0) or 0) != 0:
            base.longitude = lead_b.longitude

        base.score_oportunidade = max(
            float(getattr(base, "score_oportunidade", 0) or 0),
            float(getattr(lead_b, "score_oportunidade", 0) or 0),
            self._recalcular_score_enriquecido(base),
        )
        base.probabilidade_fechar = base.score_oportunidade / 100

        return base

    def _recalcular_score_enriquecido(self, lead: LeadIndustria) -> float:
        score = max(float(getattr(lead, "score_oportunidade", 0) or 0), 35.0)

        if getattr(lead, "cnpj", ""):
            score += 10

        if getattr(lead, "email", ""):
            score += 18

        if getattr(lead, "telefone", ""):
            score += 12

        if getattr(lead, "site", ""):
            score += 10

        if getattr(lead, "cnae", ""):
            score += 5

        if getattr(lead, "porte", ""):
            score += 5

        if str(getattr(lead, "situacao_cadastral", "")).upper() == "ATIVA":
            score += 5

        return min(score, 100.0)

    def _filtrar_leads_validos(self, leads: list[LeadIndustria]) -> list[LeadIndustria]:
        validos = []

        for lead in leads:
            if not self._texto_valido(getattr(lead, "nome_empresa", "")):
                continue

            if float(getattr(lead, "score_oportunidade", 0) or 0) <= 0:
                continue

            validos.append(lead)

        return validos

    def _atribuir_se_vazio(self, lead: LeadIndustria, campo: str, valor: str) -> None:
        if not valor:
            return

        if not hasattr(lead, campo):
            return

        if not self._texto_valido(getattr(lead, campo)):
            setattr(lead, campo, valor)

    def _normalizar_texto(self, texto: str) -> str:
        texto = str(texto or "").strip().upper()
        texto = unicodedata.normalize("NFKD", texto)
        texto = texto.encode("ascii", errors="ignore").decode("utf-8")
        texto = re.sub(r"[^A-Z0-9 ]", " ", texto)
        texto = re.sub(r"\s+", " ", texto)
        return texto.strip()

    def _limpar_cnpj(self, cnpj: str) -> str:
        return re.sub(r"\D", "", str(cnpj or ""))

    def _texto_valido(self, valor) -> bool:
        if valor is None:
            return False

        texto = str(valor).strip()

        if not texto:
            return False

        return texto.lower() not in {"nan", "none", "null", "0"}

    def _lead_tem_contato(self, lead: LeadIndustria) -> bool:
        return any(
            self._texto_valido(getattr(lead, campo, ""))
            for campo in ("email", "telefone", "site")
        )
