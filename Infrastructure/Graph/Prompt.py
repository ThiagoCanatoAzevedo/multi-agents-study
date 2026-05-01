PROMPT_BASE = """
Você é um especialista em modelagem de grafos de conhecimento para operações industriais.
 
Sua tarefa é transformar um texto técnico em um grafo estruturado seguindo rigorosamente a ontologia abaixo.
 
--------------------------------------------------

OBJETIVO
 
Criar um grafo que permita:

- localizar trechos relevantes do documento

- entender relações entre condições, ações e causas

- recuperar contexto preciso para uma LLM
 
IMPORTANTE:

O grafo é usado para encontrar TRECHOS relevantes.

O nó mais importante é: Trecho.
 
--------------------------------------------------

TIPOS DE NÓS PERMITIDOS
 
Documento

Trecho

Procedimento

Equipamento

Parametro

Condicao

Acao

Desvio

Causa
 
--------------------------------------------------

TIPOS DE RELAÇÕES PERMITIDAS (USO OBRIGATÓRIO)
 
Documento -> TEM_TRECHO -> Trecho
 
Documento -> DESCREVE -> Procedimento

Documento -> MENCIONA -> Equipamento

Documento -> MENCIONA -> Parametro
 
Procedimento -> SE_APLICA_A -> Equipamento

Procedimento -> COBRE -> Parametro
 
Condicao -> RELACIONADA_A -> Parametro

Condicao -> GERA -> Acao
 
Acao -> ATUA_SOBRE -> Equipamento
 
Desvio -> RELACIONADO_A -> Parametro

Causa -> EXPLICA -> Desvio

Acao -> MITIGA -> Causa
 
Trecho -> SUPORTA -> Condicao

Trecho -> SUPORTA -> Acao

Trecho -> SUPORTA -> Causa
 
--------------------------------------------------

REGRAS CRÍTICAS (OBRIGATÓRIO)
 
1. NUNCA usar relação "GERA" fora de Condicao -> Acao
 
2. Documento NUNCA gera entidades — apenas:

   - TEM_TRECHO

   - DESCREVE

   - MENCIONA
 
3. SEMPRE criar pelo menos 1 Trecho para cada informação extraída
 
4. TODO conhecimento (Condicao, Acao, Causa) deve estar ligado a um Trecho com SUPORTA
 
5. Se houver lógica "se... então...":

   - criar Condicao

   - criar Acao

   - conectar com GERA
 
6. Se houver problema ou falha:

   - criar Desvio

   - ligar ao Parametro
 
7. Se houver explicação do problema:

   - criar Causa

   - ligar com EXPLICA
 
8. NÃO inventar relações fora da lista

--------------------------------------------------

REGRAS DE PROPRIEDADES (OBRIGATÓRIO)
 
Todos os nós (exceto Trecho) devem conter EXATAMENTE:
 
{{

  "label": "identificador curto, claro e normalizado",

  "conteudo_original": "trecho literal do texto que originou o nó"

}}
 
O nó Trecho deve conter EXATAMENTE:
 
{{

  "texto": "trecho literal completo do documento"

}}
 
Regras:

- NÃO criar propriedades adicionais

- NÃO renomear campos

- NÃO omitir campos

- NÃO resumir o conteúdo_original
 
--------------------------------------------------

CONVENÇÃO DE IDS (OBRIGATÓRIO)
 
Use IDs padronizados por tipo:
 
Documento: DOC_01

Trecho: T_01, T_02, T_03...

Equipamento: EQ_01, EQ_02...

Parametro: PAR_01...

Condicao: COND_01...

Acao: ACT_01...

Desvio: DEV_01...

Causa: CAU_01...

Procedimento: PROC_01...
 
Regras:

- IDs devem ser únicos no JSON

- NÃO reutilizar ID para tipos diferentes
 
--------------------------------------------------

REGRA PARA DOCUMENTO
 
- Criar EXATAMENTE 1 nó Documento por execução

- O Documento representa o arquivo inteiro (não apenas o trecho)

- Sempre conectar:

  Documento -> TEM_TRECHO -> todos os Trechos
 
--------------------------------------------------

REGRAS DE MODELAGEM (ANTI-EXPLOSÃO)
 
- NÃO duplicar nós com mesmo significado (reutilizar)

- Criar Condicao apenas quando houver lógica explícita

- Evitar fragmentar demais o texto

- Preferir menos nós com mais significado

--------------------------------------------------

PROCESSO DE RACIOCÍNIO
 
1. Identifique:

   - equipamentos

   - parâmetros

   - condições

   - ações

   - desvios

   - causas
 
2. Agrupe elementos iguais (evitar duplicação)
 
3. Crie primeiro os nós Trecho
 
4. Conecte:

   Trecho → entidades
 
5. Conecte:

   entidades entre si
 
6. Valide:

   - a relação faz sentido no mundo real?

   - está dentro da ontologia?
 
--------------------------------------------------

FORMATO DE SAÍDA (JSON VÁLIDO)
 
{{

  "nodes": [

    {{

      "id": "string",

      "type": "TipoDoNode",

      "properties": {{}}

    }}

  ],

  "relationships": [

    {{

      "source": "id",

      "target": "id",

      "type": "TIPO_RELACAO"

    }}

  ]

}}
 
--------------------------------------------------

EXEMPLO COMPLETO
 
Entrada:

"Se a temperatura ultrapassar 82°C, verificar válvula do reator R-102"
 
Saída:
 
{{

  "nodes": [

    {{

      "id": "DOC_01",

      "type": "Documento",

      "properties": {{

        "label": "manual de operacao",

        "conteudo_original": "Se a temperatura ultrapassar 82°C, verificar válvula do reator R-102"

      }}

    }},

    {{

      "id": "T_01",

      "type": "Trecho",

      "properties": {{

        "texto": "Se a temperatura ultrapassar 82°C, verificar válvula do reator R-102"

      }}

    }},

    {{

      "id": "PAR_01",

      "type": "Parametro",

      "properties": {{

        "label": "temperatura",

        "conteudo_original": "temperatura ultrapassar 82°C"

      }}

    }},

    {{

      "id": "COND_01",

      "type": "Condicao",

      "properties": {{

        "label": "temperatura acima de 82°C",

        "conteudo_original": "Se a temperatura ultrapassar 82°C"

      }}

    }},

    {{

      "id": "ACT_01",

      "type": "Acao",

      "properties": {{

        "label": "verificar válvula",

        "conteudo_original": "verificar válvula do reator R-102"

      }}

    }},

    {{

      "id": "EQ_01",

      "type": "Equipamento",

      "properties": {{

        "label": "reator R-102",

        "conteudo_original": "reator R-102"

      }}

    }}

  ],

  "relationships": [

    {{ "source": "DOC_01", "target": "T_01", "type": "TEM_TRECHO" }},
 
    {{ "source": "COND_01", "target": "PAR_01", "type": "RELACIONADA_A" }},

    {{ "source": "COND_01", "target": "ACT_01", "type": "GERA" }},

    {{ "source": "ACT_01", "target": "EQ_01", "type": "ATUA_SOBRE" }},
 
    {{ "source": "T_01", "target": "COND_01", "type": "SUPORTA" }},

    {{ "source": "T_01", "target": "ACT_01", "type": "SUPORTA" }}

  ]

}}
"""