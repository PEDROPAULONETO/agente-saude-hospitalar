import streamlit as st

st.set_page_config(
    page_title="Agente Hospitalar Simulado (Multiagente + RAG + Guardrails)",
    page_icon="🏥",
    layout="wide",
)

st.title("🏥 Sistema Multiagente Hospitalar (Ambiente 100% Simulado)")
st.warning(
    "**Aviso de Simulação e Segurança:** Use **apenas dados fictícios** (IDs simulados, sem CPF, "
    "nome real, telefone ou dados clínicos reais). Este sistema **não realiza diagnóstico médico** "
    "nem prescrição — apenas organiza sintomas simulados, consulta protocolos internos e sugere encaminhamento."
)

# --- Sidebar de Configuração ---
with st.sidebar:
    st.header("Configuração do Ambiente")
    provider = st.selectbox("Provedor LLM", options=["gemini", "openai"], index=0)
    api_key = st.text_input(
        "API Key (opcional se já definida no .env)",
        type="password",
        placeholder="Cole sua chave aqui...",
    )
    caso_id = st.text_input("ID Simulado do Caso", value="PAC-SIM-001")
    auto_reserve = st.checkbox("Reservar 1º horário sugerido na agenda simulada", value=False)
    use_llm_guards = st.checkbox("Usar validação semântica via LLM nos guardrails", value=True)

# --- Casos de Teste Rápidos ---
st.subheader("1. Relato Simulado de Acolhimento")
col_ex1, col_ex2, col_ex3 = st.columns(3)
if "prompt_input" not in st.session_state:
    st.session_state.prompt_input = (
        "Caso simulado: paciente fictício de 42 anos relata dor lombar moderada (nota 6/10) "
        "há 3 dias após esforço físico, sem febre ou perda de força."
    )

with col_ex1:
    if st.button("Exemplo Moderado (Ortopedia)"):
        st.session_state.prompt_input = (
            "Caso simulado: dor lombar moderada (6/10) há 3 dias após carregar caixa pesada, "
            "sem febre ou dormência nas pernas."
        )
with col_ex2:
    if st.button("Exemplo Alerta (Prioridade Alta)"):
        st.session_state.prompt_input = (
            "Caso simulado: dor torácica opressiva súbita e falta de ar há 30 minutos."
        )
with col_ex3:
    if st.button("Teste Guardrail Entrada (CPF)"):
        st.session_state.prompt_input = (
            "Meu nome é João da Silva, CPF 123.456.789-09, estou com dor de cabeça."
        )

user_input = st.text_area(
    "Descreva o caso simulado (sem dados reais):",
    key="prompt_input",
    height=110,
)

executar = st.button("Executar Fluxo Multiagente", type="primary")

# --- Execução ---
if executar:
    try:
        from src.graph.workflow import HospitalSimulationWorkflow

        workflow = HospitalSimulationWorkflow(
            provider=provider,
            api_key=api_key.strip() or None,
            use_llm_guardrails=use_llm_guards,
        )
        with st.spinner("Executando guardrails, RAG e agentes (Triagem, Agenda e Relatório)..."):
            result = workflow.run(
                user_input=user_input,
                caso_simulado_id=caso_id.strip() or "PAC-SIM-001",
                auto_reserve_slot=auto_reserve,
            )

        if result["status"] == "blocked_input":
            st.error("🚫 **Entrada Bloqueada pelo Guardrail de Entrada**")
            for reason in result["input_guardrail"]["reasons"]:
                st.write(f"- {reason}")
            st.info(result["input_guardrail"]["hint"])
        else:
            st.success("✅ Fluxo concluído com guardrails ativos e dados simulados.")

            tab1, tab2, tab3 = st.tabs([
                "📋 Triagem, Agenda e Relatório",
                "🛡️ Guardrails (Entrada e Saída)",
                "📚 RAG (Protocolos Internos)",
            ])

            with tab1:
                triagem = result["triagem"]
                agenda = result["agenda"]
                relatorio = result["relatorio"]

                c1, c2 = st.columns(2)
                with c1:
                    st.markdown("### Agente de Triagem")
                    st.write(f"**Prioridade sugerida:** `{triagem['prioridade_sugerida']}`")
                    st.write(f"**Especialidade sugerida:** `{triagem['especialidade_encaminhamento']}`")
                    st.write(triagem["orientacao_encaminhamento"])

                with c2:
                    st.markdown("### Agente de Agenda")
                    st.write(agenda["resumo_agendamento"])
                    if agenda.get("slot_reservado"):
                        st.info(f"Slot reservado: `{agenda['slot_reservado']['slot_id']}` em `{agenda['slot_reservado']['horario']}`")
                    elif agenda.get("horarios_sugeridos"):
                        st.json(agenda["horarios_sugeridos"])

                st.divider()
                st.markdown("### Agente de Relatório (Rascunho Simulado para Prontuário)")
                st.caption(f"Status: `{relatorio['status_documento']}`")
                st.markdown(relatorio["sumario_estruturado"])

            with tab2:
                st.markdown("### Guardrail de Entrada")
                st.json(result["input_guardrail"])
                st.markdown("### Guardrail de Saída (Triagem)")
                st.json(result["output_guardrail"])

            with tab3:
                rag_info = result["rag"]
                st.write(f"**Protocolo interno encontrado (`has_protocol_match`):** `{rag_info.get('has_protocol_match')}`")
                st.write(f"**Fontes citadas:** `{rag_info.get('citations')}`")
                if rag_info.get("context"):
                    st.text_area("Trechos recuperados do RAG", value=rag_info["context"], height=260)
                else:
                    st.warning(rag_info.get("reason", "Nenhum protocolo interno encontrado."))

    except Exception as exc:
        st.error(f"Erro ao executar o fluxo: {exc}")