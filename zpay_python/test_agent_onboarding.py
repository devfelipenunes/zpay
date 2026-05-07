import asyncio
import os
from stellar_sdk import Keypair, Account
from zpay.agent_kit import ZPayAgentKit, MandateScope, DelegationPolicy

async def test_agent_onboarding():
    print("Running integration test: Agent Onboarding Flow...")
    
    # 1. Initialize ZPayAgentKit
    # Note: Using defaults for testnet.
    sdk = ZPayAgentKit(network="testnet", debug=True)
    
    # 2. Simulate Issuer and Agent
    issuer_kp = Keypair.random()
    agent_kp = Keypair.random()
    
    issuer_addr = issuer_kp.public_key
    agent_addr = agent_kp.public_key
    
    print(f"Issuer: {issuer_addr}")
    print(f"Agent: {agent_addr}")
    
    # 3. Create a Scope
    scope = MandateScope(
        ttl=3600,
        transfer_limit=1000,
        contract_allowlist=["CAHKXXFHGSCFMAMG2755IX4QBS23I2ZU5GQNKX7IVDFNU5XI4HYOKKQB"] # Nexus testnet address from config
    )
    
    # 4. Create a Source Account (Mocking)
    source_account = Account(issuer_addr, 0)
    
    # 5. Call issue_agent_mandate
    try:
        result = await sdk.issue_agent_mandate(
            issuer=issuer_addr,
            agent_public_key=agent_addr,
            scope=scope,
            source_account=source_account,
            delegation_policy=DelegationPolicy("None")
        )
        
        print("Successfully built transaction:")
        print(result)
        
        # Verify structure
        assert result["status"] == "success"
        assert "tx_envelope" in result
        
        print("Integration test passed successfully.")
        
    except Exception as e:
        print(f"Test failed with error: {e}")
        raise e

if __name__ == "__main__":
    asyncio.run(test_agent_onboarding())
