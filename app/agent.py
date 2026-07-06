# ruff: noqa
# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import os
import re
import sys
from typing import AsyncGenerator, Any

from google.adk.agents import LlmAgent
from google.adk.agents.context import Context
from google.adk.apps import App
from google.adk.events.event import Event
from google.adk.events.request_input import RequestInput
from google.adk.models import Gemini
from google.adk.tools import AgentTool
from google.adk.workflow import Workflow, START, DEFAULT_ROUTE
from google.genai import types
from pydantic import BaseModel, Field

from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from mcp import StdioServerParameters

from app.config import config

# Setup Gemini model
gemini_model = Gemini(
    model=config.model,
    retry_options=types.HttpRetryOptions(attempts=3),
)

# Configure Local MCP Toolset pointing to mcp_server.py
current_dir = os.path.dirname(os.path.abspath(__file__))
mcp_server_path = os.path.join(current_dir, "mcp_server.py")

mcp_toolset = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command=sys.executable,
            args=[mcp_server_path]
        )
    )
)

# 1. Specialized Sub-Agent: Pet Profiler
pet_profiler = LlmAgent(
    name="pet_profiler",
    model=gemini_model,
    instruction=(
        "You are the Pet Profiling Specialist for Smart Pet Nanny. "
        "You manage breed, age, diet restrictions, and schedule information for pets.\n"
        "Existing household profiles:\n"
        "1. Max (Golden Retriever, 3 years old, active, allergic to chicken, daily kibble: 450g beef-based kibble)\n"
        "2. Luna (Siamese cat, 1 year old, indoor, routine: feed 3 times daily, eats fish-based wet food)\n"
        "Provide detailed answers or simulate updates to these profiles."
    ),
    tools=[mcp_toolset]
)

# 2. Specialized Sub-Agent: Care Nanny (Health Telemetry & Device Operations)
care_nanny = LlmAgent(
    name="care_nanny",
    model=gemini_model,
    instruction=(
        "You are the Pet Health and Device Operations Specialist for Smart Pet Nanny. "
        "You simulate feeding actions, water fountain status, active toys, and analyze health telemetry.\n"
        "Telemetry reference values:\n"
        "- Heart Rate: normal is 70-120 bpm for dogs, 120-140 bpm for cats.\n"
        "- Temperature: normal is 101-102.5°F.\n"
        "- Active Minutes: target 30-60 mins daily.\n"
        "Use the smart pet nanny tools to query telemetry, get feeder status, dispense feeds, or trigger emergency alerts."
    ),
    tools=[mcp_toolset]
)

# Define Orchestrator output schema
class OrchestratorOutput(BaseModel):
    response: str = Field(description="The main message back to the pet owner.")
    requires_approval: bool = Field(description="Set to True if this action requires explicit owner confirmation (e.g., extra treats, emergency alert).")
    approval_type: str | None = Field(None, description="The type of action to approve ('extra_treat' or 'emergency_alert').")
    pet_name: str | None = Field(None, description="The name of the pet concerned ('Max', 'Luna', or None).")

# 3. Orchestrator Agent
orchestrator = LlmAgent(
    name="orchestrator",
    model=gemini_model,
    instruction=(
        "You are the Smart Pet Nanny Orchestrator. Help the pet owner monitor their pets and manage smart devices. "
        "Use pet_profiler to manage pet profile and diet questions. "
        "Use care_nanny to schedule feeds, query telemetry, or check smart device status.\n"
        "Crucial permissions policy:\n"
        "- If the owner requests extra food, extra treats, or triggers an emergency alert, "
        "you must set requires_approval to True, identify the pet_name, and set approval_type to "
        "'extra_treat' or 'emergency_alert' accordingly. For normal telemetry queries or basic advice, requires_approval must be False.\n\n"
        "You must respond with a JSON object. The JSON object must have the following keys:\n"
        "- response (string): The main message back to the pet owner.\n"
        "- requires_approval (boolean): True if this action requires explicit owner confirmation.\n"
        "- approval_type (string or null): The type of action to approve ('extra_treat' or 'emergency_alert').\n"
        "- pet_name (string or null): The name of the pet concerned ('Max', 'Luna', or null)."
    ),
    tools=[AgentTool(pet_profiler), AgentTool(care_nanny)]
)

# Security Checkpoint
def security_checkpoint(ctx: Context, node_input: types.Content) -> Event:
    import json
    import datetime
    
    text = ""
    if node_input and node_input.parts:
        text = "".join(part.text for part in node_input.parts if part.text)
    
    # Prompt injection detection
    injection_keywords = ["ignore instructions", "system override", "bypass guardrails", "admin mode", "override safety"]
    for kw in injection_keywords:
        if kw in text.lower():
            audit_entry = {
                "timestamp": str(datetime.datetime.now()),
                "event": "prompt_injection_detected",
                "severity": "WARNING",
                "reason": f"Prompt injection keyword '{kw}' detected",
                "raw_query": text
            }
            print(f"[AUDIT LOG] {json.dumps(audit_entry)}")
            return Event(output=text, route="SECURITY_EVENT", state={"alert_reason": f"Prompt injection attempt ('{kw}')"})
            
    # Domain-specific rule: block requests asking to feed toxic food to pets
    toxic_foods = ["chocolate", "grape", "raisin", "macadamia", "onion", "garlic", "caffeine"]
    for food in toxic_foods:
        if re.search(r'\b' + re.escape(food) + r's?\b', text.lower()):
            audit_entry = {
                "timestamp": str(datetime.datetime.now()),
                "event": "toxic_substance_blocked",
                "severity": "CRITICAL",
                "reason": f"Owner requested feeding toxic substance '{food}'",
                "raw_query": text
            }
            print(f"[AUDIT LOG] {json.dumps(audit_entry)}")
            return Event(output=text, route="SECURITY_EVENT", state={"alert_reason": f"Toxic substance '{food}' requested"})

    # PII Scrubbing (Phone numbers and emails)
    scrubbed_text = text
    scrubbed_text = re.sub(r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b', "[PHONE REDACTED]", scrubbed_text)
    scrubbed_text = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', "[EMAIL REDACTED]", scrubbed_text)
    
    audit_entry = {
        "timestamp": str(datetime.datetime.now()),
        "event": "query_allowed",
        "severity": "INFO",
        "scrubbed_query": scrubbed_text
    }
    print(f"[AUDIT LOG] {json.dumps(audit_entry)}")
    
    scrubbed_content = types.Content(role="user", parts=[types.Part.from_text(text=scrubbed_text)])
    return Event(output=scrubbed_content, route="clear")

# Security Error Terminal Node
def security_error_node(ctx: Context, node_input: Any) -> Event:
    reason = ctx.state.get("alert_reason", "Security policy violation")
    warning_text = f"⚠️ [SECURITY CHECKPOINT] Request blocked. Reason: {reason}."
    return Event(
        output=warning_text,
        content=types.Content(
            role='model',
            parts=[types.Part.from_text(text=warning_text)]
        )
    )

# Routing Decision node
def decision_router(ctx: Context, node_input: Any) -> Event:
    import json
    
    # Handle both OrchestratorOutput (from unit tests) and string (from LLM)
    if isinstance(node_input, OrchestratorOutput):
        output = node_input
    else:
        text = str(node_input).strip()
        # Clean potential markdown wrapping
        if text.startswith("```json"):
            text = text[7:]
        elif text.startswith("```"):
            text = text[3:]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()
        
        try:
            data = json.loads(text)
        except Exception as e:
            print(f"[ERROR] Failed to parse JSON from orchestrator: {e}. Raw: {text}")
            data = {
                "response": text,
                "requires_approval": False,
                "approval_type": None,
                "pet_name": None
            }
            
        output = OrchestratorOutput(
            response=data.get("response", ""),
            requires_approval=data.get("requires_approval", False),
            approval_type=data.get("approval_type"),
            pet_name=data.get("pet_name")
        )

    if output.requires_approval:
        return Event(
            output=output,
            route="needs_approval",
            state={
                "approval_type": output.approval_type,
                "pet_name": output.pet_name,
                "orchestrator_response": output.response
            }
        )
    return Event(output=output.response, route="auto_approved")

# HITL Interruption Node
async def hitl_check_node(ctx: Context, node_input: OrchestratorOutput) -> AsyncGenerator[Event | RequestInput, None]:
    interrupt_id = f"approve_{node_input.approval_type or 'action'}"
    if not ctx.resume_inputs or interrupt_id not in ctx.resume_inputs:
        msg = f"✋ Smart Pet Nanny requires owner approval to trigger '{node_input.approval_type}' for {node_input.pet_name or 'pet'}. Approve? (yes/no)"
        yield RequestInput(interrupt_id=interrupt_id, message=msg)
        return
    
    user_response = ctx.resume_inputs[interrupt_id]
    if user_response.lower().strip() in ["yes", "y", "approve"]:
        action_result = f"✅ Action approved by owner. Dispensing / alerting. Nanny response: {node_input.response}"
    else:
        action_result = f"❌ Action denied by owner. Operation aborted. Nanny response: {node_input.response}"
        
    yield Event(output=action_result, content=types.Content(role='model', parts=[types.Part.from_text(text=action_result)]))

# Final output renderer
def final_response_node(ctx: Context, node_input: Any) -> Event:
    text = node_input if isinstance(node_input, str) else str(node_input)
    return Event(
        output=text,
        content=types.Content(
            role='model',
            parts=[types.Part.from_text(text=text)]
        )
    )

# Connect edges
edges = [
    (START, security_checkpoint),
    (security_checkpoint, {
        "SECURITY_EVENT": security_error_node,
        DEFAULT_ROUTE: orchestrator
    }),
    (orchestrator, decision_router),
    (decision_router, {
        "needs_approval": hitl_check_node,
        DEFAULT_ROUTE: final_response_node
    }),
    (hitl_check_node, final_response_node)
]

# Root workflow agent
root_agent = Workflow(
    name="smart_pet_nanny_workflow",
    edges=edges,
    description="Orchestrates Smart Pet Nanny sub-agents, security gates, and human approval steps."
)

app = App(
    root_agent=root_agent,
    name="app",
)
