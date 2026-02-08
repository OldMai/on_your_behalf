"""Service for interacting with Anthropic's Claude API."""

import os
import json
from typing import Dict, List, Any
from anthropic import Anthropic


class LLMService:
    """Service for Claude API interactions."""

    def __init__(self, api_key: str):
        """Initialize the LLM service with API key."""
        self.client = Anthropic(api_key=api_key)
        self.model = "claude-haiku-4-5-20251001"

    def parse_user_request(self, user_request: str, phone_numbers: List[str], business_names: Dict[str, str] = None) -> Dict[str, Any]:
        """
        Parse user request into structured context for voice agent.

        Args:
            user_request: The user's natural language request
            phone_numbers: List of phone numbers to call
            business_names: Optional mapping of phone numbers to business names

        Returns:
            Dict with parsed context including task description and guidance
        """
        business_info = ""
        if business_names:
            business_list = [f"{phone}: {name}" for phone, name in business_names.items()]
            business_info = f"\n\nBusiness information provided:\n" + "\n".join(business_list)

        prompt = f"""You are helping to prepare context for a voice agent that will make phone calls.

The user wants to call these numbers: {', '.join(phone_numbers)}{business_info}

User's request: "{user_request}"

Please analyze this request and create a structured context for the voice agent. Provide:
1. A clear, concise task description (1-2 sentences) that the agent should accomplish
2. Key questions or information the agent should gather
3. Any specific instructions or constraints
4. Suggested conversational approach
5. If business names are mentioned in the request or provided above, extract them for each phone number

Return your response as a JSON object with these fields:
- "task_description": Brief description of what the agent should accomplish
- "key_questions": List of key questions or information points to gather
- "instructions": Any specific instructions or constraints
- "conversational_approach": Guidance on tone and style for the conversation
- "business_mapping": Object mapping phone numbers to business names (if identified), e.g. {{"phone": "business name"}}

Keep it concise and actionable for a voice agent."""

        response = self.client.messages.create(
            model=self.model,
            max_tokens=1024,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        # Extract JSON from response
        content = response.content[0].text
        try:
            # Try to parse as JSON directly
            parsed = json.loads(content)
        except json.JSONDecodeError:
            # If not valid JSON, try to extract JSON from markdown code block
            import re
            json_match = re.search(r'```(?:json)?\s*(\{.*?\})\s*```', content, re.DOTALL)
            if json_match:
                parsed = json.loads(json_match.group(1))
            else:
                # Fallback: create structured response
                parsed = {
                    "task_description": user_request,
                    "key_questions": ["Gather information as requested"],
                    "instructions": "Be polite and professional",
                    "conversational_approach": "Natural and friendly"
                }

        return parsed

    def summarize_call_results(self, call_transcripts: List[Dict[str, Any]], user_request: str) -> str:
        """
        Generate a comprehensive summary from all call transcripts.

        Args:
            call_transcripts: List of call transcript objects with phone_number, status, and transcript
            user_request: Original user request for context

        Returns:
            Comprehensive summary string
        """
        # Format transcripts for Claude
        formatted_transcripts = []
        for call in call_transcripts:
            phone = call.get("phone_number", "Unknown")
            status = call.get("status", "unknown")
            transcript = call.get("transcript", [])

            if status == "completed" and transcript:
                conversation = []
                for msg in transcript:
                    role = msg.get("role", "unknown")
                    text = msg.get("text", "")
                    conversation.append(f"{role.capitalize()}: {text}")

                formatted_transcripts.append(
                    f"Call to {phone} (Status: {status}):\n" + "\n".join(conversation)
                )
            else:
                formatted_transcripts.append(
                    f"Call to {phone} (Status: {status}): {call.get('error', 'No transcript available')}"
                )

        transcript_text = "\n\n---\n\n".join(formatted_transcripts)

        prompt = f"""You are summarizing the results of multiple phone calls made by a voice agent.

Original request: "{user_request}"

Call transcripts:
{transcript_text}

Please provide a comprehensive summary that:
1. Briefly states what was requested
2. Summarizes the key information gathered from each call
3. Identifies any patterns, agreements, or conflicts across calls
4. Provides clear recommendations or next steps if applicable
5. Notes any calls that failed or had issues

Keep the summary clear, concise, and actionable. Format it in a way that's easy to read and understand."""

        response = self.client.messages.create(
            model=self.model,
            max_tokens=2048,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        return response.content[0].text


# Global instance (will be initialized in config)
llm_service: LLMService = None


def get_llm_service() -> LLMService:
    """Get the global LLM service instance."""
    if llm_service is None:
        raise RuntimeError("LLM service not initialized. Call init_llm_service first.")
    return llm_service


def init_llm_service(api_key: str):
    """Initialize the global LLM service instance."""
    global llm_service
    llm_service = LLMService(api_key)
