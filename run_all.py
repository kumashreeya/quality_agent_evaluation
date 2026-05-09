import os

test_file = "test_bad_code.py"

with open(test_file, "r") as f:
    code = f.read()

agents = [
    ("agent_1_brain", "agent_1_brain"),
    ("agent_2_papers_rag", "agent_2_papers_rag"),
    ("agent_3_guidelines_rag", "agent_3_guidelines_rag"),
    ("agent_4_dual_rag", "agent_4_dual_rag"),
    ("agent_5_brain_iterative", "agent_5_brain_iterative"),
    ("agent_6_papers_rag_iterative", "agent_6_papers_rag_iterative"),
    ("agent_7_guidelines_rag_iterative", "agent_7_guidelines_rag_iterative"),
    ("agent_8_dual_rag_iterative", "agent_8_dual_rag_iterative"),
]

os.makedirs("results", exist_ok=True)

for module_name, label in agents:
    print(f"\n{'='*70}")
    print(f"  Running {label}...")
    print(f"{'='*70}")
    
    mod = __import__(module_name)
    result = mod.run_auto(code, test_file)
    
    with open(f"results/{label}.txt", "w") as f:
        f.write(result.get("report", "No report"))
    
    print(f"  Done. Report saved to results/{label}.txt")
