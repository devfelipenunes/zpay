# Design Specification: Dual-Mode Agent Initialization (Manual vs. Auto)

**Status:** Draft / Active Strategy
**Objetivo:** Garantir flexibilidade total para desenvolvimento (Modo Manual) e escalabilidade operacional (Modo Auto), mantendo a segurança via auto-descoberta.

## 1. Princípio da Prioridade Híbrida
Todo agente deve seguir o padrão de "Carregamento em Camadas".

### Padrão de Inicialização (SDK/Código do Agente)
O agente não deve ter uma fonte única de configuração. Ele deve buscar dados nesta ordem:
1. **Configuração Explícita (Runtime):** Valores passados diretamente no construtor.
2. **Variáveis de Ambiente (.env):** Valores padrão lidos do sistema (`MANDATE_ID`, `AGENT_SECRET`).
3. **Auto-Descoberta (Blockchain Fallback):** Consulta ao contrato `Nexus` baseada no endereço da carteira ativa.

```python
# Pseudo-código do padrão
mandate_id = os.getenv('MANDATE_ID') or await nexus.discover_mandate(wallet_address)
```

## 2. AgentFactory (O Factory Pattern)
A `AgentFactory` será o único ponto de entrada para criar novos agentes, abstraindo a complexidade de SoulID e ZPay.

### Interface da Factory
```python
class AgentFactory:
    def __init__(self, admin_keypair):
        self.admin = admin_keypair

    async def spawn_agent(self, name: str, config_path: str = None):
        """
        Modo Manual (config_path): Lê dados de um arquivo/env específico.
        Modo Auto (sem config): Cria identidade, registra no Nexus e retorna o objeto pronto.
        """
        if config_path:
            return self._load_manual(config_path)
        return await self._spawn_auto(name)
```

## 3. Benefícios
- **Desenvolvimento:** Você pode forçar IDs ou chaves locais durante o ciclo de TDD simplesmente editando um `.env`.
- **Produção:** Em ambientes de larga escala, o sistema de `spawn_auto` garante que não haverá erros de digitação em IDs de contrato, pois tudo é registrado on-chain automaticamente.
- **Resiliência:** Se o arquivo de configuração `.env` for deletado acidentalmente em produção, o fallback de auto-descoberta garante que o sistema se auto-corrige e continua funcionando.

## 4. Próximos Passos
1. Adicionar `nexus.discover_mandate` ao SDK (Função de leitura on-chain).
2. Refatorar a classe base do Agente para implementar o padrão de "Prioridade Híbrida".
3. Implementar o `AgentFactory` que encapsula o fluxo `spawn_auto`.
