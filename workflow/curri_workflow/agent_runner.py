from pydantic import BaseModel

from mistralai import agents

AGENT_NAME = "lehrplan-ingestion-agent"


async def run_structured(
    prompt: str,
    output_type: type[BaseModel],
    key: str,
) -> BaseModel:
    agent = agents.Agent.load_from(agent_name=AGENT_NAME)
    session = await agent.start_session(idempotency_key=key)
    state = await session.run(
        prompt,
        output_type=output_type,
        idempotency_key=f"{key}:turn",
    )
    if isinstance(state, agents.Busy):
        state = await state.turn.result(output_type=output_type)

    if isinstance(state, agents.Completed):
        if isinstance(state.output, output_type):
            return state.output
        if state.text:
            return output_type.model_validate_json(state.text)
        raise RuntimeError("Der Agent hat keine strukturierte Antwort geliefert")
    if isinstance(state, agents.Failed):
        raise RuntimeError(f"Agent-Turn fehlgeschlagen: {state.error}")
    raise RuntimeError(f"Agent-Turn endete mit {type(state).__name__}")
