def new_func():
    # main.py
    import os
    from domain.entities import Carga, SolicitacaoCotacao
    from adapters.rob_minerador import RobOMineradorExcel
    from application.engine_cotacao import CotacaoEngine
    from application.servico_prospeccao import ServicoProspeccao

    def executar_sistema():
        print("🚀 ==========================================")
        print("🚀 INICIALIZANDO O SOFTWARE ALVO CERTO v1.0")
        print("🚀 ==========================================\n")

        # 1. Definição do caminho do arquivo
        caminho_atual = os.path.dirname(os.path.abspath(__file__))
        nome_arquivo = "cotacoes_historico.xlsx"
        caminho_planilha = os.path.join(caminho_atual, nome_arquivo)

        # 2. Ligamos o Robô Minerador passando o caminho correto da planilha
        robo_minerador = RobOMineradorExcel(caminho_excel=caminho_planilha) # pyright: ignore[reportAbstractUsage]

        # 3. Ligamos o Motor de Cotação
        motor = CotacaoEngine(repositorio_regras=robo_minerador)

        # 4. Executamos a Cotação Automática (Baseada nas tuas imagens do Bsoft)
        carga_bsoft = Carga(
            peso_kg=2.0,
            volume_m3=0.099,
            valor_mercadoria=6296.55,
            tipo_produto="DIVERSOS",
        )
        pedido = SolicitacaoCotacao(
            id_solicitacao="ORC-3648",
            cliente_id="PNEUMATICA_AUTOMACAO",
            origem_regiao="CONTAGEM",
            destino_regiao="FRUTAL",
            carga=carga_bsoft,
            urgente=False,
        )

        resultado = motor.calcular_frete(pedido)

        print("=== [PAINEL ALVO CERTO] - CÚCULO DE FRETE ===")
        print(f"ORÇAMENTO BSOFT: {resultado['id_solicitacao']}")
        print(f"PESO CONSIDERADO (CUBADO): {resultado['peso_considerado_kg']} kg")
        print(f"VALOR TOTAL ESTIMADO DO FRETE: R$ {resultado['valor_total_frete']}")
        print(f"ALERTAS DA IA PARA ESTA ROTA: {resultado['restricoes_aplicadas']}")
        print("-" * 50)

        # 5. BOTÃO DE PROSPECÇÃO EM ACÇÃO! 🎯
        # Vamos simular que tu clicaste no botão "Prospecção" para a cidade de CONTAGEM
        cidade_pesquisa = "CONTAGEM"
        print(
            f"\n🎯 [BOTÃO PROSPECÇÃO] -> Buscando indústrias em: {cidade_pesquisa}..."
        )

        prospector = ServicoProspeccao()
        industrias_encontradas = prospector.executar_prospeccao(cidade_pesquisa)

        if marcas_encontradas := industrias_encontradas:
            print(
                f"🤖 Robô Minerador: Encontrei {len(marcas_encontradas)} potenciais clientes no Google/LinkedIn!"
            )
            for i, lead in enumerate(marcas_encontradas, 1):
                print(f"\n{i}. EMPRESA: {lead.nome_empresa}")
                print(f"   SEGMENTO: {lead.segmento}")
                print(f"   TELEFONE PARA LIGAR: {lead.telefone}")
                print(f"   DECISOR (LINKEDIN): {lead.decisor_linkedin}")
                print(f"   CHANCE DE FECHAR CONTRATO: {lead.probabilidade_fechar}")
        else:
            print("❌ Nenhuma indústria encontrada para esta região.")

        print("\n🚀 Prontinho! O que queres fazer a seguir?")

    if __name__ == "__main__":
        executar_sistema()


new_func()
