import sys
from pathlib import Path


RAIZ_PROJETO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ_PROJETO))

from domain.entities import LeadIndustria  # noqa: E402


def main() -> None:
    lead = LeadIndustria(
        nome_empresa="Empresa Teste",
        segmento="Indústrias",
        cidade="Betim",
        estado="Minas Gerais",
        latitude=-19.9,
        longitude=-44.1,
        endereco="Rua Teste",
        telefone="11999999999",
        email="comercial@teste.com.br",
        site="https://teste.com.br",
        fonte="OpenStreetMap",
        status="Novo",
        score_oportunidade=75,
        probabilidade_fechar=60,
        detalhes="Teste",
        cnpj="00000000000191",
        razao_social="EMPRESA TESTE LTDA",
        nome_fantasia="Empresa Teste",
        cnae="4930202",
        porte="Grande",
        situacao_cadastral="ATIVA",
        origem_enriquecimento="Brasil.IO",
        observacoes_comerciais="Teste de contrato da entidade",
    )

    print("Lead criado com sucesso.")
    print("Nome:", lead.nome_empresa)
    print("Fonte:", lead.fonte)
    print("Score oportunidade:", lead.score_oportunidade)
    print("CNPJ:", lead.cnpj)


if __name__ == "__main__":
    main()
