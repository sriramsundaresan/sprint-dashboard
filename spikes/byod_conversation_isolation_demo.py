from dataclasses import dataclass, field
from typing import Dict, List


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


def process_chat_turn(
    user_query: str,
    conversation_id: str,
    knowledge_store: ReadOnlyKnowledgeStore,
    conversation_store: ConversationStore,
) -> str:
    matches = knowledge_store.retrieve(user_query)
    response = (
        "Found BYOD context:\n- " + "\n- ".join(matches)
        if matches
        else "No BYOD context found."
    )

    conversation_store.append_turn(conversation_id, "user", user_query)
    conversation_store.append_turn(conversation_id, "assistant", response)

    return response


def main() -> None:
    byod_store = ReadOnlyKnowledgeStore(
        name="byod-cosmos-knowledge",
        documents={
            "doc-1": "Contoso PTO policy allows 20 days annual leave.",
            "doc-2": "Expense claims require receipt uploads within 30 days.",
        },
    )
    conversation_store = ConversationStore(name="app-cosmos-conversations")

    user_query = "expense claims"
    conversation_id = "conv-001"

    answer = process_chat_turn(
        user_query=user_query,
        conversation_id=conversation_id,
        knowledge_store=byod_store,
        conversation_store=conversation_store,
    )

    print("Assistant response:")
    print(answer)
    print("\nStored conversation turns:")
    print(conversation_store.conversations[conversation_id])

    print("\nAttempting forbidden write to BYOD store...")
    try:
        byod_store.upsert("conv-001", "this should never be written")
    except PermissionError as exc:
        print(f"Expected failure: {exc}")


if __name__ == "__main__":
    main()
