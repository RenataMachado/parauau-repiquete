"""
Parauaú Repiquete - página web em Streamlit
Renata Karoline Ruela Machado - RM 575149

A lógica (regras, classe e proteções) fica em parauau_repiquete.py.
As cores e os componentes visuais ficam em visual.py.
Esta página só organiza o que o morador vê.

Como executar:
  pip install -r requirements.txt
  streamlit run app.py
"""
from datetime import datetime

import altair as alt
import pandas as pd
import streamlit as st

import visual
from parauau_repiquete import (CENARIOS, CHUVA_FORTE, CHUVA_MAX, CHUVA_MIN, COTA_ATENCAO, COTA_CRITICA,
                               ARQUIVO_ESP32, NIVEL_MAX, NIVEL_MIN, ORIENTACOES, PontoDeMedicao,
                               classificar, criar_ponto, ler_csv_esp32, lacre_confere, mascarar_nome, mascarar_telefone, orientacao_confiavel,
                               validar_valor)

st.set_page_config(page_title="Parauaú Repiquete", page_icon="🌊", layout="wide")
st.markdown(visual.CSS, unsafe_allow_html=True)

# O ponto de medição fica guardado na sessão para o histórico não sumir a cada clique
if "ponto" not in st.session_state:
    st.session_state.ponto = criar_ponto()
ponto = st.session_state.ponto

# Passos práticos para cada situação, em linguagem simples
O_QUE_FAZER = {
    "NORMAL": ["Siga a rotina normalmente.",
               "Quando chover forte, olhe o sinaleiro da ponte."],
    "ATENÇÃO": ["Separe documentos, remédios e carregador de celular numa sacola.",
                "Leve animais, ferramentas e sementes para um lugar mais alto.",
                "Combine com os vizinhos para onde ir se a água subir."],
    "CRÍTICO": ["Saia agora com a família para um local alto.",
                "Leve a sacola de documentos e remédios.",
                "Se for seguro, desligue a energia da casa.",
                "Em emergência, ligue 199 (Defesa Civil) ou 193 (Bombeiros)."],
}


def descrever_chuva(mm):
    if mm == 0:
        return "sem chuva"
    if mm < 2.5:
        return "chuva fraca"
    if mm < CHUVA_FORTE:
        return "chuva moderada"
    if mm < 50:
        return "chuva forte"
    return "chuva muito forte"


def descrever_nivel(nivel):
    if nivel >= COTA_CRITICA:
        return "água chegando às casas"
    if nivel >= COTA_ATENCAO:
        return "rio saindo da calha"
    return "rio dentro da calha"


def mostrar_situacao(leitura):
    """Cartão grande com o sinaleiro, a régua do rio e o aviso às famílias."""
    esquerda, direita = st.columns([1.7, 1])
    with esquerda:
        st.markdown(visual.cartao_situacao(leitura, ORIENTACOES[leitura["status"]],
                                           O_QUE_FAZER[leitura["status"]]), unsafe_allow_html=True)
        if leitura["status"] != "NORMAL":
            mensagem = f"[Parauaú Repiquete] {ponto.local}: {leitura['status']}. {ORIENTACOES[leitura['status']]}"
            telefones = [mascarar_telefone(f["telefone"]) for f in ponto.familias]
            st.markdown(visual.aviso_sms(len(ponto.familias), mensagem, telefones), unsafe_allow_html=True)
        else:
            st.caption(f"Nenhum aviso enviado: a situação é normal ({len(ponto.familias)} famílias cadastradas).")
    with direita:
        st.markdown(visual.regua_rio(leitura["nivel"], leitura["status"]), unsafe_allow_html=True)


# ---------------------------------------------------------------- barra lateral
with st.sidebar:
    st.markdown(visual.titulo_lateral("Como ler o sinaleiro") + visual.legenda(), unsafe_allow_html=True)
    st.markdown(visual.titulo_lateral("Como funciona") + visual.passos_como_funciona(), unsafe_allow_html=True)
    with st.expander("Regras usadas (iguais às do ESP32)"):
        st.markdown(f"""
- **CRÍTICO**: nível ≥ {COTA_CRITICA:.2f} m, ou ≥ {COTA_ATENCAO:.2f} m com chuva ≥ {CHUVA_FORTE:.0f} mm/h
- **ATENÇÃO**: nível ≥ {COTA_ATENCAO:.2f} m, chuva ≥ {CHUVA_FORTE:.0f} mm/h ou leitura suspeita do sensor
- **NORMAL**: nível < {COTA_ATENCAO:.2f} m e chuva < {CHUVA_FORTE:.0f} mm/h
""")
    st.divider()
    st.caption("Renata Karoline Ruela Machado · RM 575149\n\nODS 11 (cidades resilientes) e 13 (ação climática)")
    if st.button("Limpar histórico"):
        st.session_state.ponto = criar_ponto()
        st.rerun()

# ---------------------------------------------------------------- cabeçalho
st.markdown(visual.cabecalho(ponto.local), unsafe_allow_html=True)

aba_rio, aba_exemplos, aba_esp32, aba_seguranca, aba_historico = st.tabs(
    ["🌊 Situação do rio", "🧪 Exemplos", "📡 Dados do ESP32", "🔒 Segurança dos dados", "📋 Histórico"])

# ---------------------------------------------------------------- situação do rio
with aba_rio:
    with st.container(border=True):
        st.markdown("#### Leitura do sensor agora")
        st.caption("Mova os controles: a situação muda na hora.")
        col1, col2 = st.columns(2)
        with col1:
            # O valor aparece antes do controle, para o número ser a primeira coisa que se lê.
            # O slider já limita os valores à faixa física do sensor (proteção 1).
            espaco_nivel = st.empty()
            nivel = st.slider("Nível do rio na ponte (m)", NIVEL_MIN, NIVEL_MAX, 1.20, 0.05,
                              label_visibility="collapsed")
            espaco_nivel.markdown(visual.medida("Nível do rio na ponte", f"{nivel:.2f}", "m",
                                                descrever_nivel(nivel)), unsafe_allow_html=True)
        with col2:
            espaco_chuva = st.empty()
            chuva = st.slider("Chuva na cabeceira (mm/h)", CHUVA_MIN, CHUVA_MAX, 0.0, 1.0,
                              label_visibility="collapsed")
            espaco_chuva.markdown(visual.medida("Chuva na cabeceira", f"{chuva:.0f}", "mm/h",
                                                descrever_chuva(chuva)), unsafe_allow_html=True)

    agora = datetime.now().strftime("%d/%m/%Y %H:%M")
    previa = {"data_hora": agora, "nivel": nivel, "chuva": chuva,
              "status": classificar(nivel, chuva), "motivo": "regras de nível e chuva"}
    mostrar_situacao(previa)

    if st.button("Guardar esta leitura no histórico", use_container_width=True):
        ponto.registrar_leitura(nivel, chuva, verificar_salto=False)
        st.success("Leitura guardada. Veja a aba Histórico.")

# ---------------------------------------------------------------- exemplos
with aba_exemplos:
    st.markdown("#### Quatro situações do dia a dia")
    st.caption("Cada exemplo usa as mesmas regras do sinaleiro da ponte.")
    exemplo = PontoDeMedicao("EX", "Exemplo", "exemplo")
    colunas = st.columns(2)
    for i, c in enumerate(CENARIOS):
        leitura = exemplo.registrar_leitura(c["nivel"], c["chuva"], c["data_hora"])
        with colunas[i % 2]:
            with st.container(border=True):
                st.markdown(f'{visual.sinaleiro(leitura["status"], pequeno=True)} &nbsp; '
                            f'{visual.selo(leitura["status"], visual.CORES[leitura["status"]])}',
                            unsafe_allow_html=True)
                st.markdown(f"**{c['nome'][3:]}**")
                st.write(f"Nível **{c['nivel']:.2f} m** ({descrever_nivel(c['nivel'])}) · "
                         f"chuva **{c['chuva']:.0f} mm/h** ({descrever_chuva(c['chuva'])})")
                st.caption(ORIENTACOES[leitura["status"]])
    if st.button("Adicionar os exemplos ao histórico"):
        for c in CENARIOS:
            ponto.registrar_leitura(c["nivel"], c["chuva"], c["data_hora"])
        st.success("Exemplos adicionados. Veja a aba Histórico.")

# ---------------------------------------------------------------- dados do ESP32
with aba_esp32:
    st.markdown("#### Leituras gravadas do sensor")
    st.caption("O ESP32 do protótipo (AICSS) escreve as medições no Monitor Serial. "
               "Aqui esse arquivo é conferido linha a linha e reclassificado pelas mesmas regras.")

    enviado = st.file_uploader("Arquivo CSV do Monitor Serial", type="csv")
    if enviado is not None:
        linhas = enviado.getvalue().decode("utf-8", errors="replace").splitlines()
        nome_arquivo = enviado.name
    else:
        try:
            with open(ARQUIVO_ESP32, encoding="utf-8") as arquivo:
                linhas = arquivo.readlines()
            nome_arquivo = ARQUIVO_ESP32
        except FileNotFoundError:
            linhas, nome_arquivo = [], None

    if nome_arquivo is None:
        st.warning(f"Envie um arquivo ou coloque o {ARQUIVO_ESP32} na pasta do programa.")
    else:
        registros, problemas = ler_csv_esp32(linhas)
        recusadas = [p for p in problemas if not p["aceita"]]
        divergentes = [p for p in problemas if p["aceita"]]
        col1, col2, col3 = st.columns(3)
        col1.metric("Leituras aceitas", len(registros))
        col2.metric("Linhas recusadas", len(recusadas))
        col3.metric("Status divergente", len(divergentes))
        st.caption(f"Arquivo: {nome_arquivo}")

        if registros:
            tabela_esp32 = pd.DataFrame([{
                "Tempo (s)": r["tempo_s"], "Nível (m)": r["nivel"], "Chuva (mm/h)": r["chuva"],
                "Status no arquivo": r["status_esp32"], "Status pelas regras": r["status_python"],
                "Confere": "sim" if r["status_esp32"] == r["status_python"] else "NÃO",
                "Origem": r["origem"]} for r in registros])
            st.dataframe(tabela_esp32, hide_index=True, use_container_width=True)

            pior = max(registros, key=lambda r: r["nivel"])
            st.markdown(f"Maior nível válido no arquivo: **{pior['nivel']:.2f} m** → "
                        f"{visual.selo(pior['status_python'], visual.CORES[pior['status_python']])}",
                        unsafe_allow_html=True)
            st.caption(ORIENTACOES[pior["status_python"]])

        if problemas:
            st.markdown("##### Problemas encontrados no arquivo")
            for p in problemas:
                destino = "aceita com aviso" if p["aceita"] else "RECUSADA"
                cor = visual.CORES["ATENÇÃO"] if p["aceita"] else visual.CORES["CRÍTICO"]
                st.markdown(f'{visual.selo(destino, cor)} &nbsp; linha {p["linha"]}: {p["problema"]}',
                            unsafe_allow_html=True)
            st.caption("O arquivo vem de fora do programa, então nenhuma linha é aceita sem conferência. "
                       "Uma divergência de status pode indicar firmware desatualizado ou arquivo alterado.")

# ---------------------------------------------------------------- segurança
with aba_seguranca:
    st.markdown("#### Como o sistema protege a informação e as famílias")
    st.caption("Quatro riscos do projeto, a proteção de cada um e um teste para você experimentar.")
    col1, col2 = st.columns(2)

    with col1:
        with st.container(border=True):
            st.markdown("**1. Entrada inválida**")
            st.caption("Risco: um valor digitado errado gera um alerta errado.")
            texto = st.text_input("Digite um nível do rio", value="abc")
            valor, erro = validar_valor(texto, NIVEL_MIN, NIVEL_MAX)
            if erro:
                st.markdown(visual.selo("RECUSADO", visual.CORES["CRÍTICO"]) + f" &nbsp; {erro}", unsafe_allow_html=True)
            else:
                st.markdown(visual.selo("ACEITO", visual.CORES["NORMAL"]) + f" &nbsp; {valor} m", unsafe_allow_html=True)

        with st.container(border=True):
            st.markdown("**3. Dado alterado depois de medido**")
            st.caption("Risco: alguém muda o nível para esconder uma cheia. Cada leitura tem um lacre digital (HMAC).")
            original = PontoDeMedicao("A-ponte", "Ponte", "teste").registrar_leitura(3.05, 4.0, "16/11/2026 08:30")
            novo_nivel = st.slider("Mudar o nível registrado de 3,05 m para", NIVEL_MIN, NIVEL_MAX, 0.50, 0.05)
            adulterada = dict(original, nivel=novo_nivel)
            if lacre_confere(adulterada):
                st.markdown(visual.selo("LACRE OK", visual.CORES["NORMAL"]) + " &nbsp; nenhum valor foi alterado",
                            unsafe_allow_html=True)
            else:
                st.markdown(visual.selo("DESCARTADA", visual.CORES["CRÍTICO"]) + " &nbsp; o lacre não confere",
                            unsafe_allow_html=True)
            st.caption(orientacao_confiavel(adulterada))

    with col2:
        with st.container(border=True):
            st.markdown("**2. Sensor com defeito**")
            st.caption("Risco: um galho na frente do sensor dispara um alarme falso. "
                       "O rio estava em 1,20 m e, 10 min depois, o sensor marcou 4,80 m sem chuva.")
            proxima = st.radio("A medição seguinte mostrou:",
                               ["1,22 m (era defeito)", "4,85 m (o rio subiu mesmo)"], horizontal=True)
            sensor = PontoDeMedicao("T-ponte", "Ponte (teste)", "teste")
            sensor.registrar_leitura(1.20, 0.0, "16/11/2026 09:00")
            primeira = sensor.registrar_leitura(4.80, 0.0, "16/11/2026 09:10")
            seguinte = sensor.registrar_leitura(1.22 if proxima.startswith("1,22") else 4.85, 0.0, "16/11/2026 09:20")
            st.markdown(f"Leitura de 4,80 m → {visual.selo(primeira['status'], visual.CORES[primeira['status']])} "
                        "sem alarme falso", unsafe_allow_html=True)
            st.markdown(f"Leitura seguinte → {visual.selo(seguinte['status'], visual.CORES[seguinte['status']])}",
                        unsafe_allow_html=True)
            st.caption(seguinte["motivo"])

        with st.container(border=True):
            st.markdown("**4. Exposição de dados das famílias**")
            st.caption("Risco: nomes e telefones vazarem. A tela só mostra iniciais e os 4 últimos dígitos.")
            st.dataframe(pd.DataFrame([{"Família": mascarar_nome(f["nome"]),
                                        "Telefone": mascarar_telefone(f["telefone"])} for f in ponto.familias]),
                         hide_index=True, use_container_width=True)
            st.caption("Nomes e telefones fictícios, só para demonstração.")

# ---------------------------------------------------------------- histórico
with aba_historico:
    st.markdown("#### Leituras registradas")
    if not ponto.historico:
        st.info("Nenhuma leitura ainda. Use a aba Situação do rio ou adicione os exemplos.")
    else:
        linhas = []
        for n, leitura in enumerate(ponto.historico, start=1):
            linhas.append({
                "Nº": n,
                "Data e hora": leitura["data_hora"],
                "Nível (m)": leitura["nivel"],
                "Chuva (mm/h)": leitura["chuva"],
                "Situação": leitura["status"],
                "Suspeita": "sim" if leitura["suspeita"] else "não",
                "Lacre": "ok" if lacre_confere(leitura) else "ADULTERADA",
            })
        tabela = pd.DataFrame(linhas)

        resumo = ponto.resumo()
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Leituras", resumo["leituras"])
        col2.metric("Maior nível válido", f"{resumo['nivel_max']:.2f} m" if resumo["nivel_max"] is not None else "-")
        col3.metric("Alertas críticos", resumo["por_status"]["CRÍTICO"])
        col4.metric("Leituras suspeitas", resumo["suspeitas"])

        # Gráfico do nível com as cotas do sinaleiro
        cores_status = alt.Scale(domain=["NORMAL", "ATENÇÃO", "CRÍTICO"],
                                 range=[visual.CORES["NORMAL"], visual.CORES["ATENÇÃO"], visual.CORES["CRÍTICO"]])
        linha = alt.Chart(tabela).mark_line(color=visual.CORES["areia"], strokeWidth=2.5).encode(
            x=alt.X("Nº:O", title="Leitura"), y=alt.Y("Nível (m):Q", scale=alt.Scale(domain=[0, NIVEL_MAX])))
        pontos = alt.Chart(tabela).mark_circle(size=110).encode(
            x="Nº:O", y="Nível (m):Q", color=alt.Color("Situação:N", scale=cores_status),
            tooltip=["Data e hora", "Nível (m)", "Chuva (mm/h)", "Situação"])
        cotas = alt.Chart(pd.DataFrame({"y": [COTA_ATENCAO, COTA_CRITICA], "cota": ["ATENÇÃO", "CRÍTICO"]})).mark_rule(
            strokeDash=[6, 4]).encode(y="y:Q", color=alt.Color("cota:N", scale=cores_status, legend=None))
        st.altair_chart((linha + cotas + pontos).properties(height=300).configure(background="transparent")
                        .configure_axis(labelColor=visual.CORES["suave"], titleColor=visual.CORES["suave"],
                                        gridColor="#1E4A50").configure_legend(labelColor=visual.CORES["texto"],
                                                                              titleColor=visual.CORES["suave"]),
                        use_container_width=True)

        st.dataframe(tabela, hide_index=True, use_container_width=True)
