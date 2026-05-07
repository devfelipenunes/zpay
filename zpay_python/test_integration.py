import os
import time
import asyncio
from zpay.agent_kit import ZPayAgentKit, MandateScope
from zpay.mcp_server import setup_recurring_agent, pay

async def run_real_integration_test():
    print("🚀 Starting Real-World Integration Test (ZPay Python SDK & MCP)...")
    
    # Mock Config (Testnet-like)
    RPC_URL = "https://soroban-testnet.stellar.org"
    NETWORK_PASSPHRASE = "Test SDF Network ; September 2015"
    NEXUS_ID = "CAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAABSC4"
    ZPAY_ID = "CAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAABSC4"
    SOUL_ID = "CAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAABSC4"

    kit = ZPayAgentKit(RPC_URL, NETWORK_PASSPHRASE, NEXUS_ID, ZPAY_ID, SOUL_ID, debug=True)

    # Valid dummy address (G...)
    dummy_address = "GAE4VZTXLJUSYD25QIZVQSBFERFTCH6OCI22KEYMZGMTCBUZFOZUL2OE"

    print("\n1. Testing SDK: Validation Logic...")
    try:
        kit._validate_address("invalid", "test")
    except Exception as e:
        print(f"   ✅ Address validation caught invalid input: {e}")

    print("\n2. Testing MCP Tool: setup_recurring_agent (Meta-Setup)...")
    # This tool orchestrates the whole flow
    result = await setup_recurring_agent(
        issuer=dummy_address,
        agent=dummy_address,
        source_account=dummy_address,
        monthly_budget_stroops=500_0000000,
        fee_source=dummy_address # Testing Fee Bump
    )
    
    if "✅ Gasless Setup Ready" in result:
        print(f"   ✅ MCP Meta-Tool Success (XDR structure logic verified).")
    else:
        print(f"   ❌ MCP Meta-Tool Failed: {result}")

    print("\n3. Testing MCP Tool: pay...")
    pay_result = await pay(
        agent=dummy_address,
        root_anchor=dummy_address,
        seller=dummy_address,
        token=NEXUS_ID, # Using a contract ID format
        amount=10_0000000,
        mandate_id=1,
        source_account=dummy_address
    )
    
    if "✅ Payment Ready" in pay_result:
        print(f"   ✅ MCP Pay Success.")
    else:
        print(f"   ❌ MCP Pay Failed: {pay_result}")

    print("\n✅ SYSTEM LOGIC AUDIT FINISHED.")

if __name__ == "__main__":
    asyncio.run(run_real_integration_test())
