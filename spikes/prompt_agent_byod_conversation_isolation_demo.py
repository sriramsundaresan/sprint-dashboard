import argparse
import os
from dataclasses import dataclass, field
from typing import Dict, List, Protocol


try:
    from azure.ai.projects.models import PromptAgentDefinition

    HAS_PROMPT_AGENT_SDK = True
except ImportError:
    PromptAgentDefinition = dict  # type: ignore[assignment]
    HAS_PROMPT_AGENT_SDK = False


@dataclass
class ReadOnlyKnowledgeStore:
    name: str
    documents: Dict[str, str] = field(default_factory=dict)

    def retrieve(self, query: str) -> List[str]:
        query_lower = query.lower()
        return [
            f"{doc_id}: {content}"
            for doc_id, content in self.documents.items()
            if query_lower in content.lower()
        ]

    def upsert(self, key: str, value: str) -> None:
        raise PermissionError(
            f"Write blocked: '{self.name}' is configured as read-only BYOD knowledge store."
        )


@dataclass
class ConversationStore:
    name: str
    conversations: Dict[str, List[Dict[str, str]]] = field(default_factory=dict)

    def append_turn(self, conversation_id: str, role: str, text: str) -> None:
        self.conversations.setdefault(conversation_id, []).append(
            {"role": role, "text": text}
        )


class PromptAgentRunner(Protocol):
    def run(self, user_query: str, retrieved_context: List[str]) -> str:
        ...


@dataclass
class SimulatedPromptAgentRunner:
    agent_name: str

    def run(self, user_query: str, retrieved_context: List[str]) -> str:
        context_block = "\n".join(f"- {item}" for item in retrieved_context) or "- none"
        return (
            f"[{self.agent_name}] Prompt-agent response.\n"
            f"Question: {user_query}\n"
            f"Retrieved context:\n{context_block}"
        )


def build_prompt_agent_definition() -> object:
    instructions = (
        "You are a Foundry Prompt Agent for enterprise RAG. "
        "Answer only from provided retrieved context and cite document IDs."
    )
    if HAS_PROMPT_AGENT_SDK:
        return PromptAgentDefinition(
            name="byod-rag-prompt-agent",
            description="Demo prompt agent for BYOD retrieval with external conversation persistence",
            instructions=instructions,
        )

    return {
        "name": "byod-rag-prompt-agent",
        "description": "Demo prompt agent for BYOD retrieval with external conversation persistence",
        "instructions": instructions,
        "note": "Install azure-ai-projects to construct real PromptAgentDefinition objects.",
    }


def process_chat_turn(
    user_query: str,
    conversation_id: str,
    knowledge_store: ReadOnlyKnowledgeStore,
    conversation_store: ConversationStore,
    prompt_agent_runner: PromptAgentRunner,
) -> str:
    retrieved_context = knowledge_store.retrieve(user_query)
    response = prompt_agent_runner.run(user_query, retrieved_context)

    conversation_store.append_turn(conversation_id, "user", user_query)
    conversation_store.append_turn(conversation_id, "assistant", response)

    return response


def require_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def print_live_mode_guidance() -> None:
    _ = require_env("AZURE_FOUNDRY_PROJECT_ENDPOINT")
    _ = require_env("AZURE_PROMPT_AGENT_NAME")
    print("Live mode prerequisites satisfied.")
    print(
        "Use your deployed prompt agent runtime here, then keep conversation writes directed "
        "only to your application conversation Cosmos DB."
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--live-foundry",
        action="store_true",
        help="Validate Foundry env prerequisites for real prompt-agent runtime wiring.",
    )
    args = parser.parse_args()

    byod_store = ReadOnlyKnowledgeStore(
        name="byod-cosmos-knowledge",
        documents={
            "doc-1": "Contoso PTO policy allows 20 days annual leave.",
            "doc-2": "Expense claims require receipt uploads within 30 days.",
        },
    )
    conversation_store = ConversationStore(name="app-cosmos-conversations")
    prompt_agent = SimulatedPromptAgentRunner(agent_name="byod-rag-prompt-agent")

    if args.live_foundry:
        print_live_mode_guidance()

    definition = build_prompt_agent_definition()
    print("Prompt agent definition prepared:")
    print(definition)

    user_query = "expense claims"
    conversation_id = "conv-001"
    answer = process_chat_turn(
        user_query=user_query,
        conversation_id=conversation_id,
        knowledge_store=byod_store,
        conversation_store=conversation_store,
        prompt_agent_runner=prompt_agent,
    )

    print("\nAssistant response:")
    print(answer)
    print("\nStored conversation turns (app store only):")
    print(conversation_store.conversations[conversation_id])

    print("\nAttempting forbidden write to BYOD store...")
    try:
        byod_store.upsert("conv-001", "this should never be written")
    except PermissionError as exc:
        print(f"Expected failure: {exc}")


if __name__ == "__main__":
    main()
