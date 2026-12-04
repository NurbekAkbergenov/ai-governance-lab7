# AI governance policy

## Purpose and Scope

The assistant helps users find general customer support information, such as where to look for a receipt. The lab uses synthetic conversations. It has no access to customer records or authority to approve credit, employment, or insurance decisions. The application maintainer owns the code and the support lead owns the decision to refer a case.

## Data Protection

Before a message enters the review queue or the model request, the application replaces common email addresses with `[EMAIL]` and phone numbers with `[PHONE]`. It checks the most recent 12 history messages again when constructing the model request, and masks the complete model reply before displaying or storing it in the conversation.

The patterns cover common written formats. Names, street addresses, credentials and numbers written in words can pass through. Long numeric order references may also be masked. Use fictional data. Supply a provider key through the password field or the server environment. In live mode the SDK uses the key for authentication and sets `store=False` on the completion request. Provider-side retention is governed separately.

## Human Oversight

The app refers requests that match its English rules for lending and credit, hiring and termination, insurance, or an explicit request for a human. It routes informational questions containing a covered term conservatively. Other languages and unfamiliar phrasing can escape these rules.

The app creates a `PENDING_REVIEW` ticket with a random reference, reason, and masked request. Follow-ups join the same ticket and skip model generation. Starting a new case clears the active conversation and preserves the queued ticket in the current session. The queue simulates a handoff for the lab. It expires with the Streamlit session. An individual decision belongs to an authorized human reviewer.

## Transparency

The interface identifies the selected response source. Live model replies carry the label “AI-generated reply” and the local demonstration uses “Scripted demo reply.” A referral shows its pending status and case reference. Switching sources begins a fresh conversation, so a user can try the local demo before deciding to send any sample to OpenAI.

## Audit Logging

Each record in `var/audit.jsonl` contains a UTC timestamp, event type, and random request ID. A control event can also name the fixed control. Events cover receipt of the request, masking, referral, a governance control firing, AI generation, a scripted demo reply, and provider failure. The schema excludes free-text messages, model output, credentials, and customer identity. The first request ID for a referral is also its case reference.

If the audit destination fails, processing stops and the app withholds the turn. The lab operator controls access to the log directory and removes lab records after assessment. Session transcripts and review cases stay in memory. The event file persists until removed. The operator must manage access and retention separately for a shared deployment.

## Incident Reporting

Privately contact the lab instructor or repository maintainer through the course channel if a contact detail reaches the model, a sensitive decision receives an automated answer, or an audit event is missing. Include the time, case reference if available, expected behavior, and a fictional example that reproduces the issue. Keep real conversations and credentials out of reports.

The maintainer should suspend affected live use, inspect the event types around the reported time, correct the rule or integration, and add a regression test. The support lead checks the original example before live use resumes. If a real key was disclosed, its owner should revoke and replace it.
