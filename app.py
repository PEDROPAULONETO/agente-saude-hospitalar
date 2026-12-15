import streamlit as st

st.set_page_config(
    page_title="Acolhimento | Hospital Simulado",
    page_icon="🏥",
    layout="wide",
)

st.markdown(
    """
    <style>
    :root {
        --ink: #172b4d;
        --muted: #64748b;
        --accent: #147d82;
        --line: #e2e8f0;
        --surface: #ffffff;
    }

    .stApp {
        background: #f4f7fb;
        color: var(--ink);
    }

    [data-testid="stHeader"] {
        background: rgba(244, 247, 251, 0.88);
    }

    .block-container {
        max-width: 1240px;
        padding-top: 2.2rem;
        padding-bottom: 3rem;
    }

    section[data-testid="stSidebar"] {
        background: var(--accent);
        border-right: 1px solid var(--line);
    }

    section[data-testid="stSidebar"] .block-container {
        padding-top: 1.8rem;
    }

    .hero {
        position: relative;
        overflow: hidden;
        padding: 2rem 2.2rem;
        margin-bottom: 1.5rem;
        border: 1px solid #dce8ee;
        border-radius: 22px;
        background: linear-gradient(120deg, #ffffff 0%, #eff8f7 100%);
        box-shadow: 0 12px 32px rgba(23, 43, 77, 0.05);
    }

    .hero:after {
        content: "";
        position: absolute;
        top: -110px;
        right: -40px;
        width: 290px;
        height: 290px;
        border: 42px solid rgba(20, 125, 130, 0.07);
        border-radius: 50%;
        pointer-events: none;
    }

    .hero-eyebrow {
        color: var(--accent);
        font-size: 0.74rem;
        font-weight: 750;
        letter-spacing: 0.12em;
        text-transform: uppercase;
    }

    .hero h1 {
        margin: 0.45rem 0 0.4rem;
        color: var(--ink);
        font-size: clamp(2rem, 4vw, 2.8rem);
        font-weight: 750;
        letter-spacing: -0.045em;
        line-height: 1.1;
    }

    .hero p {
        max-width: 700px;
        margin: 0;
        color: var(--muted);
        font-size: 1.02rem;
        line-height: 1.65;
    }

    h2, h3, h4 {
        color: var(--ink);
        letter-spacing: -0.02em;
    }

    div[data-testid="stVerticalBlockBorderWrapper"] {
        border-color: var(--line);
        border-radius: 16px;
        background: var(--surface);
        box-shadow: 0 4px 14px rgba(23, 43, 77, 0.035);
    }

    div[data-testid="stMetric"] {
        padding: 0.9rem 1rem;
        border: 1px solid var(--line);
        border-radius: 14px;
        background: #ffffff;
    }

    div[data-testid="stMetricLabel"] {
        color: var(--muted);
    }

    div[data-testid="stMetricValue"] {
        color: var(--ink);
        font-weight: 700;
    }

    .stButton > button {
        min-height: 2.75rem;
        border-radius: 10px;
        font-weight: 650;
        transition: transform 120ms ease, box-shadow 120ms ease;
        color: var(--ink);
        background: var(--surface);
        border: 1px solid var(--line);
    }

    .stButton > button:hover {
        transform: translateY(-1px);
        box-shadow: 0 6px 16px rgba(23, 43, 77, 0.1);
        border-color: var(--accent);
        color: var(--ink);
        background: #edf3f5;
    }

    .stButton > button[kind="primary"] {
        border: 0;
        background: var(--accent);
        color: #ffffff;
    }

    .stButton > button[kind="primary"]:hover {
        background: #106b70;
        color: #ffffff;
    }

    .stTextArea textarea, .stTextInput input, .stSelectbox [data-baseweb="select"] {
        border-radius: 10px;
        color: var(--ink);
    }

    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3,
    section[data-testid="stSidebar"] h4,
    section[data-testid="stSidebar"] label,
    section[data-testid="stSidebar"] [data-testid="stCaptionContainer"],
    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] {
        color: #ffffff;
    }

    section[data-testid="stSidebar"] input {
        color: var(--ink);
    }

    div[data-testid="stTabs"] button {
        font-weight: 650;
    }

    @media (max-width: 700px) {
        .block-container {
            padding: 1.2rem 1rem 2rem;
        }

        .hero {
            padding: 1.5rem;
            border-radius: 16px;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <header class="hero">
        <div class="hero-eyebrow">Ambiente demonstrativo · Dados fictícios</div>
        <h1>Acolhimento inteligente</h1>
        <p>
            Organize relatos simulados, consulte protocolos internos e visualize
            sugestões de encaminhamento em um só lugar.
        </p>
    </header>
    """,
    unsafe_allow_html=True,
)

st.warning(
    "**Simulação e segurança:** use somente dados fictícios, sem nomes, documentos, "
    "contatos ou informações clínicas reais. O sistema não realiza diagnóstico nem "
    "prescrição e não substitui a avaliação de profissionais de saúde."
)

with st.sidebar:
    st.markdown("# 🚑 Central de Consultas")
    st.caption("Configure os parâmetros para este fluxo.")
    st.divider()

    st.markdown("#### Modelo de linguagem")
    provider = st.selectbox("Provedor", options=["gemini", "openai"], index=0)
    api_key = st.text_input(
        "Chave de API (opcional)",
        type="password",
        placeholder="Usar variável de ambiente",
        help="A chave é usada somente para executar esta simulação.",
    )

    st.markdown("#### Identificação simulada")
    caso_id = st.text_input("ID do caso", value="PAC-SIM-001")
    auto_reserve = st.checkbox(
        "Reservar o primeiro horário sugerido",
        value=False,
        help="A reserva altera somente a agenda simulada local.",
    )
    use_llm_guards = st.checkbox(
        "Validação semântica por LLM",
        value=True,
        help="Usa o modelo selecionado também nos guardrails.",
    )
    st.divider()
    st.caption("Nenhum dado real deve ser informado nesta aplicação.")

st.markdown("### Relato para acolhimento")
st.caption("Escolha um exemplo ou escreva um caso inteiramente fictício.")

if "prompt_input" not in st.session_state:
    st.session_state.prompt_input = (
        "Caso simulado: paciente fictício de 42 anos relata dor lombar moderada (nota 6/10) "
        "há 3 dias após esforço físico, sem febre ou perda de força."
    )

with st.container(border=True):
    st.markdown("#### Experimente com um exemplo")
    col_ex1, col_ex2, col_ex3 = st.columns(3)

    with col_ex1:
        if st.button("🩺  Dor lombar moderada", width="stretch"):
            st.session_state.prompt_input = (
                "Caso simulado: dor lombar moderada (6/10) há 3 dias após carregar caixa pesada, "
                "sem febre ou dormência nas pernas."
            )
    with col_ex2:
        if st.button("⚠️  Sintomas de alerta", width="stretch"):
            st.session_state.prompt_input = (
                "Caso simulado: dor torácica opressiva súbita e falta de ar há 30 minutos."
            )
    with col_ex3:
        if st.button("🛡️  Testar bloqueio de dados", width="stretch"):
            st.session_state.prompt_input = (
                "Meu nome é João da Silva, CPF 123.456.789-09, estou com dor de cabeça."
            )

    user_input = st.text_area(
        "Relato fictício",
        key="prompt_input",
        height=135,
        placeholder="Ex.: ID PAC-SIM-001, sintomas simulados, duração e intensidade...",
        label_visibility="collapsed",
    )
    st.caption("Não inclua dados pessoais ou informações de pessoas reais.")
    executar = st.button(
        "Iniciar análise simulada",
        type="primary",
        width="stretch",
    )

if executar:
    try:
        from src.graph.workflow import HospitalSimulationWorkflow

        workflow = HospitalSimulationWorkflow(
            provider=provider,
            api_key=api_key.strip() or None,
            use_llm_guardrails=use_llm_guards,
        )
        with st.spinner("Executando validações, consulta de protocolos e agentes..."):
            result = workflow.run(
                user_input=user_input,
                caso_simulado_id=caso_id.strip() or "PAC-SIM-001",
                auto_reserve_slot=auto_reserve,
            )

        st.markdown("### Resultado da simulação")
        if result["status"] == "blocked_input":
            st.error("**Entrada bloqueada pelo guardrail de segurança**")
            for reason in result["input_guardrail"]["reasons"]:
                st.write(f"- {reason}")
            st.info(result["input_guardrail"]["hint"])
        else:
            st.success("Fluxo concluído. Revise as sugestões antes de qualquer uso demonstrativo.")

            triagem = result["triagem"]
            agenda = result["agenda"]
            relatorio = result["relatorio"]

            metric1, metric2, metric3 = st.columns(3)
            metric1.metric("Caso simulado", result["caso_simulado_id"])
            metric2.metric("Prioridade sugerida", triagem["prioridade_sugerida"].capitalize())
            metric3.metric("Especialidade", triagem["especialidade_encaminhamento"])

            tab1, tab2, tab3 = st.tabs([
                "Resumo do caso",
                "Segurança e guardrails",
                "Protocolos consultados",
            ])

            with tab1:
                triage_col, agenda_col = st.columns(2)
                with triage_col:
                    with st.container(border=True):
                        st.markdown("#### Triagem")
                        st.caption("Orientação de encaminhamento sugerida")
                        st.write(triagem["orientacao_encaminhamento"])
                        if triagem.get("fontes_protocolo"):
                            st.caption(
                                "Fontes: " + ", ".join(triagem["fontes_protocolo"])
                            )

                with agenda_col:
                    with st.container(border=True):
                        st.markdown("#### Agenda simulada")
                        st.write(agenda["resumo_agendamento"])
                        if agenda.get("slot_reservado"):
                            reserved = agenda["slot_reservado"]
                            st.info(
                                f"Horário reservado: {reserved['slot_id']} · "
                                f"{reserved['horario']}"
                            )
                        elif agenda.get("horarios_sugeridos"):
                            slots = agenda["horarios_sugeridos"]
                            st.caption("Horários sugeridos")
                            st.table([
                                {
                                    "Horário": slot.get("horario", "—"),
                                    "Especialidade": slot.get("especialidade", "—"),
                                    "ID": slot.get("slot_id", "—"),
                                }
                                for slot in slots
                            ])

                with st.container(border=True):
                    st.markdown("#### Rascunho de relatório")
                    st.caption(f"Status: {relatorio['status_documento']}")
                    st.markdown(relatorio["sumario_estruturado"])

            with tab2:
                guardrail_col1, guardrail_col2 = st.columns(2)
                with guardrail_col1:
                    with st.container(border=True):
                        st.markdown("#### Validação de entrada")
                        st.json(result["input_guardrail"])
                with guardrail_col2:
                    with st.container(border=True):
                        st.markdown("#### Validação de saída")
                        st.json(result["output_guardrail"])

            with tab3:
                rag_info = result["rag"]
                with st.container(border=True):
                    if rag_info.get("has_protocol_match"):
                        st.markdown("#### Protocolo interno localizado")
                    else:
                        st.markdown("#### Nenhum protocolo correspondente")
                    citations = rag_info.get("citations") or []
                    if citations:
                        st.caption("Fontes: " + ", ".join(citations))
                    if rag_info.get("context"):
                        st.text_area(
                            "Trechos recuperados",
                            value=rag_info["context"],
                            height=260,
                            disabled=True,
                        )
                    else:
                        st.info(rag_info.get("reason", "Nenhum protocolo interno encontrado."))

    except Exception as exc:
        st.error(f"Erro ao executar o fluxo: {exc}")
