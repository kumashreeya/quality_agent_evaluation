#!/usr/bin/env python3
"""
=============================================================================
Pull 85 HumanEval GPT-4 Solutions
=============================================================================

Run from your quality_agent directory:
    cd ~/Desktop/quality_agent
    pip install datasets --break-system-packages
    python pull_humaneval.py

What it does:
    1. Downloads the HumanEval dataset from HuggingFace
    2. Downloads GPT-4 generated solutions from the EvalPlus results repo
    3. Combines prompt + GPT-4 completion into complete .py files
    4. Saves the first 85 as individual files in benchmark/test_cases/humaneval/

If GPT-4 solutions can't be downloaded, falls back to canonical solutions
(the official correct answers built into the dataset).
=============================================================================
"""
import os
import json
import urllib.request

# Where to save the files
OUTPUT_DIR = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "benchmark", "test_cases", "humaneval"
)
os.makedirs(OUTPUT_DIR, exist_ok=True)

NUM_FILES = 85


def download_gpt4_solutions():
    """Try to download GPT-4 solutions from EvalPlus results."""
    # EvalPlus stores GPT-4 results in their GitHub repo
    url = (
        "https://raw.githubusercontent.com/evalplus/evalplus_results/"
        "main/humaneval/gpt-4_temp_0.0.jsonl"
    )
    print(f"[1/3] Downloading GPT-4 solutions from EvalPlus...")
    print(f"      URL: {url}")

    try:
        req = urllib.request.Request(url)
        req.add_header("User-Agent", "Mozilla/5.0")
        with urllib.request.urlopen(req, timeout=30) as response:
            content = response.read().decode("utf-8")

        solutions = {}
        for line in content.strip().split("\n"):
            if line.strip():
                entry = json.loads(line)
                task_id = entry.get("task_id", "")
                completion = entry.get("completion", entry.get("solution", ""))
                solutions[task_id] = completion

        if solutions:
            print(f"      ✅ Downloaded {len(solutions)} GPT-4 solutions")
            return solutions

    except Exception as e:
        print(f"      ⚠ Could not download GPT-4 solutions: {e}")

    # Try alternative URL patterns
    alt_urls = [
        "https://raw.githubusercontent.com/evalplus/evalplus_results/main/humaneval/gpt-4-0613_temp_0.0.jsonl",
        "https://raw.githubusercontent.com/evalplus/evalplus_results/main/humaneval/gpt-4-turbo-2024-04-09_temp_0.0.jsonl",
    ]

    for alt_url in alt_urls:
        try:
            print(f"      Trying: {alt_url.split('/')[-1]}...")
            req = urllib.request.Request(alt_url)
            req.add_header("User-Agent", "Mozilla/5.0")
            with urllib.request.urlopen(req, timeout=30) as response:
                content = response.read().decode("utf-8")

            solutions = {}
            for line in content.strip().split("\n"):
                if line.strip():
                    entry = json.loads(line)
                    task_id = entry.get("task_id", "")
                    completion = entry.get("completion", entry.get("solution", ""))
                    solutions[task_id] = completion

            if solutions:
                print(f"      ✅ Downloaded {len(solutions)} solutions")
                return solutions

        except Exception:
            continue

    return None


def load_humaneval_dataset():
    """Load the HumanEval dataset with prompts and canonical solutions."""
    print("[2/3] Loading HumanEval dataset...")

    # Try using the datasets library (preferred)
    try:
        from datasets import load_dataset
        ds = load_dataset("openai/openai_humaneval", split="test")
        print(f"      ✅ Loaded {len(ds)} problems from HuggingFace")
        return ds
    except ImportError:
        print("      ⚠ 'datasets' library not installed.")
        print("      Run: pip install datasets --break-system-packages")
    except Exception as e:
        print(f"      ⚠ HuggingFace download failed: {e}")

    # Fallback: download JSONL directly from GitHub
    print("      Trying direct download from GitHub...")
    url = (
        "https://raw.githubusercontent.com/openai/human-eval/"
        "master/data/HumanEval.jsonl.gz"
    )
    try:
        import gzip
        req = urllib.request.Request(url)
        req.add_header("User-Agent", "Mozilla/5.0")
        with urllib.request.urlopen(req, timeout=30) as response:
            raw = response.read()

        content = gzip.decompress(raw).decode("utf-8")
        problems = []
        for line in content.strip().split("\n"):
            if line.strip():
                problems.append(json.loads(line))

        print(f"      ✅ Loaded {len(problems)} problems from GitHub")
        return problems

    except Exception as e:
        print(f"      ❌ Failed to load dataset: {e}")
        return None


def extract_and_save(dataset, gpt4_solutions=None):
    """Combine prompts with solutions and save as .py files."""
    print(f"[3/3] Saving {NUM_FILES} files to {OUTPUT_DIR}/")

    saved = 0
    for i, problem in enumerate(dataset):
        if saved >= NUM_FILES:
            break

        # Get task info
        if isinstance(problem, dict):
            task_id = problem.get("task_id", f"HumanEval/{i}")
            prompt = problem.get("prompt", "")
            canonical = problem.get("canonical_solution", "")
        else:
            # datasets library returns a different format
            task_id = problem["task_id"]
            prompt = problem["prompt"]
            canonical = problem["canonical_solution"]

        # Use GPT-4 solution if available, otherwise canonical
        if gpt4_solutions and task_id in gpt4_solutions:
            solution = gpt4_solutions[task_id]
            source = "GPT-4"
        else:
            solution = canonical
            source = "canonical"

        # Build the complete Python file
        # The prompt contains the function signature + docstring
        # The solution contains the function body
        code = prompt + solution

        # Clean up: ensure proper newline at end
        code = code.rstrip() + "\n"

        # Save as humaneval_XXX.py
        num = task_id.split("/")[-1] if "/" in task_id else str(i)
        filename = f"humaneval_{int(num):03d}.py"
        filepath = os.path.join(OUTPUT_DIR, filename)

        with open(filepath, "w") as f:
            f.write(code)

        saved += 1

    print(f"      ✅ Saved {saved} files ({source} solutions)")
    print(f"      Location: {OUTPUT_DIR}/")


def verify_files():
    """Quick verification that files compile."""
    import py_compile
    files = sorted([f for f in os.listdir(OUTPUT_DIR) if f.endswith(".py")])
    compile_ok = 0
    compile_fail = 0

    for f in files:
        try:
            py_compile.compile(
                os.path.join(OUTPUT_DIR, f),
                doraise=True
            )
            compile_ok += 1
        except py_compile.PyCompileError:
            compile_fail += 1

    print(f"\n      Compilation check: {compile_ok} OK, {compile_fail} failed")
    print(f"      Total files: {len(files)}")


if __name__ == "__main__":
    print("=" * 60)
    print("  Pull 85 HumanEval Solutions")
    print("=" * 60)

    # Step 1: Try to get GPT-4 solutions
    gpt4 = download_gpt4_solutions()

    # Step 2: Load the dataset (for prompts)
    dataset = load_humaneval_dataset()
    if dataset is None:
        print("\n❌ Could not load HumanEval dataset.")
        print("   Install datasets: pip install datasets --break-system-packages")
        exit(1)

    # Step 3: Combine and save
    extract_and_save(dataset, gpt4)

    # Step 4: Verify
    verify_files()

    print("\n" + "=" * 60)
    print("  Done! Files are in benchmark/test_cases/humaneval/")
    print("=" * 60)
