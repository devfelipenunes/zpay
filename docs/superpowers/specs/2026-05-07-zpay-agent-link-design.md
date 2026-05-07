# Design: Vincular ZPay Mandate a um Agente

## Objetivo
Estabelecer o fluxo técnico para vincular um Mandato do protocolo ZPay a um Agente (Soul ID) para execução autônoma de pagamentos.

## Identidade e Autorização
O vínculo não é feito por um "token de agente", mas por uma **permissão programática** registrada no contrato inteligente Nexus/ZPay.

### O Fluxo de Vinculação
1.  **Obtenção do Identificador do Agente:** O Agente (representado pelo seu `SoulID` ou `Address`) é identificado pelo seu endereço único na blockchain.
2.  **Registro do Mandato (Autorização):**
    *   O Usuário (Dono) utiliza o `ZPayAgentKit` ou a interface do SDK para chamar `issue_mandate`.
    *   **Entrada:** `Issuer` (Usuário), `Agent` (SoulID do Agente), `Scope` (Regras de limite), `Policy` (Regras de delegação).
    *   **Saída:** A blockchain emite um `mandate_id` único vinculado estritamente ao endereço do Agente.
3.  **Armazenamento do Mandate:** O `mandate_id` é salvo no cofre/configuração do Agente.

## Implementação (Lógica do SDK)

Para vincular o mandato ao agente, o usuário executa o seguinte padrão no SDK:

```python
# 1. Definição do Escopo de atuação do agente
scope = MandateScope(
    ttl=31536000, # 1 ano
    transfer_limit=10000000, # Limite de gasto
    contract_allowlist=["C..."], # Endereços permitidos
    function_allowlist=["pay", "pay_escrow"] # Funções permitidas
)

# 2. Emissão do mandato para o Soul ID do Agente
tx = await zpay_sdk.build_authorize_tx(
    issuer=usuario_address,
    agent=agente_soul_id_address, # O endereço do Soul do Agente
    scope=scope,
    source_account=usuario_account
)

# 3. Submissão da transação
await zpay_sdk.submit_tx(tx, usuario_keypair)
```

## Segurança do Vinculação
- **Imutabilidade:** Uma vez emitido o `mandate_id` para o `agente_soul_id_address`, apenas esse endereço consegue assinar transações que aceitem esse ID.
- **Validacão de Agente:** O contrato ZPay, ao receber uma chamada, executa: `require(tx.signer == mandate.agent_address)`. Se não for o Agente, a chamada falha.
