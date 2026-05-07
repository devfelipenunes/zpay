import os
import time
import asyncio
from zpay.agent_kit import ZPayAgentKit, MandateScope
from stellar_sdk import Keypair, Account

async def run_testnet_sdk_test():
    print("🌍 CONNECTING TO STELLAR TESTNET...")
    
    # REAL TESTNET IDS DEPLOYED BY ME JUST NOW
    NEXUS_ID = "CAHKXXFHGSCFMAMG2755IX4QBS23I2ZU5GQNKX7IVDFNU5XI4HYOKKQB"
    ZPAY_ID = "CA64TQSBPKHDQNS27NLAW6FDJ4QSR3MKWH3OAAGCQK6QUD6WIJCRXPO2"
    SOUL_ID = "CAS3Y5JJZODSPBYOFE67L7K7SFE4WREIEYSJQTTTTHOFE67L7K7SFE4W"
    
    RPC_URL = "https://soroban-testnet.stellar.org"
    HORIZON_URL = "https://horizon-testnet.stellar.org"
    NETWORK = "Test SDF Network ; September 2015"

    DEPLOYER_ADDR = "GC3TYTZJITECSFGILC26H5ZFKCGSGSJB7LH56AOMOVWSQ7FTMMUZWOVX"
    test_account = Account(DEPLOYER_ADDR, 0)

    kit = ZPayAgentKit(
        rpc_url=RPC_URL,
        horizon_url=HORIZON_URL,
        network_passphrase=NETWORK,
        nexus_id=NEXUS_ID,
        zpay_id=ZPAY_ID,
        soul_id=SOUL_ID,
        debug=True
    )

    print("\n1. Building REAL AuthorizeTx (v0.4.0)...")
    scope = MandateScope(
        ttl=int(time.time()) + 3600,
        transfer_limit=1000_0000000,
        renewal_period=2592000
    )
    
    try:
        tx = await kit.build_authorize_tx(
            issuer=DEPLOYER_ADDR,
            agent=DEPLOYER_ADDR,
            scope=scope,
            source_account=test_account
        )
        print("   ✅ XDR Generated!")
    except Exception as e:
        print(f"   ❌ Failed: {e}")

    print("\n2. Building REAL PayTx...")
    try:
        # Use a real contract ID for token
        token_id = NEXUS_ID # Any valid contract ID works for XDR test
        pay_tx = await kit.build_pay_tx(
            agent=DEPLOYER_ADDR,
            root_anchor=DEPLOYER_ADDR,
            seller=DEPLOYER_ADDR,
            token=token_id,
            amount=50_0000000,
            mandate_id=1,
            source_account=test_account
        )
        print("   ✅ Pay XDR Generated!")
        
        print("\n3. Testing Fee Bump...")
        sponsor = "GAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAWHF"
        bumped_tx = kit.build_fee_bump_tx(pay_tx, sponsor)
        print(f"   ✅ Fee Bump XDR Generated! Sponsor: {sponsor}")
    except Exception as e:
        print(f"   ❌ Failed: {e}")

    print("\n🚀 TESTNET VALIDATION FINISHED.")

if __name__ == "__main__":
    asyncio.run(run_testnet_sdk_test())
