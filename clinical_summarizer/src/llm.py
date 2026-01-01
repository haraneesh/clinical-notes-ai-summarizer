from typing import Any, List, Optional, Mapping
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage, AIMessage
from langchain_core.outputs import ChatResult, ChatGeneration
from pydantic.v1 import Field #, PrivateAttr
import requests
import os

class AthenaGPTLLM(BaseChatModel):
    model_name: str = Field(default="gpt-4.1-mini-2025-04-14", alias="model")
    api_key: str = Field(default="")
    base_url: str = Field(default="https://athenagpt-uat.tools.athenahealth.com/api/public/completion")
    
    # Needs to be a Pydantic model
    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Any = None,
        **kwargs: Any,
    ) -> ChatResult:
        
        # 1. Parse Messages
        # Athena API expects 'instructions' (System) and 'message' (User)
        # We need to concatenate history if necessary, but CrewAI agents usually
        # send a System message (role/goal) and a Human message (task).
        
        instructions = "You are a helpful AI assistant."
        user_message_parts = []
        
        for m in messages:
            if isinstance(m, SystemMessage):
                instructions = m.content
            elif isinstance(m, HumanMessage):
                user_message_parts.append(m.content)
            elif isinstance(m, AIMessage):
                # If there's partial history, we might append it as context
                # "Assistant: {content}"
                user_message_parts.append(f"Previously said: {m.content}")
        
        # Join user messages into one string if multiple
        final_message = "\n\n".join(user_message_parts)
        
        if not final_message:
            final_message = "Proceed."

        # 2. Prepare Request
        headers = {
            "api-key": self.api_key,
            "Accept": "application/json"
        }
        
        params = {
            "model": self.model_name,
            "instructions": instructions,
            "message": final_message,
            "temperature": kwargs.get("temperature", 0.0)
        }
        
        # 3. Call API
        try:
            # Revert to GET - diagnostic showed POST is not supported on /public/completion
            # Section-based extraction in main.py will keep the URI under the length limit
            response = requests.get(
                self.base_url, 
                headers=headers, 
                params=params, 
                timeout=60
            )
            response.raise_for_status()
            data = response.json()
            
            # 4. Extract content
            # Response: { "data": { "gptResponseContent": "..." } }
            content = data.get("data", {}).get("gptResponseContent", "")
            
            if not content:
                content = "Error: Empty response from Athena API."

        except Exception as e:
            content = f"Error calling Athena API: {str(e)}"

        # 5. Return Result
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=content))])

    @property
    def _llm_type(self) -> str:
        return "athena-gpt"
