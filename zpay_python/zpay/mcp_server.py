import os
import time
from typing import Optional
from mcp.server.fastmcp import FastMCP
from .agent_kit import ZPayAgentKit, MandateScope, ZPayError

# Initialize FastMCP Server
mcp = FastMCP("Zolvency-ZPay-MCP")

# Smart Initialization: Uses official contracts by default
agent_kit = ZPayAgentKit(
    network=os.getenv("ZOLVENCY_NETWORK", "testnet"),
    debug=True
)

@mcp.tool()
async def issue_mandate(
    issuer: str, 
    agent: str, 
    source_account: str, 
    ttl_seconds: int = 3600, 
    transfer_limit: Optional[int] = None, 
    renewal_period: Optional[int] = None
) -> str:
    """
    Issue a new Mandate on the Zolvency Nexus.
    This grants an AI agent permission to act on behalf of the issuer.
    """
    try:
        scope = MandateScope(
            ttl=int(time.time()) + ttl_seconds,
            transfer_limit=transfer_limit,
            renewal_period=renewal_period
        )
        tx = await agent_kit.build_authorize_tx(
            issuer=issuer,
            agent=agent,
            scope=scope,
            source_account=source_account
        )
        return f"Successfully built AuthorizeTx (issue_mandate). XDR: {tx.to_xdr()}"
    except ZPayError as ze:
        return f"❌ Validation Error: {str(ze)}"
    except Exception as e:
        return f"❌ Error building transaction: {str(e)}"

@mcp.tool()
async def pay(
    agent: str, 
    root_anchor: str, 
    seller: str, 
    token: str, 
    amount: int, 
    mandate_id: int, 
    source_account: str
) -> str:
    """
    Execute an immediate payment on ZPay using an authorized agent's mandate.
    """
    try:
        tx = await agent_kit.build_pay_tx(
            agent=agent,
            root_anchor=root_anchor,
            seller=seller,
            token=token,
            amount=amount,
            mandate_id=mandate_id,
            source_account=source_account
        )
        return f"✅ Payment Ready: Built AuthorizeTx for agent {agent}. XDR: {tx.to_xdr()}"
    except ZPayError as ze:
        return f"❌ Validation Error: {str(ze)}"
    except Exception as e:
        return f"❌ Unexpected Error during payment setup: {str(e)}"

@mcp.tool()
async def pay_escrow(
    agent: str,
    root_anchor: str,
    seller: str,
    token: str,
    amount: int,
    mandate_id: int,
    timeout_duration: int,
    source_account: str
) -> str:
    """
    Lock funds in escrow on ZPay. Funds are only released when the agent/user confirms delivery.
    timeout_duration: number of ledgers after which the user can refund (approx 5s per ledger).
    """
    try:
        tx = await agent_kit.build_pay_escrow_tx(
            agent=agent,
            root_anchor=root_anchor,
            seller=seller,
            token=token,
            amount=amount,
            mandate_id=mandate_id,
            timeout_duration=timeout_duration,
            source_account=source_account
        )
        return f"✅ Escrow Payment Ready: Built PayEscrowTx. XDR: {tx.to_xdr()}"
    except ZPayError as ze:
        return f"❌ Validation Error: {str(ze)}"
    except Exception as e:
        return f"❌ Unexpected Error: {str(e)}"

@mcp.tool()
async def release_escrow(
    caller: str,
    payment_id: int,
    source_account: str
) -> str:
    """
    Release funds from an existing escrow to the seller.
    """
    try:
        tx = await agent_kit.build_release_escrow_tx(
            caller=caller,
            payment_id=payment_id,
            source_account=source_account
        )
        return f"✅ Release Escrow Ready. XDR: {tx.to_xdr()}"
    except Exception as e:
        return f"❌ Error: {str(e)}"

@mcp.tool()
async def charge_subscription(
    seller: str, 
    root_anchor: str, 
    token: str, 
    amount: int, 
    mandate_id: int, 
    source_account: str
) -> str:
    """
    Execute a pull payment (subscription charge) on ZPay as a seller.
    Requires the seller to be authorized via a recurring mandate.
    """
    try:
        tx = await agent_kit.build_charge_subscription_tx(
            seller=seller,
            root_anchor=root_anchor,
            token=token,
            amount=amount,
            mandate_id=mandate_id,
            source_account=source_account
        )
        return f"✅ Subscription Charge Ready: Built ChargeSubscriptionTx. XDR: {tx.to_xdr()}"
    except ZPayError as ze:
        return f"❌ Validation Error: {str(ze)}"
    except Exception as e:
        return f"❌ Unexpected Error during subscription charge: {str(e)}"

@mcp.tool()
def check_mandate_status(mandate_id: int) -> str:
    """
    Check the current status of a mandate.
    """
    try:
        status = agent_kit.get_mandate_status(mandate_id)
        return f"Mandate {mandate_id} Status: {status['status']}"
    except Exception as e:
        return f"Error checking status: {str(e)}"

@mcp.tool()
async def setup_recurring_agent(
    issuer: str, 
    agent: str, 
    source_account: str, 
    monthly_budget_stroops: int,
    fee_source: Optional[str] = None
) -> str:
    """
    High-level tool to setup an autonomous agent with a monthly recurring budget (30 days).
    """
    try:
        # 30 days renewal period
        renewal_period = 30 * 24 * 60 * 60 
        scope = MandateScope(
            ttl=int(time.time()) + (365 * 24 * 60 * 60), # 1 year validity
            transfer_limit=monthly_budget_stroops,
            renewal_period=renewal_period
        )
        
        tx = await agent_kit.build_authorize_tx(
            issuer=issuer,
            agent=agent,
            scope=scope,
            source_account=source_account
        )
        
        if fee_source:
            tx = agent_kit.build_fee_bump_tx(tx, fee_source)
            return f"✅ Gasless Setup Ready: Built AuthorizeTx with Fee Bump sponsor ({fee_source}). XDR: {tx.to_xdr()}"
            
        return f"✅ Setup Ready: Built AuthorizeTx. XDR: {tx.to_xdr()}"
    except ZPayError as ze:
        return f"❌ Validation Error: {str(ze)}"
    except Exception as e:
        return f"❌ Unexpected Error during setup: {str(e)}"


def main():
    mcp.run()

if __name__ == "__main__":
    main()
