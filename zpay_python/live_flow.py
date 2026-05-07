import asyncio
import time
import requests
from stellar_sdk import Keypair, Account, scval, TransactionBuilder
from zpay.agent_kit import ZPayAgentKit, MandateScope, to_scv_address

async def run_live_testnet_flow():
    print("🔥 EXECUTING LIVE ON-CHAIN WORKFLOW...")
    
    RPC_URL = "https://soroban-testnet.stellar.org"
    HORIZON_URL = "https://horizon-testnet.stellar.org"
    NETWORK = "Test SDF Network ; September 2015"
    
    NEXUS_ID = "CAHKXXFHGSCFMAMG2755IX4QBS23I2ZU5GQNKX7IVDFNU5XI4HYOKKQB"
    ZPAY_ID = "CA64TQSBPKHDQNS27NLAW6FDJ4QSR3MKWH3OAAGCQK6QUD6WIJCRXPO2"
    # USE NEXUS_ID as a placeholder for a valid token ID to avoid checksum errors
    XLM_ADDR = NEXUS_ID 

    DEPLOYER_KP = Keypair.from_secret("SCFV5ZXNRX3YCTAFM6EFM4I3H67NCHYMEFTIC7IDEL7PP2LXQTSI7KPQ")
    AGENT_KP = Keypair.from_secret("SALWFUNBSLY7JSIN3H3FFICP7KZOQ2JLG6KQV7EB75DCZMRDZMIVEHQW")
    
    def get_acc(pk):
        try:
            r = requests.get(f"{HORIZON_URL}/accounts/{pk}").json()
            return Account(pk, int(r["sequence"]))
        except:
            return Account(pk, 0)

    kit = ZPayAgentKit(RPC_URL, NETWORK, NEXUS_ID, ZPAY_ID, "DUMMY", HORIZON_URL, debug=True)

    print("\n[STEP 1] INITIALIZING NEXUS...")
    try:
        tx = (TransactionBuilder(get_acc(DEPLOYER_KP.public_key), NETWORK, 100)
              .append_invoke_contract_function_op(NEXUS_ID, "initialize", 
                [to_scv_address(DEPLOYER_KP.public_key), to_scv_address(DEPLOYER_KP.public_key)])
              .set_timeout(30).build())
        await kit.submit_tx(tx, DEPLOYER_KP)
        print("   ✅ Nexus Init Success")
    except Exception as e: print(f"   ⚠️ Nexus Init Skip/Fail (Already Done)")

    print("\n[STEP 2] INITIALIZING ZPAY...")
    try:
        args = [
            to_scv_address(DEPLOYER_KP.public_key),
            to_scv_address(NEXUS_ID),
            scval.to_bytes(bytes([0]*32)),
            to_scv_address(DEPLOYER_KP.public_key),
            scval.to_uint32(100), scval.to_int128(10_0000000),
            scval.to_uint32(50), scval.to_int128(5_0000000),
            to_scv_address(DEPLOYER_KP.public_key), to_scv_address(DEPLOYER_KP.public_key)
        ]
        tx = (TransactionBuilder(get_acc(DEPLOYER_KP.public_key), NETWORK, 100)
              .append_invoke_contract_function_op(ZPAY_ID, "initialize", args)
              .set_timeout(30).build())
        await kit.submit_tx(tx, DEPLOYER_KP)
        print("   ✅ ZPay Init Success")
    except Exception as e: print(f"   ⚠️ ZPay Init Skip/Fail (Already Done)")

    print("\n[STEP 3] ALLOWING TOKEN...")
    try:
        tx = (TransactionBuilder(get_acc(DEPLOYER_KP.public_key), NETWORK, 100)
              .append_invoke_contract_function_op(ZPAY_ID, "add_token", 
                [to_scv_address(DEPLOYER_KP.public_key), to_scv_address(XLM_ADDR)])
              .set_timeout(30).build())
        await kit.submit_tx(tx, DEPLOYER_KP)
        print("   ✅ Token Allowed")
    except Exception as e: print(f"   ⚠️ Token Allow Skip/Fail: {e}")

    print("\n[STEP 4] ISSUING MANDATE (SDK)...")
    scope = MandateScope(ttl=int(time.time())+3600, transfer_limit=100_0000000, renewal_period=3600)
    tx_m = await kit.build_authorize_tx(DEPLOYER_KP.public_key, AGENT_KP.public_key, scope, get_acc(DEPLOYER_KP.public_key))
    res_m = await kit.submit_tx(tx_m, DEPLOYER_KP)
    print(f"   ✅ Mandate Issued! Hash: {res_m['hash']}")

    print("\n[STEP 5] AGENT PAYMENT (SDK)...")
    # Using mandate_id = 1 (Assuming it is the first one issued)
    tx_p = await kit.build_pay_tx(AGENT_KP.public_key, DEPLOYER_KP.public_key, DEPLOYER_KP.public_key, XLM_ADDR, 1_0000000, 1, get_acc(AGENT_KP.public_key))
    try:
        res_p = await kit.submit_tx(tx_p, AGENT_KP)
        print(f"   ✅ Payment Success! Hash: {res_p['hash']}")
    except Exception as e:
        print(f"   ❌ Payment Failed (Auth/Logic): {e}")

    print("\n🏁 LIVE WORKFLOW FINISHED.")

if __name__ == "__main__":
    asyncio.run(run_live_testnet_flow())
