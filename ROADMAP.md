# Roadmap

Committed public work. Each item closes in the release that ships it.

- **R1** Keep a discovery log of candidates a refresh's Discovery phase surfaced but did not add to a shard, each with its verdict (fold into an existing shard, new domain, or a different skill) and reason, so the next refresh does not re-evaluate them from scratch. Done when: a real refresh records at least one non-adopted candidate in the log and the refresh protocol tells the next sweep to read it.
- **R2** Publish annotated demo runs (a US purchase, a Chinese-marketplace purchase, a cross-border purchase and a wait-for-a-sale call) built from synthetic records, showing what a good report looks like. Done when: each demo's report passes every applicable guardrail and the README links them.
- **R3** Write a positioning note for buyers choosing between this skill, a price-history MCP used directly and a conversational shopping assistant. Done when: the note states for each option what it covers and misses, with each claim checked against the current tool docs, and the README links it.
- **R4** Write a troubleshooting guide for installation and source-connection failures (plugin install on Windows, MCP transport drops, a source that reports connected but returns nothing). Done when: every entry describes a failure seen in a real run, with the fix that resolved it.
