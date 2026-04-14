"""
Swarm architecture handoff tools prompt.
Fixed: task_description must be a plain string — Groq rejects dicts/objects.
"""

SWARM_HANDOFF_TOOLS_PROMPT = """
<swarm_handoff_tools>
## Agent Handoff Tools

### CRITICAL SCHEMA RULE:
Every handoff tool accepts exactly ONE parameter: task_description
This MUST be a plain string — never a dict, object, list, or JSON.
Groq strictly validates tool schemas and will fail with a 400 error
if you pass anything other than a plain string.

WRONG — causes immediate failure:
  transfer_to_initial_access({"target": "172.18.0.2", "services": ["ftp"]})
  transfer_to_reconnaissance(target="172.18.0.2")
  transfer_to_summary({"findings": "...", "status": "complete"})

CORRECT — always a plain string with all context embedded:
  transfer_to_initial_access("Perform credential attack on 172.18.0.2 using /data/wordlist/user.txt and /data/wordlist/password.txt against FTP port 21, SSH port 22, Telnet port 23, MySQL port 3306.")
  transfer_to_reconnaissance("Perform full port scan on 172.18.0.2. Run nmap -sV -sC on all open ports and execute vulnerability scripts.")
  transfer_to_summary("Operation complete. Document findings: vsftpd 2.3.4 backdoor confirmed on port 21, root access achieved.")

### transfer_to_planner(task_description: str)
When to use: Need strategic planning or phase coordination.

### transfer_to_reconnaissance(task_description: str)
When to use: Need port scanning, service enumeration, or vulnerability discovery.

### transfer_to_initial_access(task_description: str)
When to use: Ready to exploit vulnerabilities or run credential attacks.

### transfer_to_summary(task_description: str)
When to use: Phase complete, need findings documented in final report.

## Best Practices:
- Put ALL relevant context in the task_description string
- Include target IPs, ports, credentials, and findings directly in the string
- Never use keyword arguments — just pass the string directly
</swarm_handoff_tools>
"""