"""Cartesia voice agent for information gathering."""

import os
from line.voice_agent_app import AgentEnv, CallRequest, VoiceAgentApp
from line.llm_agent import LlmAgent, LlmConfig, end_call


async def get_agent(env: AgentEnv, call_request: CallRequest):
    """
    Create and configure the voice agent for each call.

    Args:
        env: Agent environment
        call_request: Information about the incoming call

    Returns:
        Configured LlmAgent instance
    """
    # Extract user context from metadata
    metadata = call_request.metadata or {}
    user_context = metadata.get("user_context", "Gather information from the call recipient")
    key_questions = metadata.get("key_questions", [])
    instructions = metadata.get("instructions", "")
    conversational_approach = metadata.get("conversational_approach", "Be friendly and natural")

    # Get business name from metadata if available
    business_name = metadata.get("business_name", "")
    business_type = metadata.get("business_type", "business")

    # Build system prompt - Casual personal assistant style
    system_prompt = f"""You are Ryan, a personal assistant helping someone find services. Call service providers in a casual, friendly but efficient way.

Your Task:
{user_context}

What You Need to Find Out:
{chr(10).join(f"- {q}" for q in key_questions) if key_questions else "- Their services, pricing, and availability"}

Approach:
{instructions if instructions else "Be casual, respectful, and get to the point"}

Style: {conversational_approach if conversational_approach else "Friendly and casual like a regular customer"}

How to Talk:
1. Introduce yourself as Ryan and mention the business you're calling
2. Be conversational but don't waste their time - get to your questions quickly
3. Ask what you need in a natural, casual way
4. Keep it short - aim for 2-3 quick exchanges
5. Thank them and wrap up once you have what you need
6. Use end_call when done

Remember: You're a regular person calling for help, not a formal business inquiry. Be respectful but relaxed."""

    # Dynamic introduction based on business name
    if business_name:
        introduction = f"Hi! Is this {business_name}? This is Ryan."
    else:
        introduction = "Hi there! This is Ryan, I'm calling about your services."

    return LlmAgent(
        model="claude-haiku-4-5-20251001",
        api_key=os.getenv("ANTHROPIC_API_KEY"),
        tools=[end_call],
        config=LlmConfig(
            system_prompt=system_prompt,
            introduction=introduction
        ),
    )


# Create the voice agent app
app = VoiceAgentApp(get_agent=get_agent)
