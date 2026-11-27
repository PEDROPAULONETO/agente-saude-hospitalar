# Sistema Multiagente Hospitalar Simulado

Aplicação demonstrativa de acolhimento hospitalar simulado. Ela organiza relatos fictícios, consulta protocolos internos de exemplo, sugere prioridade e especialidade para encaminhamento, consulta uma agenda simulada e gera um rascunho de relatório para revisão humana.

> **Uso exclusivamente demonstrativo:** utilize somente casos e dados fictícios. O sistema não realiza diagnóstico, não prescreve tratamentos e não substitui avaliação de profissionais de saúde. Não insira dados pessoais ou clínicos reais.

## Funcionalidades

- Interface interativa construída com Streamlit, com exemplos de casos simulados.
- Fluxo de agentes para triagem, consulta de horários e criação de um relatório simulado.
- Recuperação de trechos relevantes de protocolos hospitalares em Markdown (RAG), com citações das fontes.
- Guardrails de entrada para bloquear possíveis dados identificáveis e guardrails de saída para detectar ou reescrever conteúdo de diagnóstico ou prescrição.
- Seleção entre os provedores de modelos Gemini e OpenAI.
- Agenda fictícia em JSON, com opção para reservar o primeiro horário sugerido.
- Testes automatizados para recuperação de protocolos e comportamento da triagem.

## Tecnologias

| Tecnologia | Uso no projeto |
| --- | --- |
| Python | Linguagem da aplicação e dos testes. |
| Streamlit | Interface web e configuração da execução. |
| LangChain | Integração com modelos e embeddings, composição de prompts, divisão de documentos e recuperação vetorial. |
| Google Gemini | Provedor padrão de modelo de linguagem e embeddings. |
| OpenAI | Provedor alternativo de modelo de linguagem e embeddings. |
| Pydantic | Modelagem e validação dos dados estruturados dos agentes e guardrails. |
| JSON e Markdown | Armazenamento da agenda simulada e dos protocolos de referência. |
| `unittest` | Execução dos testes automatizados incluídos no repositório. |

As dependências Python e suas versões mínimas estão listadas em [`requirements.txt`](requirements.txt). O armazenamento vetorial usado para os protocolos é em memória (`InMemoryVectorStore`); não há banco de dados ou persistência do índice. O código também contém uma opção de embeddings locais baseada em Hugging Face, mas ela não está disponível na interface atual e requer dependências adicionais.

## Estrutura do projeto

```text
.
├── app.py                              # Interface Streamlit
├── requirements.txt                    # Dependências Python
├── data/
│   ├── agenda_simulada.json            # Horários e reservas fictícias
│   └── protocolos_hospitalares/        # Protocolos internos de exemplo
├── src/
│   ├── agents/                         # Agentes de triagem, agenda e relatório
│   ├── graph/workflow.py               # Configuração dos modelos e orquestração
│   ├── guardrails/                     # Validações de entrada e saída
│   ├── rag/                            # Ingestão e recuperação de protocolos
│   ├── tools/                          # Operações da agenda simulada
│   └── utils/                          # Utilitários de texto
└── tests/                              # Testes automatizados
```

## Requisitos

- Python instalado.
- Uma chave de API do Google (`GOOGLE_API_KEY`) ou da OpenAI (`OPENAI_API_KEY`) para executar o fluxo com o respectivo provedor. Também é possível informar a chave na barra lateral da aplicação.
- Acesso à internet para chamadas aos provedores de modelos e embeddings.

Os modelos podem ser configurados por variáveis de ambiente:

| Variável | Valor padrão |
| --- | --- |
| `GOOGLE_API_KEY` | — |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` |
| `OPENAI_API_KEY` | — |
| `OPENAI_MODEL` | `gpt-4o-mini` |

## Instalação e execução

No PowerShell do Windows:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:GOOGLE_API_KEY = "sua-chave"
streamlit run app.py
```

Para usar OpenAI, configure em vez disso:

```powershell
$env:OPENAI_API_KEY = "sua-chave"
streamlit run app.py
```

Também é possível iniciar a aplicação sem definir a variável previamente e inserir a chave no campo correspondente da barra lateral. Escolha o provedor na interface antes de executar o fluxo.

> Não publique chaves de API no GitHub. Configure-as localmente ou em um gerenciador de segredos apropriado. Embora `python-dotenv` esteja listado nas dependências, a aplicação não carrega automaticamente um arquivo `.env`.

## Testes

Com as dependências instaladas, execute na raiz do projeto:

```powershell
python -m unittest discover -s tests -v
```

Os testes utilizam modelos e embeddings simulados em alguns cenários, para validar o fluxo sem chamadas a serviços externos.

## Limitações

- Este projeto é uma simulação e não deve ser utilizado para atendimento ou decisão clínica real.
- A agenda é um arquivo JSON local; reservas alteram `data/agenda_simulada.json` e não são compartilhadas entre instalações.
- O índice RAG é reconstruído em memória durante a execução e usa apenas os documentos Markdown presentes em `data/protocolos_hospitalares/`.
- A validação automática não garante que todos os dados identificáveis ou conteúdos inadequados serão detectados.
