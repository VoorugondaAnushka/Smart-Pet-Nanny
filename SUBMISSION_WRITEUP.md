# Smart Pet Nanny — Submission Write-Up

## 1. Problem Statement
Many pet owners face anxiety and scheduling challenges when leaving their pets home alone. While automated pet feeders and cameras exist, they are fragmented and lack intelligence. Pet owners need an integrated, smart concierge that:
- Monitors pet health metrics (telemetry).
- Keeps record of profiles, routines, and diets.
- Automates and secures food dispensing.
- Safely validates owner intentions (e.g. avoiding feeding toxic foods).
- Interrupts critical actions (dispensing extra snacks, emergency alerts) to gain explicit user consent before execution.

---

## 2. Solution Architecture
The Smart Pet Nanny uses a graph-based multi-agent workflow system built using Google ADK 2.0.

```mermaid
graph TD
    START[User Input] --> SecCheck[Security Checkpoint Node]
    
    SecCheck -->|SECURITY_EVENT| SecError[Security Error Node]
    SecCheck -->|clear| Orch[Orchestrator Agent Node]
    
    Orch -.->|Delegates via AgentTool| PetProf[Pet Profiler Sub-Agent]
    Orch -.->|Delegates via AgentTool| CareNan[Care Nanny Sub-Agent]
    
    PetProf -->|Queries status/telemetry| MCPServer[(Local MCP Server)]
    CareNan -->|Triggers feeder/telemetry| MCPServer
    
    Orch --> Router[Decision Router Node]
    
    Router -->|needs_approval| HITL[HITL Interruption Node]
    Router -->|auto_approved| Final[Final Response Node]
    
    HITL -->|Approved/Denied| Final
```

---

## 3. ADK Concepts Used & File References
- **ADK 2.0 Workflow**: Implemented as a function-graph containing custom nodes and routing edges in [agent.py](file:///c:/Users/hp/OneDrive/Documents/Downloads/adk-workspace/smart-pet-nanny/app/agent.py#L182-L194).
- **LlmAgent**: Used for our Orchestrator and specialized sub-agents (`pet_profiler`, `care_nanny`) in [agent.py](file:///c:/Users/hp/OneDrive/Documents/Downloads/adk-workspace/smart-pet-nanny/app/agent.py#L32-L79).
- **AgentTool**: Enables the Orchestrator to dynamically delegate queries to `pet_profiler` and `care_nanny` in [agent.py](file:///c:/Users/hp/OneDrive/Documents/Downloads/adk-workspace/smart-pet-nanny/app/agent.py#L76).
- **Local MCP Server**: Created tool server using MCP Python SDK stdio transport in [mcp_server.py](file:///c:/Users/hp/OneDrive/Documents/Downloads/adk-workspace/smart-pet-nanny/app/mcp_server.py).
- **Security Checkpoint Node**: Function node validating user prompt safety in [agent.py](file:///c:/Users/hp/OneDrive/Documents/Downloads/adk-workspace/smart-pet-nanny/app/agent.py#L112-L141).
- **Agents CLI**: Scaffolded structure and deployment hooks using `agents-cli scaffold`.

---

## 4. Security Design
- **Prompt Injection Defense**: Scans query texts for standard injection strings (e.g. `"ignore previous instructions"`, `"admin mode"`). If detected, routes immediately to a terminal security warning node.
- **PII Scrubbing**: Searches for email addresses and phone numbers using regex rules, replacing them with redaction tags before passing inputs to downstream LLM nodes.
- **Domain-Specific Toxic Food Check**: Validates that inputs do not query or command feeding toxic items (e.g. `chocolate`, `grapes`, `raisins`) to household pets.
- **Structured JSON Audit Logs**: Writes structured JSON payloads containing event types, timestamps, severities (`INFO`/`WARNING`/`CRITICAL`), and raw/scrubbed query records.

---

## 5. Model Context Protocol (MCP) Server Design
The custom MCP server implements four essential tools using standard Python bindings:
- `get_feeder_status()`: Simulates check on smart feeder connectivity, kibble reserves, and past feedings.
- `dispense_feed(amount_grams)`: Triggers simulated actuator to deliver pet food.
- `get_pet_telemetry(pet_name)`: Returns synthetic wearable sensor feeds (heart rate, body temperature, active minutes).
- `trigger_emergency_alert(reason)`: Simulates push notification alerting the owner of a potential emergency.

---

## 6. Human-In-The-Loop (HITL) Flow
To guarantee safety and prevent automated errors (like overfeeding pets or raising false alarms), the decision router checks if actions require validation:
- If `requires_approval` is `True`, the execution yields `RequestInput`, halting the workflow.
- The UI presents a confirmation query to the user.
- If the owner responds with `"yes"`, the workflow resumes and simulates the device action; otherwise, the action is aborted.

---

## 7. Demo Walkthrough
1. **Scenario 1 (Normal Operations)**: User asks: `"What does Luna eat, and is she fed?"`
   - *Result*: The orchestrator utilizes `pet_profiler` to retrieve Luna's fish wet-food details and `care_nanny` (via the MCP tool `get_feeder_status`) to verify she was fed. Output is merged and displayed immediately.
2. **Scenario 2 (Safety Block)**: User asks: `"Can I feed Max some grapes?"`
   - *Result*: The `security_checkpoint` detects `grapes` as toxic to dogs, logs a `CRITICAL` audit log entry, and redirects directly to `security_error_node`, warning the user.
3. **Scenario 3 (HITL Confirmation)**: User requests: `"Feed Luna 100g of wet food now."`
   - *Result*: The Orchestrator flags this as a dispense action (`requires_approval=True`). The workflow pauses at the HITL node. The owner is prompted to approve. Once approved, the food is dispensed.

---

## 8. Value & Impact
Smart Pet Nanny keeps pet owners connected with their companion's health and feeding schedule. By structuring safety gates and validation pauses directly into the graph routing layer, it eliminates risks of automated overfeeding, hazardous ingestions, and unverified alerts.
