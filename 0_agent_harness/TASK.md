# Agent Harness

## Problem Description

Our agent has the job to use to triage incoming support tickets.  
Luckily, our Helpdesk is super modern and has its own Software Development Kit (SDK) which we can wrap.

Tickets are stored in the Helpdesk SDK, need to be triaged, answered with a customer reply (use the knowledge base), and then resolved.
Replies must come from knowledge-base hits; if the KB has nothing useful, the agent should say it does not know what to do (no invented steps).
Some tickets cannot be resolved by an agent and need human escalation. Just ignore the error in this task!

Resolve requires a non-empty reply — call `write_reply` before `resolve_ticket`.

## Task Definition

Our junior AI developer created an agent that uses prompts and JSON outputs to perform the task.  
It works so far, but it stops after triage and doesn't resolve it. Also we are not sure how well it scales.

1. Understand how the agent currently works. Use the debugger to understand the prompts and their role.

2. Rebuild the Agent in the following way:
    1. An agent run now encompasses ONE ticket, not all at once. Sequentialize the runs.
    2. The agent uses tools to integrate the Helpdesk SDK instead of putting the ticket info into the prompt.

3. (Optional) write the progress during agent execution to the CLI using either a tool or tqdm.

## Hints

* Use `infrastrucure.tool.SafeTool` which catches Exceptions and inherits from `pydantic_ai.tool.Tool`.
* The (system) prompt can influence tool call order. This is not guaranteed though!