<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/card-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/card-light.svg">
  <img src="./assets/card-light.svg" alt="kr0wd@systems: AI Systems and Backend Engineer" width="900">
</picture>

### Selected AI & Distributed Systems

| System | Stack | Primitives and guarantees |
| :--- | :--- | :--- |
| [OpsPilot](https://github.com/Kr0wd/OpsPilot) | FastAPI, LangGraph, PostgreSQL | Incident investigation where a hypothesis citing no real evidence id is discarded and shown as a gap. Only an approver token can execute a recovery, once, from an allow-listed catalog. The audit log is protected by database triggers. |
| [AegisGraph](https://github.com/Kr0wd/AegisGraph) | FastAPI, LangGraph, pgvector | Threat-intel investigation with evidence, verdict and narrative kept separate. The verdict comes from deterministic rules (`risk-v1`), never the LLM. Submitted indicators pass an SSRF check. `audit_log` is append-only. |
| [ModelProof](https://github.com/Kr0wd/ModelProof) | FastAPI, Pydantic, SQLite or PostgreSQL | CI release gate scored by six deterministic evaluators, with no LLM judge. Baselines are validated before use. The gate exits `0`, `1`, `2` or `3`. `REAL_MAX_CALLS` caps HTTP requests per run, retries included. |
| [StreamForge](https://github.com/Kr0wd/StreamForge) | Kafka, PostgreSQL, MLflow | Malformed events are parked in `events.dlq` with their reason. Offsets and events commit in one Postgres transaction. `Settings.validate()` rejects bad config before any connection. |

### Earlier & Foundational Work

<!-- FOUNDATIONAL:START -->
| Repository | Description | Language |
| :--- | :--- | :--- |
| [webguard-extension](https://github.com/Kr0wd/webguard-extension) | Browser extension that scores URLs for phishing and malware with a CNN-BiLSTM, SVM and XGBoost stacked ensemble behind a Flask inference server. | JavaScript |
| [cartoon-portfolio](https://github.com/Kr0wd/cartoon-portfolio) | Static HTML, CSS and JavaScript portfolio site showcasing graphic design work such as event posters and logos. | HTML |
| [taxule_tax](https://github.com/Kr0wd/taxule_tax) | Marketing site for Taxule built with Next.js 16, TypeScript and Tailwind. | TypeScript |
| [project-page-template](https://github.com/Kr0wd/project-page-template) | Single-file HTML template for writing up a project, with a screenshot carousel and notes sections. | HTML |
| [SS](https://github.com/Kr0wd/SS) | Two-pass assembler and macro processor lab programs in C, with symbol and opcode tables. | C |
| [algorush](https://github.com/Kr0wd/algorush) | React and Vite route-planning interface comparing cab, metro and bus options on a map. | JavaScript |
| [labcodes](https://github.com/Kr0wd/labcodes) | Operating-systems lab programs in C: CPU scheduling, paging, banker's algorithm and producer-consumer. | C |
| [Lab-Codes](https://github.com/Kr0wd/Lab-Codes) | Data structure programs in C (stacks, queues, linked lists, trees, graphs, sorting) and Java exercises. | C |
<!-- FOUNDATIONAL:END -->
