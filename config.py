"""
=============================================================================
CONFIG — LLM and pipeline settings for the quality agent
=============================================================================

What this file does:
    Stores all settings in one place. Two LLM backends available:
        1. Hivemind (RISE server) — Qwen3.5-9B, runs remotely, faster
        2. Ollama (local)         — Qwen2.5-Coder-7B, runs on your Mac

    Change ACTIVE_LLM to switch between them.
    Everything else in the pipeline stays the same.

How to use:
    from config import call_llm, PIPELINE_CONFIG
    response = call_llm("your prompt here")
=============================================================================
"""

import requests
import json


# ---------------------------------------------------------------------------
# WHICH LLM TO USE — change this one line to switch backends
# ---------------------------------------------------------------------------
# "hivemind" = RISE Hivemind server (Qwen3.5-9B, remote, needs VPN/network)
# "ollama"   = Local Ollama on your Mac (Qwen2.5-Coder-7B, needs Ollama running)
# ---------------------------------------------------------------------------

ACTIVE_LLM = "hivemind"


# ---------------------------------------------------------------------------
# HIVEMIND CONFIGURATION (RISE server)
# ---------------------------------------------------------------------------
# Qwen3.5-9B running on RISE's Hivemind infrastructure.
# Uses the OpenAI-compatible API format (vLLM server).
# Requires network access to vllm.hivemind.internal.
#
# enable_thinking=False prevents the model from returning null content
# (Qwen3.5 has a "thinking mode" that breaks normal responses).
# ---------------------------------------------------------------------------

HIVEMIND_CONFIG = {
    "base_url": "http://vllm.hivemind.internal/v1",
    "model": "cyankiwi/Qwen3.5-9B-AWQ-BF16-INT4",
    "api_key": "73528f248b9dd6bd73910704e4d7e18389987ec5dfefe7f0",
    "temperature": 0.1,          # low = consistent metric selection
    "max_tokens": 4096,          # enough for full quality reports
    "timeout": 120,              # 2 minutes max wait
}


# ---------------------------------------------------------------------------
# OLLAMA CONFIGURATION (local on your Mac)
# ---------------------------------------------------------------------------
# Qwen2.5-Coder-7B running locally through Ollama.
# Needs Ollama installed and running: https://ollama.com
# Start the model first: ollama pull qwen2.5-coder:7b
#
# This is the fallback if Hivemind is unreachable.
# Slower than Hivemind but works without internet.
# ---------------------------------------------------------------------------

OLLAMA_CONFIG = {
    "base_url": "http://localhost:11434",
    "model": "qwen2.5-coder:7b",
    "temperature": 0.1,          # low = consistent metric selection
    "max_tokens": 4096,          # enough for full quality reports
    "timeout": 180,              # 3 minutes — local is slower than server
}


# ---------------------------------------------------------------------------
# LLM CALLER — sends a prompt to whichever backend is active
# ---------------------------------------------------------------------------
# This is the ONLY function the agents call.
# It figures out which backend to use and handles the API differences.
# If one backend fails, it tells you clearly what went wrong.
# ---------------------------------------------------------------------------

def call_llm(prompt):
    """
    Send a prompt to the active LLM backend and return its response.

    Args:
        prompt: the full prompt text (string)

    Returns:
        string: the model's response text
    """
    if ACTIVE_LLM == "hivemind":
        return _call_hivemind(prompt)
    elif ACTIVE_LLM == "ollama":
        return _call_ollama(prompt)
    else:
        print(f"[LLM ERROR] Unknown backend: {ACTIVE_LLM}")
        print(f"[LLM ERROR] Set ACTIVE_LLM to 'hivemind' or 'ollama' in config.py")
        return ""


def _call_hivemind(prompt):
    """
    Send a prompt to the RISE Hivemind server (OpenAI-compatible API).

    The Hivemind server uses vLLM which speaks the same language as OpenAI's API.
    We send a "chat completion" request with the prompt as a user message.
    """
    config = HIVEMIND_CONFIG

    # The URL for chat completions (OpenAI-compatible endpoint)
    url = f"{config['base_url']}/chat/completions"

    # The request body — tells the server which model to use and what to generate
    payload = {
        "model": config["model"],
        "messages": [
            {
                "role": "system",
                "content": "You are a Python code quality analyst. Respond precisely and follow the requested format exactly. /no_think"
            },
            {
                "role": "user",
                # /no_think appended to EVERY user message
                # Qwen3.5 thinking mode sometimes ignores the system message
                # but always respects /no_think at the end of the user prompt
                "content": prompt + "\n/no_think"
            }
        ],
        "temperature": config["temperature"],
        "max_tokens": config["max_tokens"],
        # CRITICAL: chat_template_kwargs must be at TOP LEVEL for vLLM
        # Putting it inside "extra_body" only works with the OpenAI Python client
        # but vLLM's raw API ignores extra_body — it needs this at the top level
        "chat_template_kwargs": {"enable_thinking": False},
    }

    # HTTP headers — the API key authenticates us with the server
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {config['api_key']}"
    }

    try:
        print(f"[LLM] Sending to Hivemind ({config['model']})...")
        print(f"[LLM] Prompt length: {len(prompt)} characters")

        # Send the request to the server
        response = requests.post(
            url,
            headers=headers,
            json=payload,
            timeout=config["timeout"]
        )

        # Check if the server returned an error
        if response.status_code != 200:
            print(f"[LLM ERROR] Hivemind returned status {response.status_code}")
            print(f"[LLM ERROR] Response: {response.text[:500]}")
            return ""

        # Parse the JSON response
        data = response.json()

        # Extract the model's text response
        # OpenAI format: data.choices[0].message.content
        choices = data.get("choices", [])
        if not choices:
            print("[LLM ERROR] Hivemind returned no choices")
            return ""

        content = choices[0].get("message", {}).get("content", "")

        # Handle the Qwen3.5 null content issue
        if content is None:
            # Try alternative fields where the response might be hiding
            # Qwen3.5 thinking mode sometimes puts content in different places
            message = choices[0].get("message", {})

            # Check if the answer is in 'reasoning_content' (some vLLM versions)
            content = message.get("reasoning_content", "")

            # Check if it's in the 'tool_calls' or other fields
            if not content:
                content = message.get("thinking", "")

            # If still null, the thinking mode truly swallowed the response
            if not content:
                print("[LLM WARNING] Hivemind returned null content (thinking mode issue)")
                print("[LLM WARNING] Try: 1) Check chat_template_kwargs at top level")
                print("[LLM WARNING]      2) Ensure /no_think is in system + user message")
                print("[LLM WARNING]      3) Try shorter prompt if possible")
                return ""

        print(f"[LLM] Received {len(content)} characters from Hivemind")
        return content

    except requests.exceptions.ConnectionError:
        print("[LLM ERROR] Cannot connect to Hivemind server")
        print("[LLM ERROR] Check: are you on the RISE network / VPN?")
        print(f"[LLM ERROR] URL: {url}")
        return ""

    except requests.exceptions.Timeout:
        print(f"[LLM ERROR] Hivemind timed out after {config['timeout']} seconds")
        return ""

    except Exception as e:
        print(f"[LLM ERROR] Unexpected error: {e}")
        return ""


def _call_ollama(prompt):
    """
    Send a prompt to the local Ollama server.

    Ollama has its own API format (different from OpenAI).
    We send a "generate" request with the prompt as a single string.
    """
    config = OLLAMA_CONFIG

    # The URL for Ollama's generate endpoint
    url = f"{config['base_url']}/api/generate"

    # The request body
    payload = {
        "model": config["model"],
        "prompt": prompt,
        "options": {
            "temperature": config["temperature"],
            "num_predict": config["max_tokens"],
        },
        "stream": False,  # wait for complete response, don't stream token by token
    }

    try:
        print(f"[LLM] Sending to Ollama ({config['model']})...")
        print(f"[LLM] Prompt length: {len(prompt)} characters")

        # Send the request to the local Ollama server
        response = requests.post(
            url,
            json=payload,
            timeout=config["timeout"]
        )

        # Check if Ollama returned an error
        if response.status_code != 200:
            print(f"[LLM ERROR] Ollama returned status {response.status_code}")
            print(f"[LLM ERROR] Response: {response.text[:500]}")
            return ""

        # Parse the JSON response
        data = response.json()

        # Extract the model's text response
        # Ollama format: data.response
        content = data.get("response", "")

        if not content:
            print("[LLM ERROR] Ollama returned empty response")
            return ""

        print(f"[LLM] Received {len(content)} characters from Ollama")
        return content

    except requests.exceptions.ConnectionError:
        print("[LLM ERROR] Cannot connect to Ollama")
        print("[LLM ERROR] Is Ollama running? Start it with: ollama serve")
        print(f"[LLM ERROR] URL: {url}")
        return ""

    except requests.exceptions.Timeout:
        print(f"[LLM ERROR] Ollama timed out after {config['timeout']} seconds")
        print("[LLM ERROR] The model might be too large for your hardware")
        return ""

    except Exception as e:
        print(f"[LLM ERROR] Unexpected error: {e}")
        return ""


# ---------------------------------------------------------------------------
# PIPELINE CONFIGURATION
# ---------------------------------------------------------------------------
# Settings that control how the agent pipeline behaves.
# These are the same across all 8 agents.
# ---------------------------------------------------------------------------

PIPELINE_CONFIG = {
    # Maximum iterations for iterative agents (5-8)
    # The LLM decides when to stop, this is just a safety cap
    "max_iterations": 5,

    # All 16 available metric IDs
    "all_metrics": [
        "M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8",
        "M9", "M10", "M11", "M12", "M13", "M14", "M15", "M16"
    ],

    # Default metrics if LLM fails to select any
    # Covers the 4 most universal checks: compile, quality, style, security
    "default_metrics": ["M16"],
}


# ---------------------------------------------------------------------------
# RAG CONFIGURATION
# ---------------------------------------------------------------------------
# Paths to the two RAG databases and search settings.
# Guidelines RAG = tool docs, PEP standards, OWASP, style guides
# Papers RAG    = 24 research papers from the SLR
#
# Both use the same retrieval stack:
#   Embedding: BAAI/bge-base-en-v1.5
#   Hybrid: 60% dense + 40% BM25
#   Reranker: cross-encoder/ms-marco-MiniLM-L-6-v2
# ---------------------------------------------------------------------------

RAG_CONFIG = {
    # Paths to the ChromaDB databases (update if your folders are elsewhere)
    "guidelines_db_path": "./chroma_guidelines_db",
    "papers_db_path": "./chroma_papers_db",

    # How many chunks to retrieve for each query
    "top_k": 5,
}


# ---------------------------------------------------------------------------
# RAG INSTANCES — loaded once, reused across all queries
# ---------------------------------------------------------------------------
# We use "lazy loading" — the RAG objects are created the FIRST time
# a search function is called, not when config.py is imported.
# This saves memory and startup time for agents that don't use RAG.
# ---------------------------------------------------------------------------

# These start as None and get created on first use
_guidelines_rag = None
_papers_rag = None


def _get_guidelines_rag():
    """
    Get or create the Guidelines RAG instance.
    Created only once — reused for all subsequent queries.
    """
    global _guidelines_rag

    # If already created, just return it
    if _guidelines_rag is not None:
        return _guidelines_rag

    try:
        # Import the Guidelines RAG class from your existing pipeline
        from rag_pipeline import GuidelinesRAG

        # Create the instance — this loads the embedding model and reranker
        print("[RAG] Loading Guidelines RAG...")
        _guidelines_rag = GuidelinesRAG(db_path=RAG_CONFIG["guidelines_db_path"])
        print(f"[RAG] Guidelines RAG loaded ({_guidelines_rag.collection.count()} chunks)")
        return _guidelines_rag

    except ImportError:
        print("[RAG ERROR] rag_pipeline.py not found. Is it in the same folder?")
        return None
    except Exception as e:
        print(f"[RAG ERROR] Failed to load Guidelines RAG: {e}")
        return None


def _get_papers_rag():
    """
    Get or create the Papers RAG instance.
    Created only once — reused for all subsequent queries.
    """
    global _papers_rag

    # If already created, just return it
    if _papers_rag is not None:
        return _papers_rag

    try:
        # Import the Papers RAG class from your existing pipeline
        from rag_papers import PapersRAG

        # Create the instance — this loads the embedding model and reranker
        print("[RAG] Loading Papers RAG...")
        _papers_rag = PapersRAG(db_path=RAG_CONFIG["papers_db_path"])
        print(f"[RAG] Papers RAG loaded ({_papers_rag.collection.count()} chunks)")
        return _papers_rag

    except ImportError:
        print("[RAG ERROR] rag_papers.py not found. Is it in the same folder?")
        return None
    except Exception as e:
        print(f"[RAG ERROR] Failed to load Papers RAG: {e}")
        return None


# ---------------------------------------------------------------------------
# RAG SEARCH FUNCTIONS — what the agents call
# ---------------------------------------------------------------------------
# These are the two functions agents import.
# They handle all the details: loading the RAG, running the query,
# and returning formatted context text ready for prompt injection.
#
# If the RAG isn't available (missing files, not ingested), they return
# an empty string instead of crashing.
# ---------------------------------------------------------------------------

def search_guidelines_rag(query, top_k=None):
    """
    Search the Guidelines RAG for relevant chunks.

    Args:
        query:  search query string (e.g., "subprocess security shell injection")
        top_k:  how many chunks to return (default: from RAG_CONFIG)

    Returns:
        string: formatted context text ready to inject into a prompt,
                or empty string if RAG is unavailable
    """
    if top_k is None:
        top_k = RAG_CONFIG["top_k"]

    # Get or create the RAG instance
    rag = _get_guidelines_rag()
    if rag is None:
        return ""

    try:
        # Use the existing query_for_context method
        # It returns formatted text like:
        #   [Source: python_pep8 | Category: style]
        #   <chunk text>
        #   ---
        #   [Source: bandit | Category: bandit]
        #   <chunk text>
        context = rag.query_for_context(query, top_k=top_k)
        print(f"[RAG] Guidelines search: '{query[:50]}...' → {top_k} chunks")
        return context

    except Exception as e:
        print(f"[RAG ERROR] Guidelines search failed: {e}")
        return ""


def search_papers_rag(query, top_k=None):
    """
    Search the Papers RAG for relevant chunks.

    Args:
        query:  search query string (e.g., "static analysis AI-generated code quality")
        top_k:  how many chunks to return (default: from RAG_CONFIG)

    Returns:
        string: formatted context text ready to inject into a prompt,
                or empty string if RAG is unavailable
    """
    if top_k is None:
        top_k = RAG_CONFIG["top_k"]

    # Get or create the RAG instance
    rag = _get_papers_rag()
    if rag is None:
        return ""

    try:
        # Use the existing query_for_context method
        context = rag.query_for_context(query, top_k=top_k)
        print(f"[RAG] Papers search: '{query[:50]}...' → {top_k} chunks")
        return context

    except Exception as e:
        print(f"[RAG ERROR] Papers search failed: {e}")
        return ""


# ---------------------------------------------------------------------------
# RAG QUERY GENERATOR — creates search queries from Python code
# ---------------------------------------------------------------------------
# Instead of sending raw code to the RAG, we extract key terms
# (imports, function names, patterns) to form a targeted query.
# This is deterministic — same code always produces the same query.
# No LLM involved. Used by all RAG agents (2, 3, 4, 6, 7, 8).
# ---------------------------------------------------------------------------

def generate_rag_query(code):
    """
    Extract key terms from Python code to build a RAG search query.

    Looks for:
        1. Import names (what libraries does the code use?)
        2. Function/class names (what does the code define?)
        3. Security-sensitive patterns (subprocess, pickle, eval, etc.)
        4. Complexity indicators (deep nesting, long functions)
        5. Style/documentation signals (missing docstrings, naming)

    The pattern detection is deterministic — no LLM involved.
    It scans the raw code text for known dangerous or notable patterns
    and adds domain-specific search terms so the RAG retrieves
    papers/guidelines from the RIGHT category (security, quality, etc.)

    Args:
        code: Python source code (string)

    Returns:
        string: a search query built from the code's key terms
    """
    terms = []
    # Track which domains we detect so we add domain keywords once each
    domains_detected = set()

    # ------------------------------------------------------------------
    # 1. Extract import names — tells us what the code uses
    # ------------------------------------------------------------------
    for line in code.split("\n"):
        stripped = line.strip()
        if stripped.startswith("import "):
            # "import os" → "os"
            module = stripped.replace("import ", "").split(" as ")[0].strip()
            terms.append(module)
        elif stripped.startswith("from "):
            # "from os import path" → "os"
            module = stripped.replace("from ", "").split(" import ")[0].strip()
            terms.append(module)

    # ------------------------------------------------------------------
    # 2. Extract function and class names — tells us what the code does
    # ------------------------------------------------------------------
    for line in code.split("\n"):
        stripped = line.strip()
        if stripped.startswith("def "):
            # "def process_data(x):" → "process_data"
            name = stripped[4:].split("(")[0].strip()
            terms.append(name)
        elif stripped.startswith("class "):
            # "class MyClass:" → "MyClass"
            name = stripped[6:].split("(")[0].split(":")[0].strip()
            terms.append(name)

    # ------------------------------------------------------------------
    # 3. Security pattern detection — scan for dangerous code patterns
    #    and add security-specific search terms that match papers/guidelines
    # ------------------------------------------------------------------
    # Each tuple: (pattern to find in code, domain tag, search terms to add)
    security_patterns = [
        # Command injection
        ("os.system",                "security", "command injection shell execution security vulnerability"),
        ("subprocess.call",          "security", "command injection subprocess security"),
        ("subprocess.Popen",         "security", "command injection subprocess security"),
        ("subprocess.run",           "security", "subprocess security safe execution"),
        ("shell=True",               "security", "shell injection command execution security risk"),

        # Deserialization
        ("pickle.loads",             "security", "unsafe deserialization pickle security vulnerability"),
        ("pickle.load",              "security", "unsafe deserialization pickle security"),
        ("yaml.load",                "security", "unsafe deserialization yaml security"),

        # Code injection
        ("eval(",                    "security", "code injection eval security vulnerability"),
        ("exec(",                    "security", "code injection exec security vulnerability"),
        ("__import__(",              "security", "dynamic import code injection security"),

        # SQL injection
        ("SELECT ",                  "security", "SQL injection database query security vulnerability"),
        ("INSERT ",                  "security", "SQL injection database security"),
        ("DELETE ",                  "security", "SQL injection database security"),
        ("UPDATE ",                  "security", "SQL injection database security"),

        # Weak cryptography
        ("hashlib.md5",              "security", "weak cryptography hashing MD5 security vulnerability"),
        ("hashlib.sha1",             "security", "weak cryptography hashing SHA1 security"),

        # Hardcoded secrets — look for common variable name patterns
        ("password",                 "security", "hardcoded secrets credentials security vulnerability"),
        ("api_key",                  "security", "hardcoded secrets API key security"),
        ("API_KEY",                  "security", "hardcoded secrets API key security"),
        ("secret",                   "security", "hardcoded secrets security vulnerability"),
        ("token",                    "security", "hardcoded secrets token security"),

        # Network/file access
        ("requests.get",             "security", "network request input validation security"),
        ("open(",                    "security", "file access path traversal security"),
    ]

    # Check each pattern against the raw code
    for pattern, domain, search_terms in security_patterns:
        if pattern in code and domain not in domains_detected:
            terms.append(search_terms)
            domains_detected.add(domain)

    # ------------------------------------------------------------------
    # 4. Complexity indicators — detect deeply nested or long code
    # ------------------------------------------------------------------
    # Count max indentation depth (proxy for nesting)
    max_indent = 0
    for line in code.split("\n"):
        if line.strip():  # skip blank lines
            indent = len(line) - len(line.lstrip())
            spaces = indent  # assuming spaces (not tabs)
            depth = spaces // 4  # 4 spaces per level
            if depth > max_indent:
                max_indent = depth

    if max_indent >= 5:
        terms.append("deeply nested code complexity refactoring")
        domains_detected.add("complexity")

    # Count total lines and functions (proxy for size/complexity)
    line_count = len([l for l in code.split("\n") if l.strip()])
    func_count = code.count("\ndef ") + (1 if code.startswith("def ") else 0)

    if line_count > 100:
        terms.append("large file maintainability code quality")
    if func_count > 10:
        terms.append("many functions code organization refactoring")

    # ------------------------------------------------------------------
    # 5. Style and documentation signals
    # ------------------------------------------------------------------
    # Check for bare excepts
    if "except:" in code:
        terms.append("bare except error handling best practices")

    # Check for mutable defaults
    if "=[]" in code or "={}" in code or "=set()" in code:
        terms.append("mutable default arguments bug-prone patterns")

    # Check for missing docstrings (functions without a docstring on next line)
    lines = code.split("\n")
    undocumented = 0
    for i, line in enumerate(lines):
        if line.strip().startswith("def ") or line.strip().startswith("class "):
            # Check if next non-empty line is a docstring
            has_docstring = False
            for j in range(i + 1, min(i + 3, len(lines))):
                next_line = lines[j].strip()
                if next_line.startswith('"""') or next_line.startswith("'''"):
                    has_docstring = True
                    break
                if next_line and not next_line.startswith("#"):
                    break
            if not has_docstring:
                undocumented += 1

    if undocumented > 0:
        terms.append("missing docstrings documentation coverage code quality")

    # ------------------------------------------------------------------
    # Build final query
    # ------------------------------------------------------------------
    # Always include "Python code quality" as the base
    query = "Python code quality analysis " + " ".join(terms)

    return query


# ---------------------------------------------------------------------------
# QUICK TEST — run this file directly to check if LLM and RAG work
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("=" * 70)
    print("  CONFIG TEST — checking LLM and RAG connections")
    print(f"  Active LLM backend: {ACTIVE_LLM}")
    print("=" * 70)

    # Test LLM connection
    print("\n--- Testing LLM ---")
    test_response = call_llm("Say 'hello' in one word.")

    if test_response and test_response.strip():
        print(f"  ✅ LLM is working! Response: {test_response.strip()[:100]}")
    else:
        print(f"  ❌ LLM returned empty response.")
        if ACTIVE_LLM == "hivemind":
            print("  Check: are you on the RISE network / VPN?")
        elif ACTIVE_LLM == "ollama":
            print("  Check: is Ollama running? (ollama serve)")
            print(f"  Check: is the model pulled? (ollama pull {OLLAMA_CONFIG['model']})")

    # Test RAG connections
    print("\n--- Testing Guidelines RAG ---")
    guidelines_result = search_guidelines_rag("Python security best practices", top_k=2)
    if guidelines_result and "No relevant" not in guidelines_result:
        print(f"  ✅ Guidelines RAG working! ({len(guidelines_result)} chars)")
        print(f"  Preview: {guidelines_result[:150]}...")
    else:
        print(f"  ❌ Guidelines RAG not available or empty.")
        print(f"  Check: does {RAG_CONFIG['guidelines_db_path']} exist?")

    print("\n--- Testing Papers RAG ---")
    papers_result = search_papers_rag("static analysis code quality", top_k=2)
    if papers_result and "No relevant" not in papers_result:
        print(f"  ✅ Papers RAG working! ({len(papers_result)} chars)")
        print(f"  Preview: {papers_result[:150]}...")
    else:
        print(f"  ❌ Papers RAG not available or empty.")
        print(f"  Check: does {RAG_CONFIG['papers_db_path']} exist?")
