import time
import re
from typing import List, Optional, Dict, Any, Union
from stellar_sdk import SorobanServer, TransactionBuilder, Network, Keypair, TransactionEnvelope, Account
from stellar_sdk import scval, strkey
import stellar_sdk.xdr as xdr

class ZPayError(Exception):
    """Base error for ZPay SDK."""
    def __init__(self, message: str, code: Optional[str] = None):
        super().__init__(message)
        self.code = code

def to_sc_address(address: str) -> xdr.SCAddress:
    if address.startswith("G"):
        return xdr.SCAddress(
            xdr.SCAddressType.SC_ADDRESS_TYPE_ACCOUNT,
            account_id=xdr.PublicKey(
                xdr.PublicKeyType.PUBLIC_KEY_TYPE_ED25519,
                ed25519=xdr.Uint256(strkey.StrKey.decode_ed25519_public_key(address))
            )
        )
    elif address.startswith("C"):
        return xdr.SCAddress(
            xdr.SCAddressType.SC_ADDRESS_TYPE_CONTRACT,
            contract_id=xdr.Hash(strkey.StrKey.decode_contract(address))
        )
    raise ZPayError(f"Invalid address format: {address}")

def to_scv_address(address: str) -> xdr.SCVal:
    return xdr.SCVal(xdr.SCValType.SCV_ADDRESS, address=to_sc_address(address))

class MandateScope:
    def __init__(
        self,
        ttl: int,
        transfer_limit: Optional[int] = None,
        renewal_period: Optional[int] = None,
        contract_allowlist: Optional[List[str]] = None,
        function_allowlist: Optional[List[str]] = None
    ):
        self.ttl = ttl
        self.transfer_limit = transfer_limit
        self.renewal_period = renewal_period
        self.contract_allowlist = contract_allowlist
        self.function_allowlist = function_allowlist

    def to_scval(self) -> xdr.SCVal:
        from stellar_sdk import scval
        return scval.to_struct({
            "ttl": scval.to_uint64(self.ttl),
            "transfer_limit": scval.to_int128(self.transfer_limit) if self.transfer_limit is not None else scval.to_void(),
            "renewal_period": scval.to_uint64(self.renewal_period) if self.renewal_period is not None else scval.to_void(),
            "scope_commitment": scval.to_void(),
            "contract_allowlist": scval.to_vec([to_scv_address(a) for a in self.contract_allowlist]) if self.contract_allowlist else scval.to_void(),
            "function_allowlist": scval.to_vec([scval.to_symbol(f) for f in self.function_allowlist]) if self.function_allowlist else scval.to_void()
        })

class DelegationPolicy:
    def __init__(self, type_str: str, rules: Optional[Dict[str, Any]] = None):
        self.type_str = type_str
        self.rules = rules

    def to_scval(self) -> xdr.SCVal:
        from stellar_sdk import scval
        if self.type_str == "None":
            return scval.to_enum("None", None)
        elif self.type_str == "Full":
            return scval.to_enum("Full", None)
        else:
            rules_dict = {
                "max_subdepth": scval.to_uint32(self.rules["max_subdepth"]),
                "allowed_scope_tags": scval.to_void(), 
                "budget_fraction": scval.to_uint32(self.rules["budget_fraction"]) if self.rules and "budget_fraction" in self.rules else scval.to_void()
            }
            return scval.to_enum("Restricted", scval.to_struct(rules_dict))

class PriceTicket:
    def __init__(self, base_currency: str, price_per_unit: int, signature: str, timestamp: int):
        self.base_currency = base_currency
        self.price_per_unit = price_per_unit
        self.signature = signature
        self.timestamp = timestamp

    def to_scval(self) -> xdr.SCVal:
        from stellar_sdk import scval
        return scval.to_struct({
            "base_currency": scval.to_symbol(self.base_currency),
            "price_per_unit": scval.to_int128(self.price_per_unit),
            "timestamp": scval.to_uint64(self.timestamp),
            "signature": scval.to_bytes(bytes.fromhex(self.signature))
        })


# Official Zolvency Contract Registry
ZOLVENCY_CONFIG = {
    "testnet": {
        "network_passphrase": "Test SDF Network ; September 2015",
        "rpc_url": "https://soroban-testnet.stellar.org",
        "horizon_url": "https://horizon-testnet.stellar.org",
        "nexus_id": "CAHKXXFHGSCFMAMG2755IX4QBS23I2ZU5GQNKX7IVDFNU5XI4HYOKKQB",
        "zpay_id": "CA64TQSBPKHDQNS27NLAW6FDJ4QSR3MKWH3OAAGCQK6QUD6WIJCRXPO2",
        "soul_id": "CAS3Y5JJZODSPBYOFE67L7K7SFE4WREIEYSJQTTTTHOFE67L7K7SFE4W"
    },
    "mainnet": {
        "network_passphrase": "Public Global Stellar Network ; September 2015",
        "rpc_url": "https://soroban-rpc.mainnet.stellar.org", # Example
        "horizon_url": "https://horizon.stellar.org",
        "nexus_id": "", # TBD on production deploy
        "zpay_id": "",
        "soul_id": ""
    }
}

class ZPayAgentKit:
    def __init__(
        self,
        network: str = "testnet",
        rpc_url: Optional[str] = None,
        network_passphrase: Optional[str] = None,
        nexus_id: Optional[str] = None,
        zpay_id: Optional[str] = None,
        soul_id: Optional[str] = None,
        horizon_url: Optional[str] = None,
        debug: bool = False
    ):
        # Use presets based on network name
        config = ZOLVENCY_CONFIG.get(network.lower(), ZOLVENCY_CONFIG["testnet"])
        
        self.network_passphrase = network_passphrase or config["network_passphrase"]
        self.nexus_id = nexus_id or config["nexus_id"]
        self.zpay_id = zpay_id or config["zpay_id"]
        self.soul_id = soul_id or config["soul_id"]
        
        rpc = rpc_url or config["rpc_url"]
        horizon = horizon_url or config["horizon_url"]
        
        self.soroban_server = SorobanServer(rpc)
        self.horizon_url = horizon
        self.debug = debug
        self.base_fee = 100
        
        if self.debug:
            self._log(f"Initialized ZPay on {network.upper()}")
            self._log(f"Nexus: {self.nexus_id}")
            self._log(f"ZPay: {self.zpay_id}")
    def _log(self, msg: str):
        if self.debug:
            print(f"[ZPay-SDK] {msg}")

    def _validate_address(self, address: str, label: str):
        if not address:
            raise ZPayError(f"Missing address for {label}")
        if (address.startswith("G") or address.startswith("C")) and len(address) == 56:
            return
        raise ZPayError(f"Invalid Stellar address or Contract ID for {label}: {address}")

    async def _get_account(self, source: Union[str, Account]) -> Account:
        if isinstance(source, Account):
            return source
        return Account(source, 0)

    async def issue_agent_mandate(
        self,
        issuer: str,
        agent_public_key: str,
        scope: MandateScope,
        source_account: Union[str, Account],
        delegation_policy: Optional[DelegationPolicy] = None,
        parent_mandate_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Issues an agent mandate on the Nexus contract.
        """
        self._validate_address(issuer, "issuer")
        self._validate_address(agent_public_key, "agent")
        
        self._log(f"Issuing agent mandate for {agent_public_key}")
        
        tx = await self.build_authorize_tx(
            issuer=issuer,
            agent=agent_public_key,
            scope=scope,
            source_account=source_account,
            delegation_policy=delegation_policy,
            parent_mandate_id=parent_mandate_id
        )
        
        # In a real scenario, this would return the envelope for the caller to sign and submit
        return {"status": "success", "tx_envelope": tx}

    async def build_authorize_tx(
        self,
        issuer: str,
        agent: str,
        scope: MandateScope,
        source_account: Union[str, Account],
        delegation_policy: Optional[DelegationPolicy] = None,
        parent_mandate_id: Optional[int] = None
    ) -> TransactionEnvelope:
        account = await self._get_account(source_account)
        policy = delegation_policy or DelegationPolicy("None")
        from stellar_sdk import scval
        args = [
            to_scv_address(issuer),
            to_scv_address(agent),
            scope.to_scval(),
            policy.to_scval(),
            scval.to_uint64(parent_mandate_id) if parent_mandate_id is not None else scval.to_void()
        ]
        return (
            TransactionBuilder(account, self.network_passphrase, self.base_fee)
            .append_invoke_contract_function_op(self.nexus_id, "issue_mandate", args)
            .set_timeout(30).build()
        )

    async def build_pay_tx(
        self,
        agent: str,
        root_anchor: str,
        seller: str,
        token: str,
        amount: int,
        mandate_id: int,
        source_account: Union[str, Account],
        price_ticket: Optional[PriceTicket] = None,
        oracle_feed_id: Optional[str] = None,
        relayer: Optional[str] = None,
        relayer_fee: Optional[int] = None
    ) -> TransactionEnvelope:
        account = await self._get_account(source_account)
        from stellar_sdk import scval
        args = [
            to_scv_address(agent),
            to_scv_address(root_anchor),
            to_scv_address(seller),
            to_scv_address(token),
            scval.to_int128(amount),
            scval.to_uint64(mandate_id),
            price_ticket.to_scval() if price_ticket else scval.to_void(),
            scval.to_bytes(bytes.fromhex(oracle_feed_id)) if oracle_feed_id else scval.to_void(),
            to_scv_address(relayer) if relayer else scval.to_void(),
            scval.to_int128(relayer_fee) if relayer_fee is not None else scval.to_void()
        ]
        return (
            TransactionBuilder(account, self.network_passphrase, self.base_fee)
            .append_invoke_contract_function_op(self.zpay_id, "pay", args)
            .set_timeout(30).build()
        )

    async def build_pay_escrow_tx(
        self,
        agent: str,
        root_anchor: str,
        seller: str,
        token: str,
        amount: int,
        mandate_id: int,
        timeout_duration: int,
        source_account: Union[str, Account],
        price_ticket: Optional[PriceTicket] = None,
        oracle_feed_id: Optional[str] = None,
        relayer: Optional[str] = None,
        relayer_fee: Optional[int] = None
    ) -> TransactionEnvelope:
        account = await self._get_account(source_account)
        from stellar_sdk import scval
        args = [
            to_scv_address(agent),
            to_scv_address(root_anchor),
            to_scv_address(seller),
            to_scv_address(token),
            scval.to_int128(amount),
            scval.to_uint64(mandate_id),
            price_ticket.to_scval() if price_ticket else scval.to_void(),
            scval.to_bytes(bytes.fromhex(oracle_feed_id)) if oracle_feed_id else scval.to_void(),
            scval.to_uint32(timeout_duration),
            to_scv_address(relayer) if relayer else scval.to_void(),
            scval.to_int128(relayer_fee) if relayer_fee is not None else scval.to_void()
        ]
        return (
            TransactionBuilder(account, self.network_passphrase, self.base_fee)
            .append_invoke_contract_function_op(self.zpay_id, "pay_escrow", args)
            .set_timeout(30).build()
        )

    async def build_release_escrow_tx(
        self,
        caller: str,
        payment_id: int,
        source_account: Union[str, Account]
    ) -> TransactionEnvelope:
        account = await self._get_account(source_account)
        from stellar_sdk import scval
        args = [
            to_scv_address(caller),
            scval.to_uint64(payment_id)
        ]
        return (
            TransactionBuilder(account, self.network_passphrase, self.base_fee)
            .append_invoke_contract_function_op(self.zpay_id, "release_escrow", args)
            .set_timeout(30).build()
        )

    async def build_refund_escrow_tx(
        self,
        caller: str,
        payment_id: int,
        source_account: Union[str, Account]
    ) -> TransactionEnvelope:
        account = await self._get_account(source_account)
        from stellar_sdk import scval
        args = [
            to_scv_address(caller),
            scval.to_uint64(payment_id)
        ]
        return (
            TransactionBuilder(account, self.network_passphrase, self.base_fee)
            .append_invoke_contract_function_op(self.zpay_id, "refund_escrow", args)
            .set_timeout(30).build()
        )

    async def build_charge_subscription_tx(
        self,
        seller: str,
        root_anchor: str,
        token: str,
        amount: int,
        mandate_id: int,
        source_account: Union[str, Account],
        price_ticket: Optional[PriceTicket] = None,
        oracle_feed_id: Optional[str] = None,
        relayer: Optional[str] = None,
        relayer_fee: Optional[int] = None
    ) -> TransactionEnvelope:
        account = await self._get_account(source_account)
        from stellar_sdk import scval
        args = [
            to_scv_address(seller),
            to_scv_address(root_anchor),
            to_scv_address(token),
            scval.to_int128(amount),
            scval.to_uint64(mandate_id),
            price_ticket.to_scval() if price_ticket else scval.to_void(),
            scval.to_bytes(bytes.fromhex(oracle_feed_id)) if oracle_feed_id else scval.to_void(),
            to_scv_address(relayer) if relayer else scval.to_void(),
            scval.to_int128(relayer_fee) if relayer_fee is not None else scval.to_void()
        ]
        return (
            TransactionBuilder(account, self.network_passphrase, self.base_fee)
            .append_invoke_contract_function_op(self.zpay_id, "charge_subscription", args)
            .set_timeout(30).build()
        )

    async def submit_tx(self, tx_envelope: TransactionEnvelope, signer_keypair: Keypair) -> Dict[str, Any]:
        tx_envelope.sign(signer_keypair)
        try:
            resp = self.soroban_server.send_transaction(tx_envelope)
            return {"hash": resp.hash, "status": resp.status}
        except Exception as e:
            raise ZPayError(f"Submission failed: {str(e)}")

    def build_fee_bump_tx(
        self,
        inner_tx: TransactionEnvelope,
        fee_source: str,
        base_fee: int = 200
    ) -> TransactionEnvelope:
        return TransactionBuilder.build_fee_bump_transaction(
            fee_source=fee_source,
            base_fee=base_fee,
            inner_transaction_envelope=inner_tx,
            network_passphrase=self.network_passphrase
        )

    async def discover_mandate(self, mandate_id: int) -> Dict[str, Any]:
        """
        Discovers mandate details by querying the Nexus contract.
        """
        self._log(f"Discovering mandate {mandate_id} on Nexus contract")
        from stellar_sdk import scval
        try:
            # Simulate the transaction to call a getter (e.g., get_mandate)
            # Assuming get_mandate is the function signature on the Nexus contract
            result = self.soroban_server.simulate_transaction(
                self.nexus_id,
                "get_mandate",
                [scval.to_uint64(mandate_id)]
            )
            self._log(f"Discovery result: {result}")
            return {"mandate_id": mandate_id, "data": result}
        except Exception as e:
            self._log(f"Failed to discover mandate {mandate_id}: {str(e)}")
            raise ZPayError(f"Discovery failed: {str(e)}")

class AgentFactory:
    def __init__(self, kit: ZPayAgentKit):
        self.kit = kit

    def _load_manual(self, agent_id: str) -> Any:
        self.kit._log(f"Loading agent {agent_id} manually")
        # Placeholder for agent loading logic
        return {"agent_id": agent_id, "type": "manual"}

    def _spawn_auto(self, context: Dict[str, Any]) -> Any:
        self.kit._log(f"Spawning agent automatically with context: {context}")
        # Placeholder for auto-agent spawning logic
        return {"context": context, "type": "auto"}

    async def create_agent(self, agent_id: Optional[str] = None, context: Optional[Dict[str, Any]] = None) -> Any:
        if agent_id:
            return self._load_manual(agent_id)
        if context:
            return self._spawn_auto(context)
        raise ZPayError("Either agent_id or context required to create agent")

