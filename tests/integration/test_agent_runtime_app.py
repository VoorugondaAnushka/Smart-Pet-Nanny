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

import sys
from unittest.mock import MagicMock
import google.auth
google.auth.default = lambda *args, **kwargs: (MagicMock(), "dummy-project")

import logging
import pytest
from google.adk.events.event import Event

from app.agent_runtime_app import AgentEngineApp


@pytest.fixture
def agent_app(monkeypatch: pytest.MonkeyPatch) -> AgentEngineApp:
    """Fixture to create and set up AgentEngineApp instance"""
    # Set integration test flag to mock external services
    monkeypatch.setenv("INTEGRATION_TEST", "TRUE")

    from app.agent_runtime_app import agent_runtime

    try:
        agent_runtime.set_up()
    except Exception as e:
        err_type = type(e).__name__
        err_str = str(e)
        # Skip on any credential / auth / quota issue
        if any(keyword in err_type for keyword in [
            "GoogleAuthError", "DefaultCredentialsError", "PermissionDenied",
        ]) or any(keyword in err_str for keyword in [
            "403", "PermissionDenied", "unregistered callers",
            "429", "RESOURCE_EXHAUSTED",
        ]):
            pytest.skip(f"GCP/API credentials not available: {err_type}")
        raise
    return agent_runtime


@pytest.mark.asyncio
async def test_agent_stream_query(agent_app: AgentEngineApp) -> None:
    """
    Integration test for the agent stream query functionality.
    Tests that the agent returns valid streaming responses.
    Skips gracefully if Gemini API quota is exhausted.
    """
    message = "Hi!"
    events = []
    try:
        async for event in agent_app.async_stream_query(message=message, user_id="test"):
            events.append(event)
    except Exception as e:
        if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
            pytest.skip("Gemini API daily quota exhausted (429)")
        raise

    assert len(events) > 0, "Expected at least one chunk in response"

    has_text_content = False
    for event in events:
        validated_event = Event.model_validate(event)
        content = validated_event.content
        if (
            content is not None
            and content.parts
            and any(part.text for part in content.parts)
        ):
            has_text_content = True
            break

    assert has_text_content, "Expected at least one event with text content"


def test_agent_feedback(agent_app: AgentEngineApp) -> None:
    """
    Integration test for the agent feedback functionality.
    Tests that feedback can be registered successfully.
    Skips gracefully if GCP credentials are not available.
    """
    feedback_data = {
        "score": 5,
        "text": "Great response!",
        "user_id": "test-user-456",
        "session_id": "test-session-456",
    }

    try:
        # Should not raise any exceptions
        agent_app.register_feedback(feedback_data)
    except Exception as e:
        err_str = str(e)
        err_type = type(e).__name__
        if any(kw in err_str for kw in [
            "403", "PermissionDenied", "unregistered callers",
            "PERMISSION_DENIED",
        ]) or "PermissionDenied" in err_type:
            pytest.skip(f"GCP Cloud Logging not available: {err_type}")
        raise

    # Test invalid feedback
    with pytest.raises(ValueError):
        invalid_feedback = {
            "score": "invalid",  # Score must be numeric
            "text": "Bad feedback",
            "user_id": "test-user-789",
            "session_id": "test-session-789",
        }
        agent_app.register_feedback(invalid_feedback)

    logging.info("All assertions passed for agent feedback test")

