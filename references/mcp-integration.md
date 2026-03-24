# alphaXiv MCP integration notes

Use alphaXiv MCP as the evidence layer, not as diagnostic authority.

## Suggested flow

1. From top 1-3 hypotheses, generate query set:
   - mechanism query
   - differential query
   - test-utility query
2. Retrieve papers with:
   - `agentic_paper_retrieval` (broad)
   - `full_text_papers_search` (targeted)
3. For selected papers:
   - extract structured content (`get_paper_content`)
   - answer specific questions (`answer_pdf_queries`)
4. Output balanced evidence:
   - supporting papers
   - contradictory/neutral papers
   - confidence grade

## Minimal evidence block

- claim
- source(s)
- strength (high/medium/low)
- limitation

## Safety

- Never claim causality without strong evidence.
- Prefer language: "associated with", "may contribute", "requires confirmatory testing".
