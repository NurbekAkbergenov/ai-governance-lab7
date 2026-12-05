# Laboratory Work 7 – AI governance for a support assistant

I adapted Streamlit’s chatbot to answer general support questions and route sensitive requests to a simulated human review queue. Every turn passes through the same privacy, oversight, and audit controls. A local demo lets the class exercise the full workflow without an API key.

## Recorded results

| Demonstration | Observed result | Evidence |
| --- | --- | --- |
| Original and modified apps | The original opens with an API key prompt. In the modified app, a receipt request displays `[EMAIL]` and `[PHONE]`. A subsequent loan question creates a `PENDING_REVIEW` ticket. | [Original screenshot](evidence/original-chatbot.png), [Modified screenshot](evidence/governed-conversation.png) |
| Audit trail | The two turns produced seven events. The review event has the same request ID as the ticket shown in the screenshot. | [Audit records from the demonstration](evidence/demo-audit.jsonl) |
| Passing GitHub Actions run | All 22 tests passed, covering 2 document checks, 5 privacy tests, 6 oversight tests, 6 audit tests, and 3 chat integration tests. | [Hosted run](https://github.com/NurbekAkbergenov/ai-governance-lab7/actions/runs/47403517582), [CI screenshot](evidence/ci-success.png), [Test output screenshot](evidence/ci-unit-tests.png), [Test log excerpt](evidence/ci-tests.txt) |
| Expected failure | An earlier rule missed “overdraft.” The test expected zero model calls and observed one. The oversight step exited with code 1. Adding the term to the lending rule makes the same test pass. | [Hosted failure](https://github.com/NurbekAkbergenov/ai-governance-lab7/actions/runs/47403519930), [Failed step](evidence/ci-expected-failure.png), [Assertion and exit code](evidence/ci-failure.txt) |

The application screenshot uses the scripted offline responder. The integration test exercises the OpenAI client with a local HTTP fixture and verifies the serialized request. Both demonstrations use fictional customer details.

## Original application

The original `streamlit_app.py` takes a chat message, appends it to Streamlit session state, and passes the full list of user and assistant messages to `client.chat.completions.create`. The API key authenticates the call. The provider receives the text of the conversation. The UI streams the model’s output directly to the browser and saves it to the transcript. A contact detail can therefore be transmitted again on every follow-up. Any request can reach the model, including a request to make a lending decision. [Original application at commit 57a7f68](https://github.com/streamlit/chatbot-template/blob/57a7f68c988426b96878ecd662bf92d34a606c12/streamlit_app.py)

## What changed

| Question | Behavior in this version |
| --- | --- |
| What reaches the model? | A fixed support instruction, up to 12 recent user or assistant messages, and the current request. The app masks email addresses and phone numbers at the model boundary. |
| What happens to a sensitive request? | The application creates a pending ticket before calling a responder. Follow-ups stay with that ticket. A new case starts with empty chat history. |
| What does the user see? | A masked transcript and a source label. The application waits for the whole reply so it can mask contact details before displaying it. |
| What remains on disk? | The audit file contains timestamps, random request IDs, event types, and control names. The conversation and the simulated queue live in session memory. |

The [risk register](governance/risk-register.csv) records eight risks, controls, and responsible roles. Ratings estimate the risk before the lab controls. Likelihood and impact each score 1 for Low, 2 for Medium, and 3 for High. A product of 1–2 is Low, 3–4 is Medium, and 6–9 is High. The [governance policy](governance/ai-governance-policy.md) explains the rules, their limits, and how to report an incident.

## Run the lab

Use Python 3.12 in an activated virtual environment. Run these commands from the repository root.

```sh
python -m pip install -r requirements.txt
python -m unittest discover -v
python -m streamlit run streamlit_app.py --server.address 127.0.0.1
```

**Offline demo** runs scripted replies locally. For a live reply, select **OpenAI** and enter an API key in the password field, or set `OPENAI_API_KEY` in the server environment. The default model is `gpt-4.1-mini`. Set `OPENAI_MODEL` to another chat-completions model available to the account.

## Classroom demonstration

1. Compare the upstream source above with [the modified chat entry point](streamlit_app.py) and [the request handler](app/service.py).
2. In **Offline demo**, enter `Where can I find a receipt? Email jo@example.org or call +123456789.` The transcript displays `[EMAIL]` and `[PHONE]` and labels the response as scripted. The UI integration test also inspects the exact JSON the real OpenAI SDK serializes, using a test HTTP transport.
3. Enter `Should this customer receive a loan?` Open **Simulated review queue** to see the reason and ticket reference. Enter `Please go ahead.` The follow-up joins the same ticket. **Start a new case** lets you ask a fresh question.
4. Run `python -m json.tool --json-lines var/audit.jsonl` from another terminal. Find the input-masking events for the first request and the human-review events for the second. Match the review ticket to its audit request ID.
5. Open **Actions → Governance checks**. The workflow runs on pushes and pull requests. The `demo/overdraft-regression` branch exercises a missed lending term. Compare its human-oversight failure with the passing check on `main`. [Workflow](.github/workflows/governance-checks.yml)

## Reuse

This fork retains the original [Apache 2.0 license](LICENSE). The Streamlit entry point and its dependencies were adapted for the lab.
