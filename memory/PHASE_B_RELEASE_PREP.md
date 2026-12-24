# Phase B release preparation — 23/24 Dec 2026 (nothing sent, deployed or switched on)

## A. Emergent Support inquiry (DRAFT — for director review and submission)
Subject: AI Advocate (job c12aebe9…) — provider keys, caching, backups, deletion-record isolation, MCP and data-processing terms

1. Can we use our own Anthropic, OpenAI and Google keys (Custom LLM Keys) in **production**? Are there extra Emergent fees?
2. With our own keys, are routing, provider fallback, Claude extended thinking, OpenAI/Gemini reasoning settings and our cross-provider verification calls preserved?
3. Is Anthropic prompt caching (`cache_control`) passed through? Are cached-token discounts actually applied and reported, both on the Universal Key and with our own keys?
4. Can AI provider spend be monitored separately from development and hosting credits, ideally per feature?
5. For Universal Key traffic, how long are prompts and responses retained by Emergent and by each provider? Do zero-retention or no-training terms apply?
6. Data residency: in which region are the app database, logs, backups and object storage held (UK/EU)?
7. **Backups:**
   - What is the maximum retention period of production database backups?
   - Can a restore bring back data older than 12 months?
   - Who can trigger a restore, and are we notified?
8. **Object storage isolation (potential incident, 22–24 Dec 2026):**
   - Our preview and production apps both call `/objstore/api/v1/storage/init` with the app's `EMERGENT_LLM_KEY`. Are the buckets/namespaces separate for preview and production deployments of the same job, or shared when the key is the same?
   - Can a preview environment read or overwrite an object written by production?
   - Can we get a separate credential or namespace per environment, so that neither environment can read or overwrite the other's objects?
   - We found preview and production sharing one deletion-record object. Can you confirm whether any other party or process could access it?
9. **Object storage deletion and versions:**
   - Is object deletion planned?
   - When an object is overwritten, are earlier versions retained? If so, for how long, and can they be purged?
10. Please send your DPA, subprocessor list and international-transfer mechanism (UK IDTA/Addendum).
11. **Clause 4.6:** our provider restriction currently prevents sending special-category, criminal-offence and other restricted personal data to AI providers. What additional contractual arrangements and safeguards would Emergent and the underlying providers need before such processing could be permitted? For example: a specific DPA addendum, zero-retention commitments, region guarantees, subprocessor commitments, audit rights, or a separately contracted provider. We are not assuming the restriction can simply be removed.
12. **Emergent for ChatGPT (https://mcp.emergent.sh/docs/chatgpt):**
    - Does it support existing jobs such as ours (list_jobs / send_message)?
    - Which ChatGPT plans are supported?
    - Can access be limited to read-only tools, or to specific jobs?
    - Do messages sent through it consume the same credits as in-app messages?
    - Can it trigger deployment, or access production data or secrets?

## B. OpenAI inquiry (DRAFT — for director review and submission)
Subject: Sign in with ChatGPT — commercial partner enquiry from AI Advocate Ltd (UK)

AI Advocate Ltd (UK legal-information technology company, company no. 16612244) would like information on joining Sign in with ChatGPT, both identity-only and plan-usage. Specifically:
1. Eligibility of a commercial UK legal-information service, and the application and approval process.
2. Any setup, monthly, per-user or per-login fees.
3. How customer-funded requests are billed, the applicable model and rate limits, and what happens when a customer's allowance is used up.
4. Whether we may continue charging for our specialist platform and premium features alongside customer-funded requests.
5. Whether customer-funded OpenAI usage can coexist with our use of other providers (Anthropic, Google).
6. Data-processing, retention and training terms, and any restrictions on legal-information use cases.
7. Secure account linking and disconnection, without loss of customer records or subscription access.
8. Whether identity-only sign-in can be enabled separately.
We confirm we would not access customers' ChatGPT conversations or memory.
