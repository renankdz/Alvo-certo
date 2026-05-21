# scripts/prospectar_automatico.py

import csv
import os
import sys
import time
from datetime import datetime
from pathlib import Path


# Permite importar application/, adapters/ e domain/ mesmo rodando dentro de scripts/
RAIZ_PROJETO = Path(__file__).resolve().parents[1]
sys.path.append(str(RAIZ_PROJETO))

from application.servico_prospeccao import ServicoProspeccao  # noqa: E402


CIDADES_PARA_PROSPECTAR = [
    "Contagem, Minas Gerais, Brasil",
    "Betim, Minas Gerais, Brasil",
    "Belo Horizonte, Minas Gerais, Brasil",
    "Guarulhos, São Paulo, Brasil",
    "Campinas, São Paulo, Brasil",
]


def pegar_campo(objeto, *nomes, padrao=None):
    for nome in nomes:
        if isinstance(objeto, dict) and nome in objeto:
            return objeto[nome]

        if hasattr(objeto, nome):
            return getattr(objeto, nome)

    return padrao


def normalizar_lead(lead, cidade_pesquisada):
    return {
        "cidade_pesquisada": cidade_pesquisada,
        "nome_empresa": pegar_campo(
            lead,
            "nome_empresa",
            "nome",
            "name",
            "empresa",
            padrao="Empresa sem nome",
        ),
        "segmento": pegar_campo(
            lead,
            "segmento",
            "categoria",
            "tipo",
            padrao="Indústria",
        ),
        "latitude": pegar_campo(
            lead,
            "latitude",
            "lat",
            padrao="",
        ),
        "longitude": pegar_campo(
            lead,
            "longitude",
            "lon",
            "lng",
            padrao="",
        ),
        "detalhes": pegar_campo(
            lead,
            "detalhes",
            "display_name",
            "endereco",
            "address",
            padrao="",
        ),
        "probabilidade_fechar": pegar_campo(
            lead,
            "probabilidade_fechar",
            "probabilidade",
            "score",
            padrao=0,
        ),
        "data_prospeccao": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }


def remover_duplicados(leads):
    vistos = set()
    resultado = []

    for lead in leads:
        chave = (
            str(lead["nome_empresa"]).strip().upper(),
            str(lead["latitude"]).strip(),
            str(lead["longitude"]).strip(),
        )

        if chave in vistos:
            continue

        vistos.add(chave)
        resultado.append(lead)

    return resultado


def salvar_csv(leads, caminho_saida):
    if not leads:
        print("⚠️ Nenhum lead para salvar.")
        return

    campos = [
        "cidade_pesquisada",
        "nome_empresa",
        "segmento",
        "latitude",
        "longitude",
        "detalhes",
        "probabilidade_fechar",
        "data_prospeccao",
    ]

    with open(caminho_saida, mode="w", newline="", encoding="utf-8-sig") as arquivo:
        writer = csv.DictWriter(arquivo, fieldnames=campos)
        writer.writeheader()
        writer.writerows(leads)


def main():
    print("🚀 Iniciando prospecção automática...")

    prospector = ServicoProspeccao()
    todos_os_leads = []

    for indice, cidade in enumerate(CIDADES_PARA_PROSPECTAR, start=1):
        print(f"\n[{indice}/{len(CIDADES_PARA_PROSPECTAR)}] Pesquisando: {cidade}")

        try:
            leads = prospector.executar_prospeccao(cidade)

            if not leads:
                print("⚠️ Nenhum lead encontrado.")
            else:
                leads_normalizados = [
                    normalizar_lead(lead, cidade)
                    for lead in leads
                ]

                todos_os_leads.extend(leads_normalizados)
                print(f"✅ {len(leads_normalizados)} lead(s) encontrado(s).")

        except Exception as erro:
            print(f"❌ Erro ao prospectar {cidade}: {erro}")

        # Importante: respeitar limite público do Nominatim/OpenStreetMap
        time.sleep(1.2)

    todos_os_leads = remover_duplicados(todos_os_leads)

    pasta_saida = RAIZ_PROJETO / "data"
    os.makedirs(pasta_saida, exist_ok=True)

    caminho_saida = pasta_saida / "leads_prospectados.csv"

    salvar_csv(todos_os_leads, caminho_saida)

    print("\n🎯 Prospecção finalizada.")
    print(f"📦 Total de leads únicos: {len(todos_os_leads)}")
    print(f"📁 Arquivo salvo em: {caminho_saida}")


if __name__ == "__main__":
    main()