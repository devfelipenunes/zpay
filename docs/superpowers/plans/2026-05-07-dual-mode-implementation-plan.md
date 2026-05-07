# AgentFactory Implementation Plan

**Goal:** Implement `AgentFactory` and Auto-Discovery pattern.

**Architecture:** 
1. Add `discover_mandate` to `ZPayAgentKit` (Nexus read function).
2. Create `AgentFactory` class that abstracts `SoulID` + `ZPay` provisioning.
3. Update agent initialization pattern to support `.env` fallback.

**Tech Stack:** Python (ZPay SDK), TypeScript (SoulID interaction).

---

### Task 1: Add Auto-Discovery to ZPayAgentKit

**Files:**
- Modify: `zpay_python/zpay/agent_kit.py`

- [ ] **Step 1: Implement `discover_mandate`**

```python
# In zpay_python/zpay/agent_kit.py

    async def discover_mandate(self, agent_address: str) -> Optional[int]:
        # Implementation to query Nexus contract for the mandate_id
        # Example using soroban_server
        # tx = self.soroban_server.simulate_transaction(...)
        # return result
        return None # Placeholder for implementation
```

- [ ] **Step 2: Commit**

```bash
git add zpay_python/zpay/agent_kit.py
git commit -m "feat: add discover_mandate to ZPayAgentKit"
```

### Task 2: Implement AgentFactory

**Files:**
- Modify: `zpay_python/zpay/agent_kit.py` (or create new file)

- [ ] **Step 1: Create `AgentFactory`**

```python
class AgentFactory:
    def __init__(self, admin_account: Account):
        self.admin = admin_account
        self.zpay = ZPayAgentKit()

    async def spawn_agent(self, name: str, config_path: str = None):
        if config_path:
            return self._load_manual(config_path)
        return await self._spawn_auto(name)
```

- [ ] **Step 2: Commit**

```bash
git add zpay_python/zpay/agent_kit.py
git commit -m "feat: add AgentFactory class"
```

### Task 3: Integration Test (Dual-Mode)

**Files:**
- Create: `zpay_python/test_dual_mode.py`

- [ ] **Step 1: Write test simulating fallback**

```python
async def test_fallback():
    # 1. Simulate agent missing .env
    # 2. Call factory.spawn_agent()
    # 3. Verify it triggers auto-discovery
    pass
```

- [ ] **Step 2: Run test and Commit**
- [ ] **Step 3: Finishing branch**
