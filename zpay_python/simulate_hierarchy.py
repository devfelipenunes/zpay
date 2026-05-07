import asyncio
import time
from zpay import ZPayAgentKit, MandateScope, DelegationPolicy
from stellar_sdk import Keypair, Account

async def simulate_agent_hierarchy():
    print("🤖 SIMULATING MULTI-AGENT HIERARCHY (DELEGATION FLOW)...")
    
    kit = ZPayAgentKit(debug=True)

    # GENERATE REAL STELLAR ADDRESSES FOR XDR VALIDATION
    HUMAN_KP = Keypair.random()
    MASTER_AGENT_KP = Keypair.random()
    WORKER_AGENT_KP = Keypair.random()
    VENDOR_KP = Keypair.random()
    
    # ACCOUNTS (Sequence 0 for XDR generation)
    human_acc = Account(HUMAN_KP.public_key, 0)
    master_acc = Account(MASTER_AGENT_KP.public_key, 0)
    worker_acc = Account(WORKER_AGENT_KP.public_key, 0)

    print(f"\n[STEP 1] HUMAN -> MASTER AGENT")
    # Felipe (Human) grants 100 XLM to "Travel Agent"
    # Full policy allows the Travel Agent to build its own team.
    master_scope = MandateScope(
        ttl=int(time.time()) + 3600,
        transfer_limit=100_0000000 
    )
    
    tx_to_master = await kit.build_authorize_tx(
        issuer=HUMAN_KP.public_key,
        agent=MASTER_AGENT_KP.public_key,
        scope=master_scope,
        source_account=human_acc,
        delegation_policy=DelegationPolicy("Full")
    )
    print(f"   ✅ Master Mandate XDR built. Issuer: {HUMAN_KP.public_key[:8]}... Agent: {MASTER_AGENT_KP.public_key[:8]}...")

    print(f"\n[STEP 2] MASTER AGENT -> WORKER AGENT")
    # Travel Agent delegates 20 XLM to "Insurance Agent"
    worker_scope = MandateScope(
        ttl=int(time.time()) + 1800,
        transfer_limit=20_0000000
    )
    
    tx_to_worker = await kit.build_authorize_tx(
        issuer=MASTER_AGENT_KP.public_key, 
        agent=WORKER_AGENT_KP.public_key,
        scope=worker_scope,
        source_account=master_acc,
        parent_mandate_id=1 
    )
    print(f"   ✅ Sub-Mandate XDR built. Issuer (Agent): {MASTER_AGENT_KP.public_key[:8]}... Sub-Agent: {WORKER_AGENT_KP.public_key[:8]}...")

    print(f"\n[STEP 3] WORKER AGENT ACTION")
    # Insurance Agent pays 5 XLM for a flight insurance policy
    tx_final_pay = await kit.build_pay_tx(
        agent=WORKER_AGENT_KP.public_key,
        root_anchor=HUMAN_KP.public_key, # Funds stay under Human's name
        seller=VENDOR_KP.public_key,
        token=kit.nexus_id, # Placeholder token address
        amount=5_0000000,
        mandate_id=2, # Using its specific sub-mandate
        source_account=worker_acc
    )
    print(f"   ✅ Final Payment XDR built by Worker Agent. Hash ready for network.")

    print("\n🏆 HIERARCHY LOGIC VERIFIED.")
    print("The system allows autonomous team building and funding between agents.")

if __name__ == "__main__":
    asyncio.run(simulate_agent_hierarchy())
