import json
import uuid
import asyncio
from typing import AsyncGenerator, Optional, List, Dict, Any

from backend.agent.planner import generate_plan
from backend.agent.reasoner import reason_next_action
from backend.agent.executor import executor
from backend.agent.validator import validator
from backend.rag.vector_store import vector_store
from backend.database.session import AsyncSessionLocal
from backend.database.models import ToolExecutionLog, Message
from backend.models.chat import ToolStepEvent
from backend.api.file_router import eager_uploaded_files_queue, chat_uploaded_files_store

MAX_ITERATIONS = 5
STEP_TIMEOUT_SECONDS = 60.0

class AgentTurnContext:
    def __init__(self, chat_id: str, turn_id: str, user_message: str):
        self.chat_id = chat_id
        self.turn_id = turn_id
        self.user_message = user_message
        self.plan: Optional[str] = None
        self.messages_history: List[Dict[str, Any]] = []
        self.citations: List[str] = []

class AgentLoop:
    async def run_chat_loop(
        self,
        chat_id: str,
        user_message: str,
        turn_id: Optional[str] = None,
        pre_approved_conf_id: Optional[str] = None
    ) -> AsyncGenerator[str, None]:
        current_turn_id = turn_id or str(uuid.uuid4())
        context = AgentTurnContext(chat_id=chat_id, turn_id=current_turn_id, user_message=user_message)

        # 1. CHECK & INJECT EAGERLY INGESTED UPLOADED FILES FOR THIS SESSION
        uploaded_files_to_inject = []
        if eager_uploaded_files_queue:
            while eager_uploaded_files_queue:
                uploaded_files_to_inject.append(eager_uploaded_files_queue.pop(0))
        elif context.chat_id in chat_uploaded_files_store:
            uploaded_files_to_inject = list(chat_uploaded_files_store[context.chat_id])

        for uf in uploaded_files_to_inject:
            file_path = uf["path"]
            if file_path not in context.citations:
                context.citations.append(file_path)

            injected_block = (
                f'[Content of uploaded file "{uf["filename"]}" ({file_path}), already read and available — '
                f'do not search for this file, use this content directly]:\n{uf["text"]}'
            )

            context.messages_history.append({
                "role": "user",
                "content": injected_block
            })

            yield self._format_sse("file_ingested", ToolStepEvent(
                turn_id=context.turn_id,
                step_type="file_ingested",
                tool_name="read_file",
                tool_args={"path": file_path},
                tool_result={"filename": uf["filename"], "text_length": len(uf["text"])},
                reasoning=f"Ingested uploaded document '{uf['filename']}' ({len(uf['text'])} chars extracted)."
            ))

        # 2. PLANNER STEP
        yield self._format_sse("plan", ToolStepEvent(
            turn_id=context.turn_id,
            step_type="plan",
            reasoning="Analyzing user request and formulating execution plan..."
        ))

        context.plan = await generate_plan(context.user_message)
        await self._log_step(context.chat_id, step_type="plan", reasoning=context.plan)

        yield self._format_sse("plan_ready", ToolStepEvent(
            turn_id=context.turn_id,
            step_type="plan",
            reasoning=f"Plan generated:\n{context.plan}"
        ))

        # 3. RAG CONTEXT RETRIEVAL
        rag_results = vector_store.search(context.user_message, top_k=3)
        context_str = ""
        if rag_results:
            context_str = "\n".join([f"Source [{r['file_path']}]: {r['chunk_text']}" for r in rag_results])
            for r in rag_results:
                if r['file_path'] not in context.citations:
                    context.citations.append(r['file_path'])

        prompt_content = f"User Request: {context.user_message}"
        if context_str:
            prompt_content += f"\n\nRetrieved Workspace Context:\n{context_str}"

        context.messages_history.append({"role": "user", "content": prompt_content})

        # 4. REASONING & TOOL LOOP
        iteration = 0
        final_answer = ""

        while iteration < MAX_ITERATIONS:
            iteration += 1

            yield self._format_sse("reasoning_start", ToolStepEvent(
                turn_id=context.turn_id,
                step_type="reason",
                reasoning=f"Gemma thinking (Iteration {iteration}/{MAX_ITERATIONS})..."
            ))

            try:
                res = await asyncio.wait_for(
                    reason_next_action(context.messages_history, plan=context.plan),
                    timeout=STEP_TIMEOUT_SECONDS
                )
            except asyncio.TimeoutError:
                error_msg = f"Step iteration {iteration} timed out after {STEP_TIMEOUT_SECONDS}s."
                await self._log_step(context.chat_id, step_type="error", reasoning=error_msg)
                yield self._format_sse("error", ToolStepEvent(
                    turn_id=context.turn_id,
                    step_type="error",
                    reasoning=f"Reasoning step timed out after {STEP_TIMEOUT_SECONDS} seconds. Synthesizing available results."
                ))
                break

            if res.get("status") == "error":
                error_msg = res.get("content", "Failed to communicate with LLM provider.")
                await self._log_step(context.chat_id, step_type="error", reasoning=error_msg)
                yield self._format_sse("connection_failed", ToolStepEvent(
                    turn_id=context.turn_id,
                    step_type="error",
                    reasoning=error_msg,
                    tool_result={
                        "error_type": res.get("error_type", "connection_failed"),
                        "last_error": res.get("last_error", ""),
                        "debug_payload": res.get("debug_payload", "")
                    }
                ))
                return

            reasoning_text = res.get("content", "")
            tool_calls = res.get("tool_calls", [])

            if reasoning_text:
                yield self._format_sse("reasoning_step", ToolStepEvent(
                    turn_id=context.turn_id,
                    step_type="reason",
                    reasoning=reasoning_text
                ))

            if not tool_calls:
                final_answer = reasoning_text
                break

            for tool_call in tool_calls:
                t_name = tool_call.get("name")
                t_args = tool_call.get("arguments", {})

                yield self._format_sse("tool_call_start", ToolStepEvent(
                    turn_id=context.turn_id,
                    step_type="tool_call_start",
                    tool_name=t_name,
                    tool_args=t_args,
                    reasoning=f"Calling tool `{t_name}` with parameters: {json.dumps(t_args)}"
                ))

                exec_res = await executor.execute_tool(t_name, t_args, pre_approved_id=pre_approved_conf_id)
                status = exec_res.get("status")

                if status == "confirmation_required":
                    conf_id = exec_res.get("confirmation_id")
                    await self._log_step(
                        context.chat_id, step_type="tool_confirmation",
                        tool_name=t_name, tool_args=t_args, destructive=True
                    )
                    yield self._format_sse("confirmation_required", ToolStepEvent(
                        turn_id=context.turn_id,
                        step_type="confirmation_required",
                        tool_name=t_name,
                        tool_args=t_args,
                        destructive=True,
                        confirmation_id=conf_id,
                        reasoning=f"Destructive operation '{t_name}' requires confirmation."
                    ))
                    return

                tool_result_obj = exec_res.get("result")
                valid, feedback = validator.validate(tool_result_obj)

                if tool_result_obj and tool_result_obj.citations:
                    for cite in tool_result_obj.citations:
                        if cite not in context.citations:
                            context.citations.append(cite)

                result_payload = tool_result_obj.model_dump() if tool_result_obj else {"error": "No result object"}
                await self._log_step(
                    context.chat_id, step_type="tool_call_result",
                    tool_name=t_name, tool_args=t_args, tool_result=result_payload
                )

                yield self._format_sse("tool_call_result", ToolStepEvent(
                    turn_id=context.turn_id,
                    step_type="tool_call_result",
                    tool_name=t_name,
                    tool_args=t_args,
                    tool_result=result_payload,
                    reasoning=f"Tool `{t_name}` returned: {json.dumps(result_payload.get('data'))[:200]}"
                ))

                context.messages_history.append({
                    "role": "assistant",
                    "content": f"Tool Call: {t_name}({json.dumps(t_args)})"
                })
                context.messages_history.append({
                    "role": "tool",
                    "content": f"Tool Output from {t_name}: {json.dumps(result_payload)} Validation: {feedback}"
                })

        # 5. FINAL RESPONSE GENERATION & TERMINAL EVENT GUARANTEE
        if not final_answer:
            if context.messages_history:
                try:
                    final_res = await asyncio.wait_for(
                        reason_next_action(context.messages_history),
                        timeout=STEP_TIMEOUT_SECONDS
                    )
                    final_answer = final_res.get("content", "")
                except Exception:
                    pass

            if not final_answer:
                final_answer = f"Completed agent search workflow after {iteration} steps. Please see execution log for details."

        # Filter citations strictly to user/system documents opened during THIS turn
        clean_citations = [c for c in context.citations if c and not c.endswith(".py") and "agent_loop" not in c]

        try:
            async with AsyncSessionLocal() as db:
                asst_msg_id = str(uuid.uuid4())
                asst_msg = Message(
                    id=asst_msg_id,
                    chat_id=context.chat_id,
                    role="assistant",
                    content=final_answer,
                    citations={"files": clean_citations}
                )
                db.add(asst_msg)
                await db.commit()
        except Exception as db_err:
            print(f"[DB Error] Failed to persist assistant message: {db_err}")

        yield self._format_sse("final_response", ToolStepEvent(
            turn_id=context.turn_id,
            step_type="final_response",
            reasoning=final_answer,
            citations=clean_citations
        ))

    def _format_sse(self, event_name: str, payload: ToolStepEvent) -> str:
        return f"event: {event_name}\ndata: {payload.model_dump_json()}\n\n"

    async def _log_step(
        self,
        chat_id: str,
        step_type: str,
        tool_name: Optional[str] = None,
        tool_args: Optional[dict] = None,
        tool_result: Optional[dict] = None,
        reasoning: Optional[str] = None,
        destructive: bool = False
    ):
        try:
            async with AsyncSessionLocal() as db:
                log_id = str(uuid.uuid4())
                log_entry = ToolExecutionLog(
                    id=log_id,
                    chat_id=chat_id,
                    step_type=step_type,
                    tool_name=tool_name,
                    tool_args=tool_args,
                    tool_result=tool_result,
                    reasoning=reasoning,
                    destructive=destructive
                )
                db.add(log_entry)
                await db.commit()
        except Exception as e:
            print(f"[Log Error] Failed to log step to database: {e}")

agent_loop = AgentLoop()
