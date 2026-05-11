import hashlib
import tempfile
import subprocess
from typing import List, Dict, Any

from radon.complexity import cc_visit


def analyze_complexity(code: str) -> List[Dict[str, Any]]:
    """
    Uses Radon to compute cyclomatic complexity for every function/method.
    Returns results sorted highest-complexity-first.
    """
    try:
        blocks = cc_visit(code)
        results = [
            {"function": b.name, "value": b.complexity}
            for b in blocks
            if type(b).__name__ in ("Function", "Method")
        ]
        return sorted(results, key=lambda x: x["value"], reverse=True)
    except Exception as e:
        print(f"[Service] Radon error: {e}")
        return []


def analyze_style(code: str) -> List[Dict[str, Any]]:
    """
    Runs pycodestyle on the code and returns a list of PEP 8 violations.
    Each violation contains the line number and a human-readable message.
    """
    issues: List[Dict[str, Any]] = []
    with tempfile.NamedTemporaryFile(mode="w", suffix=".py", delete=False) as tmp:
        tmp.write(code)
        tmp_path = tmp.name

    try:
        result = subprocess.run(
            ["pycodestyle", tmp_path],
            capture_output=True,
            text=True,
        )
        for line in result.stdout.splitlines():
            parts = line.replace(tmp_path + ":", "").split(":", 2)
            if len(parts) >= 3:
                issues.append({"line": int(parts[0]), "message": parts[2].strip()})
    except Exception as e:
        print(f"[Service] pycodestyle error: {e}")

    return issues


def calculate_duplication(code: str, window_size: int = 3) -> int:
    """
    Sliding-window duplicate-block detector.
    Returns the percentage of non-comment lines that appear in a duplicated block.
    """
    raw_lines = code.split("\n")
    clean_lines = [
        line.strip()
        for line in raw_lines
        if line.strip() and not line.strip().startswith("#")
    ]

    if len(clean_lines) < window_size:
        return 0

    seen_blocks: set = set()
    duplicate_indices: set = set()

    for i in range(len(clean_lines) - window_size + 1):
        block = tuple(clean_lines[i : i + window_size])
        block_hash = hashlib.md5("".join(block).encode("utf-8")).hexdigest()

        if block_hash in seen_blocks:
            for j in range(i, i + window_size):
                duplicate_indices.add(j)
        else:
            seen_blocks.add(block_hash)

    if not clean_lines:
        return 0

    return int((len(duplicate_indices) / len(clean_lines)) * 100)


def compute_score(
    complexity_data: List[Dict[str, Any]],
    style_data: List[Dict[str, Any]],
    duplication_pct: int,
) -> int:
    """
    Aggregates the three metrics into a 0-100 quality score.
      -2 per style issue
      -0.5 per duplication percentage point
      -3 per function with complexity > 5
    """
    score = 100
    score -= len(style_data) * 2
    score -= duplication_pct // 2
    for c in complexity_data:
        if c["value"] > 5:
            score -= 3
    return max(0, min(100, score))


def run_full_analysis(code: str) -> Dict[str, Any]:
    """
    Runs all three analysers and returns a combined result dict
    ready to be stored in MongoDB.
    """
    complexity_data = analyze_complexity(code)
    style_data = analyze_style(code)
    duplication_pct = calculate_duplication(code)
    score = compute_score(complexity_data, style_data, duplication_pct)

    return {
        "score": score,
        "complexity": complexity_data,
        "style_issues": style_data,
        "duplication_pct": duplication_pct,
    }
