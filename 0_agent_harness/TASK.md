# Agent Harness

## Problem Description

Our agent has the job to use to triage incoming support tickets.  

Tickets are stored in the Helpdesk SDK (Software Development Kit).
They need to be triaged (category, priority) and answered with a customer reply (always using a knowledge base), and then marked at resolved.

Some tickets cannot be resolved by an agent and need human escalation.
Just ignore the error in this task whenever it comes up!

## Task Definition

Our junior AI developer has already created an initial agent.  
It only triages the ticket, but doesn't reply to the customer, neither marks it as resolved.

1. Understand how the agent currently works. Use the debugger to understand the prompts and their role.

2. Rebuild the Agent in the following way:
    1. An agent run now encompasses ONE ticket instead of all at once. Sequentialize the runs.
    2. The agent uses tools to integrate the Helpdesk SDK instead of putting the ticket info into the prompt.

3. (Optional) write the progress during agent execution to the CLI using either a tool or tqdm.

## Hints

* Use `infrastrucure.tool.SafeTool` which catches Exceptions and inherits from `pydantic_ai.tool.Tool`.
* The (system) prompt can influence tool call order. This is not guaranteed though!