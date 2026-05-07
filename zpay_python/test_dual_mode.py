
import asyncio
import pytest
from zpay.agent_kit import ZPayAgentKit, AgentFactory, ZPayError

@pytest.mark.asyncio
async def test_dual_mode_agent_creation():
    # Setup
    kit = ZPayAgentKit(debug=True)
    factory = AgentFactory(kit)

    # 1. Caso Manual (config_path fornecido via agent_id)
    agent_manual = await factory.create_agent(agent_id="test_agent_001")
    assert agent_manual["type"] == "manual"
    assert agent_manual["agent_id"] == "test_agent_001"
    print("\n[Test] Manual mode successful.")

    # 2. Caso Auto (sem config_path, provendo context para descoberta)
    context = {"role": "payer", "level": 1}
    agent_auto = await factory.create_agent(context=context)
    assert agent_auto["type"] == "auto"
    assert agent_auto["context"] == context
    print("[Test] Auto mode successful.")

    # 3. Caso de Falha (sem ambos)
    with pytest.raises(ZPayError):
        await factory.create_agent()
    print("[Test] Failure case (no args) caught successfully.")

if __name__ == "__main__":
    asyncio.run(test_dual_mode_agent_creation())
