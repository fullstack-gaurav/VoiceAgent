"""Query-mode router: route_query(text, history) -> 'naive'|'local'|'global'|'hybrid'|'mix'|'bypass'.
Rules first (greetings -> bypass, summaries -> global), small-LLM fallback.
"""
